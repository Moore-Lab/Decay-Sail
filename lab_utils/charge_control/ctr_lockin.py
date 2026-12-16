"""Lock-in readout for ctr_probe.py runs (sweep or kelvin). Read-only: fetches from NDS (cymac1:8088) or reads h5 files
written by fetch_data_to_h5.py; never writes to the front end. DRAFT 2026-12-16, tested on synthetic data only (selftest).

For each segment in the schedule CSV that ctr_probe.py writes (block, vdc, direction, freq, fe_gps_start, duration):
demodulate the signal (default LES_PIT, where T0 saw the 33.5 Hz line strongest) and the drive (V1_OUT_DQ) at the segment
frequency, after dropping --settle s. The driven response is sig/ref: amplitude in signal counts per V1 count and phase
relative to the drive. Using the recorded drive as the reference makes the phase independent of the AWG start phase.
A constant time offset between the two DQ channels (3-4 s seen 2026-11-04, STATUS) adds 2 pi f dt to every phase at a
given f: it cancels when comparing V_dc blocks at the same frequency, but not the absolute phase.
The rotor already rings at ~10 um near 33.5 Hz on its own; only a response that keeps the drive's phase counts. The noise
column is the same demodulation at off-bin frequencies (f +- k/T, k = 3..6) in the same segment.

  python3 ctr_lockin.py selftest
  python3 ctr_lockin.py run SCHEDULE.csv --out lockin.csv --plot lockin.png             # NDS fetch (worker2)
  python3 ctr_lockin.py run SCHEDULE.csv --h5-sig pit.h5 --h5-ref v1.h5 --out lockin.csv  # from h5 files
"""
import argparse
import csv

import numpy as np

SIG = 'Y1:RDS-LES_PIT_IN1_DQ'
REF = 'Y1:RDS-OUTS_V1_OUT_DQ'


def read_schedule(path):
    rows = [r for r in csv.DictReader(line for line in open(path) if not line.startswith('#'))]
    for r in rows:
        for k in ('vdc', 'freq', 'fe_gps_start', 'duration'):
            r[k] = float(r[k])
    return rows


def read_h5(path):
    import h5py
    with h5py.File(path, 'r') as f:
        return f['data'][:].astype(float), float(f.attrs['gps_start']), float(f.attrs['sample_rate'])


def fetch_nds(chans, gps0, gps1):
    import nds2
    conn = nds2.connection('cymac1', 8088)
    conn.set_parameter('GAP_HANDLER', 'STATIC_HANDLER_NAN')
    bufs = conn.fetch(int(gps0), int(np.ceil(gps1)), list(chans))
    return [(np.asarray(b.data, float), float(b.gps_seconds) + b.gps_nanoseconds * 1e-9, float(b.sample_rate))
            for b in bufs]


def demod(series, f, ta, tb):
    """complex peak amplitude of x at f over [ta, tb) (FE GPS); NaN if the span is missing or has gaps."""
    x, t0, fs = series
    i0, i1 = int(round((ta - t0) * fs)), int(round((tb - t0) * fs))
    if i0 < 0 or i1 > len(x) or i1 - i0 < fs:
        return np.nan + 0j
    seg = x[i0:i1]
    if np.isnan(seg).any():
        return np.nan + 0j
    t = t0 + np.arange(i0, i1) / fs
    return 2 * np.mean((seg - seg.mean()) * np.exp(-2j * np.pi * f * t))


def analyse(sched, sig, ref, settle):
    out = []
    for r in sched:
        ta, tb = r['fe_gps_start'] + settle, r['fe_gps_start'] + r['duration']
        T = tb - ta
        zs, zr = demod(sig, r['freq'], ta, tb), demod(ref, r['freq'], ta, tb)
        noise = [abs(demod(sig, r['freq'] + s * k / T, ta, tb)) for k in (3, 4, 5, 6) for s in (-1, 1)]
        nz = float(np.sqrt(np.mean(np.square(noise))))
        tf = zs / zr if abs(zr) > 0 else np.nan + 0j
        out.append(dict(block=r['block'], vdc=r['vdc'], direction=r['direction'], freq=r['freq'],
                        ref_amp=abs(zr), sig_amp=abs(zs), sig_noise=nz, snr=abs(zs) / nz if nz else np.nan,
                        tf_abs=abs(tf), phase_deg=float(np.degrees(np.angle(tf))), tf_re=tf.real, tf_im=tf.imag))
    return out


def summarise(out, snr_min=3.0):
    lines = []
    keys = sorted({(o['block'], o['vdc'], o['direction']) for o in out})
    for b, v, d in keys:
        g = [o for o in out if (o['block'], o['vdc'], o['direction']) == (b, v, d) and np.isfinite(o['tf_abs'])]
        if not g:
            lines.append(f'block {b} V_dc {v:g} {d}: no data'); continue
        pk = max(g, key=lambda o: o['tf_abs'])
        lines.append(f'block {b} V_dc {v:g} {d}: peak |sig/ref| {pk["tf_abs"]:.4g} at {pk["freq"]:.3f} Hz, '
                     f'phase {pk["phase_deg"]:+.0f} deg, snr {pk["snr"]:.1f}; median ref_amp {np.median([o["ref_amp"] for o in g]):.3g}')
    vdcs = sorted({o['vdc'] for o in out})
    if len(vdcs) >= 2:
        diffs = []
        for o1 in out:
            for o2 in out:
                if (o1['vdc'] == vdcs[0] and o2['vdc'] == vdcs[-1] and o1['freq'] == o2['freq']
                        and o1['direction'] == o2['direction'] and min(o1['snr'], o2['snr']) >= snr_min):
                    diffs.append(np.angle(complex(o2['tf_re'], o2['tf_im']) / complex(o1['tf_re'], o1['tf_im'])))
        if diffs:
            m = np.degrees(np.angle(np.mean(np.exp(1j * np.array(diffs)))))
            lines.append(f'phase V_dc {vdcs[-1]:g} - {vdcs[0]:g}: {m:+.0f} deg (circular mean of {len(diffs)} segments '
                         f'with snr >= {snr_min:g} in both); near 180 = sign flip, V_r between them')
        else:
            lines.append(f'phase V_dc {vdcs[-1]:g} - {vdcs[0]:g}: no segment pair with snr >= {snr_min:g} in both')
    return lines


def write_csv(out, path):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


def plot(out, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, sharex=True, figsize=(8, 6))
    for key in sorted({(o['vdc'], o['direction']) for o in out}):
        g = sorted((o for o in out if (o['vdc'], o['direction']) == key), key=lambda o: o['freq'])
        fr = [o['freq'] for o in g]
        ax[0].semilogy(fr, [o['tf_abs'] for o in g], 'o-', ms=3, label=f'V_dc {key[0]:g} {key[1]}')
        ax[1].plot(fr, [o['phase_deg'] for o in g], 'o', ms=3)
    ax[0].set_ylabel('|signal / V1|'); ax[0].legend(fontsize=8)
    ax[1].set_ylabel('phase vs drive (deg)'); ax[1].set_xlabel('drive frequency (Hz)'); ax[1].set_ylim(-180, 180)
    fig.tight_layout(); fig.savefig(path, dpi=120)


def selftest():
    """synthetic sweep: resonance f0 33.4 Hz, Q 80, driven response sign (V_dc - V_r) with V_r between the blocks, a free
    line at 33.5 Hz with random phase per segment, white noise. Pass: peak within one step of f0 in every leg, phase
    difference between blocks within 20 deg of 180."""
    rng = np.random.default_rng(1)
    fs, amp, f0, Q, vr = 1024.0, 40.0, 33.4, 80.0, 2600.0
    freqs = np.round(np.arange(33.0, 33.81, 0.1), 3)
    sched, t = [], 1000.0
    for b, vdc in enumerate((1200.0, 4000.0)):
        for d, fl in (('up', freqs), ('down', freqs[::-1])):
            for fk in fl:
                sched.append(dict(block=b, vdc=vdc, direction=d, freq=float(fk), fe_gps_start=t, duration=8.0)); t += 8.0
        t += 10.0
    tt = 990.0 + np.arange(int((t - 990.0 + 10) * fs)) / fs
    ref = np.zeros_like(tt); sig = rng.normal(0, 2.0, tt.size)
    for r in sched:
        m = (tt >= r['fe_gps_start']) & (tt < r['fe_gps_start'] + r['duration'])
        w = 2 * np.pi * r['freq']
        h = 1e3 / (f0**2 - r['freq']**2 + 1j * r['freq'] * f0 / Q) * (r['vdc'] - vr) / 1000
        ref[m] = amp * np.sin(w * (tt[m] - r['fe_gps_start']))
        sig[m] += np.imag(amp * h * np.exp(1j * w * (tt[m] - r['fe_gps_start'])))
        sig[m] += 15 * np.sin(2 * np.pi * 33.5 * tt[m] + rng.uniform(0, 2 * np.pi))
    out = analyse(sched, (sig, 990.0, fs), (ref, 990.0, fs), settle=2.0)
    print('\n'.join(summarise(out)))
    ok = True
    for key in {(o['vdc'], o['direction']) for o in out}:
        pk = max((o for o in out if (o['vdc'], o['direction']) == key), key=lambda o: o['tf_abs'])
        ok &= abs(pk['freq'] - f0) <= 0.1 + 1e-9
    d = [np.angle(complex(o2['tf_re'], o2['tf_im']) / complex(o1['tf_re'], o1['tf_im']))
         for o1 in out for o2 in out if o1['vdc'] == 1200 and o2['vdc'] == 4000 and o1['freq'] == o2['freq']
         and o1['direction'] == o2['direction'] and abs(o1['freq'] - f0) <= 0.15]
    flip = abs(np.degrees(np.angle(np.mean(np.exp(1j * np.array(d))))))
    ok &= flip > 160
    print(f'selftest: peak within 0.1 Hz of {f0} in every leg and phase flip {flip:.0f} deg near f0: {"PASS" if ok else "FAIL"}')
    return ok


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='cmd', required=True)
    sub.add_parser('selftest')
    r = sub.add_parser('run')
    r.add_argument('schedule')
    r.add_argument('--sig', default=SIG); r.add_argument('--ref', default=REF)
    r.add_argument('--h5-sig'); r.add_argument('--h5-ref')
    r.add_argument('--settle', type=float, default=3.0, help='s dropped at the start of each segment (ring-up)')
    r.add_argument('--out'); r.add_argument('--plot')
    a = p.parse_args()
    if a.cmd == 'selftest':
        raise SystemExit(0 if selftest() else 1)
    sched = read_schedule(a.schedule)
    if a.h5_sig and a.h5_ref:
        sig, ref = read_h5(a.h5_sig), read_h5(a.h5_ref)
    else:
        g0 = min(r['fe_gps_start'] for r in sched) - 2
        g1 = max(r['fe_gps_start'] + r['duration'] for r in sched) + 2
        sig, ref = fetch_nds([a.sig, a.ref], g0, g1)
    out = analyse(sched, sig, ref, a.settle)
    print('\n'.join(summarise(out)))
    if a.out:
        write_csv(out, a.out)
    if a.plot:
        plot(out, a.plot)


if __name__ == '__main__':
    main()
