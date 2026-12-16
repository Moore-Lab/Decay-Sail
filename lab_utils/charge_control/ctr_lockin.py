"""Lock-in readout for ctr_probe.py runs (sweep). Read-only: fetches from NDS (cymac1:8088) or reads h5 files
written by fetch_data_to_h5.py; never writes to the front end. DRAFT 2026-12-16, tested on synthetic data only (selftest).

For each segment in the schedule CSV from ctr_probe.py (block, vdc, direction, freq, fe_gps_start, duration), demodulate the
signal (default LES_PIT) and the drive (V1_OUT_DQ) at the segment frequency. tf = sig/ref is the driven response (signal
counts per V1 count) with the drive as phase reference.

Timing: each channel is shifted by its own measured offset d (labelled time minus schedule time): d_ref from the AC on/off and
silent-gap edges in V1_OUT_DQ, d_sig from the same edges in the signal (or the V_dc ramp seen in both). Windows move by d, and
tf is multiplied by exp(i 2 pi f (d_sig - d_ref)) so a timestamp offset does not add a phase that changes with f.

Resonance: per leg (block, direction) fit tf(f) = A/(f0^2 - f^2 + i f f0/Q) + c with complex A and c (c absorbs a steady
background). Blocks are compared at each leg's own fitted peak, H_pk = -i A Q / f0^2. The free line (~33.6 Hz) is not rejected
by off-bins within 1/T of f, so we also report free_amp (rms of the same demodulation in the no-drive baseline spans, which
weights the fit), coh (phase agreement of 3 adjacent segments; the drive keeps its phase, a free line does not) and ud
(up/down disagreement at the same f).

  python3 ctr_lockin.py selftest
  python3 ctr_lockin.py run SCHEDULE.csv --out lockin.csv --plot lockin.png --output-on GPS --output-off GPS   # NDS
  python3 ctr_lockin.py run SCHEDULE.csv --h5-sig pit.h5 --h5-ref v1.h5 --output-on GPS --output-off GPS
"""
import argparse
import csv

import numpy as np
from scipy.optimize import least_squares

SIG = 'Y1:RDS-LES_PIT_IN1_DQ'
REF = 'Y1:RDS-OUTS_V1_OUT_DQ'
DS_DEFAULT = 3.7   # s, assumed (STATUS: 3.3-4.2) when the signal edges are not visible


def read_schedule(path):
    rows = [r for r in csv.DictReader(line for line in open(path) if not line.startswith('#'))]
    for r in rows:
        for k in ('block', 'vdc', 'freq', 'fe_gps_start', 'duration'):
            r[k] = float(r[k])
        r['block'] = int(r['block'])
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
    """complex peak amplitude of x at f over [ta, tb) (labelled GPS, Hann window: far leakage from the free line is small);
    NaN if the span is missing or has gaps."""
    x, t0, fs = series
    i0, i1 = int(round((ta - t0) * fs)), int(round((tb - t0) * fs))
    if i0 < 0 or i1 > len(x) or i1 - i0 < 4:
        return np.nan + 0j
    seg = x[i0:i1]
    if np.isnan(seg).any():
        return np.nan + 0j
    t = t0 + np.arange(i0, i1) / fs
    w = np.hanning(len(seg))
    return 2 * np.sum((seg - seg.mean()) * w * np.exp(-2j * np.pi * f * t)) / w.sum()


def edge_fit(t, z, win, up):
    """time of a step in complex z(t) (sliding window win), fitted with a free-line beat exp(2 pi i b t) and a constant.
    Returns (time, significance = sqrt(rss without step / rss with step))."""
    taus = np.arange(t[0] + win, t[-1] - win, 0.1)
    bs = np.arange(-2.5, 2.5, 0.1) + 0.05
    base = [np.c_[np.exp(2j * np.pi * b * t), np.ones_like(t)] for b in bs]
    rss0 = min(np.sum(abs(z - X @ np.linalg.lstsq(X, z, rcond=None)[0]) ** 2) for X in base)
    best = (np.inf, np.nan)
    for tau in taus:
        s = np.clip((t - tau) / win + 0.5, 0, 1)
        s = s if up else 1 - s
        for X in base:
            X1 = np.c_[s, X]
            r = np.sum(abs(z - X1 @ np.linalg.lstsq(X1, z, rcond=None)[0]) ** 2)
            if r < best[0]:
                best = (r, tau)
    return best[1], float(np.sqrt(rss0 / best[0]))


def schedule_edges(sched):
    """(time, freq, up) of AC start, silent-gap start and end, AC end, from the schedule."""
    e = [(sched[0]['fe_gps_start'], sched[0]['freq'], True)]
    for a, b in zip(sched[:-1], sched[1:]):
        if b['fe_gps_start'] - (a['fe_gps_start'] + a['duration']) > 1:
            e += [(a['fe_gps_start'] + a['duration'], a['freq'], False), (b['fe_gps_start'], b['freq'], True)]
    e.append((sched[-1]['fe_gps_start'] + sched[-1]['duration'], sched[-1]['freq'], False))
    return e


def find_offsets(sched, sig, ref, win=0.5, span=6.0, verbose=True):
    """d_ref, d_sig (labelled - schedule, s) from the AC edges; d_sig falls back to the V_dc ramp, then DS_DEFAULT."""
    res = {'ref': [], 'sig': []}
    for e, f, up in schedule_edges(sched):
        for name, s in (('ref', ref), ('sig', sig)):
            t = np.arange(e - span, e + span - win, 0.1)
            z = np.array([demod(s, f, a, a + win) for a in t])
            if np.isnan(z).any():
                continue
            tau, sg = edge_fit(t + win / 2, z, win, up)
            res[name].append((tau - e, sg))
            if verbose:
                print(f'  edge {"on " if up else "off"} at {e:.0f}: {name} offset {tau - e:+.2f} s (significance {sg:.1f})')
    d = {}
    for name in res:
        good = [o for o, sg in res[name] if sg > 3]
        d[name] = (float(np.median(good)), float(np.std(good)), len(good)) if good else (np.nan, np.nan, 0)
    d_ref = d['ref'][0] if np.isfinite(d['ref'][0]) else 0.0
    if d['sig'][2] >= 2:
        d_sig, how = d['sig'][0], f'{d["sig"][2]} edges, spread {d["sig"][1]:.2f} s'
    else:
        dc = ramp_offset(sched, sig, ref)
        if np.isfinite(dc):
            d_sig, how = d_ref + dc, 'V_dc ramp (mechanical lag included)'
        else:
            d_sig, how = d_ref + DS_DEFAULT, f'ASSUMED {DS_DEFAULT} s (STATUS); signal edges not visible'
    if verbose:
        print(f'offsets: d_ref {d_ref:+.2f} s ({d["ref"][2]} edges, spread {d["ref"][1]:.2f}); d_sig {d_sig:+.2f} s ({how});'
              f' sig - ref {d_sig - d_ref:+.2f} s')
    return d_ref, d_sig, how


def ramp_offset(sched, sig, ref):
    """timestamp offset sig - ref from the half-level time of the V_dc step in the silent gap; NaN if not visible."""
    gaps = [(a['fe_gps_start'] + a['duration'], b['fe_gps_start']) for a, b in zip(sched[:-1], sched[1:])
            if b['fe_gps_start'] - a['fe_gps_start'] - a['duration'] > 1]
    if not gaps:
        return np.nan
    ga, gb = gaps[0]
    out = []
    for x, t0, fs in (ref, sig):
        k = int(fs * 0.5)
        i0, i1 = int((ga - 12 - t0) * fs), int((gb + 12 - t0) * fs)
        if i0 < 0 or i1 > len(x):
            return np.nan
        y = np.convolve(x[i0:i1], np.ones(k) / k, 'same')
        lo, hi = np.median(y[:int(2 * fs)]), np.median(y[-int(2 * fs):])
        noise = np.std(y[:int(2 * fs)]) + 1e-12
        if abs(hi - lo) < 3 * noise:
            return np.nan
        out.append(t0 + i0 / fs + np.argmax((y - lo) / (hi - lo) > 0.5) / fs)
    return out[1] - out[0]


def free_amp(series, f, spans, T, d):
    """rms |demod| at f over T-long windows in the no-drive spans: the free-line (plus noise) contribution."""
    v = [abs(demod(series, f, a + d + k * T, a + d + (k + 1) * T)) for a, b in spans for k in range(int((b - a) // T))]
    v = [x for x in v if np.isfinite(x)]
    return float(np.sqrt(np.mean(np.square(v)))) if v else np.nan


def analyse(sched, sig, ref, settle, d_ref=0.0, d_sig=0.0, base=None):
    """base = (output_on, output_off) FE GPS: baselines are 300 s before on and after off."""
    spans = [(base[0] - 300, base[0] - 5), (base[1] + 5, base[1] + 300)] if base else []
    cache, out = {}, []
    for r in sched:
        f = r['freq']
        ta, tb = r['fe_gps_start'] + settle, r['fe_gps_start'] + r['duration']
        T = tb - ta
        zs, zr = demod(sig, f, ta + d_sig, tb + d_sig), demod(ref, f, ta + d_ref, tb + d_ref)
        noise = [abs(demod(sig, f + s * k / T, ta + d_sig, tb + d_sig)) for k in (3, 4, 5, 6) for s in (-1, 1)]
        nz = float(np.sqrt(np.mean(np.square(noise))))
        if f not in cache:
            cache[f] = free_amp(sig, f, spans, T, d_sig) if spans else np.nan
        tf = zs / zr * np.exp(2j * np.pi * f * (d_sig - d_ref)) if abs(zr) > 0 else np.nan + 0j
        out.append(dict(block=r['block'], vdc=r['vdc'], direction=r['direction'], freq=f, ref_amp=abs(zr),
                        sig_amp=abs(zs), sig_noise=nz, free_amp=cache[f], snr_off=abs(zs) / nz,
                        snr_free=abs(zs) / cache[f] if cache[f] else np.nan,
                        tf_abs=abs(tf), phase_deg=float(np.degrees(np.angle(tf))), tf_re=tf.real, tf_im=tf.imag))
    for key in {(o['block'], o['direction']) for o in out}:
        g = [o for o in out if (o['block'], o['direction']) == key]
        z = np.array([complex(o['tf_re'], o['tf_im']) for o in g])
        for i, o in enumerate(g):
            w = z[max(i - 1, 0):i + 2]
            o['coh'] = float(abs(w.sum()) / np.abs(w).sum())
            m = [p for p in out if p['block'] == o['block'] and p['direction'] != o['direction'] and p['freq'] == o['freq']]
            o['ud'] = float(abs(z[i] - complex(m[0]['tf_re'], m[0]['tf_im'])) / (0.5 * (abs(z[i]) + abs(complex(m[0]['tf_re'], m[0]['tf_im']))))) if m else np.nan
    return out


def model(p, f):
    f0, Q = p[0], np.exp(p[1])
    return (p[2] + 1j * p[3]) / (f0 ** 2 - f ** 2 + 1j * f * f0 / Q) + p[4] + 1j * p[5]


def peak_h(p):
    return -1j * (p[2] + 1j * p[3]) * np.exp(p[1]) / p[0] ** 2


def fit_leg(f, z, w):
    """complex Lorentzian + constant, weights w (1/sigma: free-line baseline + off-bin noise, inflated where coh is low). Returns dict with p, cov (f0, ln Q, Re A, Im A, Re c, Im c)."""
    ok = np.isfinite(z) & np.isfinite(w)
    f, z, w = f[ok], z[ok], w[ok]
    best = (np.inf, None)
    for f0 in np.arange(f.min(), f.max() + 1e-9, 0.02):
        for Q in (10, 20, 40, 80, 160, 320):
            X = np.c_[1 / (f0 ** 2 - f ** 2 + 1j * f * f0 / Q), np.ones_like(f)] * w[:, None]
            c = np.linalg.lstsq(X, z * w, rcond=None)[0]
            r = np.sum(abs(z * w - X @ c) ** 2)
            if r < best[0]:
                best = (r, [f0, np.log(Q), c[0].real, c[0].imag, c[1].real, c[1].imag])

    def res(p):
        d = (z - model(p, f)) * w
        return np.r_[d.real, d.imag]
    lo = [f.min() - 0.1, np.log(5), -np.inf, -np.inf, -np.inf, -np.inf]
    hi = [f.max() + 0.1, np.log(500), np.inf, np.inf, np.inf, np.inf]
    s = least_squares(res, np.clip(best[1], lo, hi), bounds=(lo, hi), x_scale=[0.1, 1, 10, 10, 1, 1], loss='soft_l1')
    dof = max(2 * len(f) - 6, 1)
    s.cost = np.sum(res(s.x) ** 2) / 2
    try:
        cov = np.linalg.inv(s.jac.T @ s.jac) * max(2 * s.cost / dof, 1e-30)
    except np.linalg.LinAlgError:
        cov = np.full((6, 6), np.nan)
    return dict(p=s.x, cov=cov, chi2_red=2 * s.cost / dof, n=len(f))


def fit_all(out):
    fits = {}
    for key in sorted({(o['block'], o['direction']) for o in out}):
        g = sorted((o for o in out if (o['block'], o['direction']) == key), key=lambda o: o['freq'])
        f = np.array([o['freq'] for o in g])
        z = np.array([complex(o['tf_re'], o['tf_im']) for o in g])
        fa = np.array([o['free_amp'] / o['ref_amp'] for o in g])
        sg = np.array([o['sig_noise'] / o['ref_amp'] for o in g])
        co = np.array([o['coh'] for o in g])
        s = np.sqrt(np.nan_to_num(fa) ** 2 + sg ** 2) / np.clip(co - 0.3, 0.1, 1)
        fits[key] = fit_leg(f, z, 1 / s)
        fits[key]['vdc'] = g[0]['vdc']
        fits[key]['noise'] = float(np.median(sg))
        fits[key]['free'] = float(np.nanmedian(fa))
    return fits


def draws(fit, n=400, seed=0):
    return np.random.default_rng(seed).multivariate_normal(fit['p'], fit['cov'], n, check_valid='ignore')


def vr_from(ratio, flipped, v0, v1):
    return (v0 + ratio * v1) / (1 + ratio) if flipped else (v0 - ratio * v1) / (1 - ratio)


def summarise(fits):
    """per-leg fit lines, then block comparison at each leg's fitted peak; returns (lines, results)."""
    lines, res = [], {}
    for key, ft in fits.items():
        p, sd = ft['p'], np.sqrt(np.diag(ft['cov']))
        h = peak_h(p)
        hd = np.array([peak_h(q) for q in draws(ft)])
        ft['h'], ft['h_sd'] = h, float(np.nanstd(abs(hd)))
        lines.append(f'block {key[0]} V_dc {ft["vdc"]:g} {key[1]}: f0 {p[0]:.3f} +- {sd[0]:.3f} Hz, Q {np.exp(p[1]):.0f} '
                     f'(+{100 * sd[1]:.0f}% rel), peak |tf| {abs(h):.3g} +- {ft["h_sd"]:.2g}, peak/off-bin noise {abs(h) / ft["noise"]:.1f}, peak/baseline free {abs(h) / ft["free"]:.1f}, '
                     f'phase {np.degrees(np.angle(h)):+.0f} deg, background |c| {abs(p[4] + 1j * p[5]):.2g}, chi2_red {ft["chi2_red"]:.1f}')
    blocks = sorted({k[0] for k in fits})
    if len(blocks) >= 2:
        b0, b1 = blocks[0], blocks[-1]
        for d in ('up', 'down'):
            if (b0, d) not in fits or (b1, d) not in fits:
                continue
            f0, f1 = fits[(b0, d)], fits[(b1, d)]
            d0, d1 = draws(f0, seed=1), draws(f1, seed=2)
            h0, h1 = np.array([peak_h(q) for q in d0]), np.array([peak_h(q) for q in d1])
            dphi = np.angle(h1 / h0)
            m = np.angle(np.mean(np.exp(1j * dphi)))
            sd = np.sqrt(-2 * np.log(max(abs(np.mean(np.exp(1j * dphi))), 1e-12)))
            ratio = abs(h0) / abs(h1)
            fl = abs(m) > np.pi / 2
            vr = vr_from(abs(f0['h']) / abs(f1['h']), fl, f0['vdc'], f1['vdc'])
            vrd = vr_from(ratio, fl, f0['vdc'], f1['vdc'])
            res[d] = dict(dphi=float(np.degrees(m)), dphi_sd=float(np.degrees(sd)), vr=float(vr), vr_sd=float(np.nanstd(vrd)))
            lines.append(f'{d}: phase(V_dc {f1["vdc"]:g}) - phase(V_dc {f0["vdc"]:g}) at fitted peaks {np.degrees(m):+.0f} +- '
                         f'{np.degrees(sd):.0f} deg; |A0/A1| {abs(f0["h"]) / abs(f1["h"]):.2f} -> V_r {vr:.0f} +- {np.nanstd(vrd):.0f} counts '
                         f'({"flip: between the blocks" if fl else "no flip: outside"})')
    return lines, res


def coherence_lines(out):
    lines = []
    for key in sorted({(o['block'], o['direction']) for o in out}):
        g = [o for o in out if (o['block'], o['direction']) == key]
        lines.append(f'block {key[0]} {key[1]}: median ref_amp {np.median([o["ref_amp"] for o in g]):.3g}, '
                     f'median coh {np.nanmedian([o["coh"] for o in g]):.2f}, median up/down mismatch {np.nanmedian([o["ud"] for o in g]):.2f}, '
                     f'median free_amp {np.nanmedian([o["free_amp"] for o in g]):.3g}')
    return lines


def write_csv(out, path):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


def plot(out, fits, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, sharex=True, figsize=(8, 6))
    for key, ft in fits.items():
        g = sorted((o for o in out if (o['block'], o['direction']) == key), key=lambda o: o['freq'])
        fr = np.array([o['freq'] for o in g])
        ff = np.linspace(fr.min(), fr.max(), 400)
        l, = ax[0].semilogy(fr, [o['tf_abs'] for o in g], 'o', ms=3, label=f'V_dc {ft["vdc"]:g} {key[1]}')
        ax[0].semilogy(ff, abs(model(ft['p'], ff)), '-', color=l.get_color(), lw=1)
        ax[1].plot(fr, [o['phase_deg'] for o in g], 'o', ms=3, color=l.get_color())
        ax[1].plot(ff, np.degrees(np.angle(model(ft['p'], ff))), '-', color=l.get_color(), lw=1)
    ax[0].set_ylabel('|signal / V1|'); ax[0].legend(fontsize=8)
    ax[1].set_ylabel('phase vs drive (deg)'); ax[1].set_xlabel('drive frequency (Hz)'); ax[1].set_ylim(-180, 180)
    fig.tight_layout(); fig.savefig(path, dpi=120)


def synth(vr, seed=1, fs=256.0, dwell=15.0, d_ref=0.4, ds_extra=4.2, base_s=120.0, amp=40.0, free=25.0):
    """a realistic sweep: f0 wanders 0.1 Hz/min and V1 shifts it +0.05 Hz in block 1, a free line (amplitude `free`, comparable
    to or above the driven peak) rides f0, AC lags the schedule by d_ref, the signal clock lags the drive clock by ds_extra."""
    rng = np.random.default_rng(seed)
    freqs = np.round(np.arange(33.0, 33.91, 0.05), 3)
    sched, t = [], 1000.0
    for b, vdc in enumerate((1200.0, 4000.0)):
        for d, fl in (('up', freqs), ('down', freqs[::-1])):
            for fk in fl:
                sched.append(dict(block=b, vdc=vdc, direction=d, freq=float(fk), fe_gps_start=t, duration=dwell)); t += dwell
        if b == 0:
            t += 10.0
    on, off = sched[0]['fe_gps_start'], t
    T0 = on - base_s - 20
    tt = T0 + np.arange(int((off + base_s + 20 - T0) * fs)) / fs
    f0t = 33.4 + 0.16 * np.sin(2 * np.pi * (tt - T0) / 600 + 1.0)
    f0b = f0t + 0.05 * (tt > sched[122 if len(sched) > 122 else len(sched) // 2]['fe_gps_start'] - 5)
    gain = 0.75 / (max(abs(1200 - vr), abs(4000 - vr)) / 1000 * 80 / 33.4 ** 2)
    ref, sig = np.zeros_like(tt), rng.normal(0, 20.0, tt.size)
    sig += free * np.sin(2 * np.pi * np.cumsum(f0t) / fs + 0.3)
    gap0 = sched[len(sched) // 2 - 1]['fe_gps_start'] + dwell + d_ref
    dc = np.clip((tt - gap0 - 3.0) / 3.0, 0, 1)
    ref += 1200 + 2800 * dc
    ref[(tt < on + d_ref) | (tt >= off + d_ref)] = 0
    sig += 20 * np.convolve(dc, np.ones(256) / 256, 'same')
    for r in sched:
        m = (tt >= r['fe_gps_start'] + d_ref) & (tt < r['fe_gps_start'] + r['duration'] + d_ref)
        w = 2 * np.pi * r['freq']
        h = gain * (r['vdc'] - vr) / 1000 / (f0b[m] ** 2 - r['freq'] ** 2 + 1j * r['freq'] * f0b[m] / 80)
        ph = w * (tt[m] - r['fe_gps_start'] - d_ref)
        ref[m] += amp * np.sin(ph)
        sig[m] += np.imag(amp * h * np.exp(1j * ph))
    return sched, (sig, T0 + ds_extra, fs), (ref, T0, fs), (on + d_ref, off + d_ref)


def crossing(sched, base):
    """true f0 where each leg's sweep crosses the wandering resonance (synth model)."""
    T0 = sched[0]['fe_gps_start'] - 140
    out = {}
    for key in {(r['block'], r['direction']) for r in sched}:
        g = [r for r in sched if (r['block'], r['direction']) == key]
        t = np.array([r['fe_gps_start'] + 0.5 * r['duration'] for r in g])
        f0 = 33.4 + 0.16 * np.sin(2 * np.pi * (t - T0) / 600 + 1.0) + 0.05 * key[0]
        i = np.argmin(abs(np.array([r['freq'] for r in g]) - f0))
        out[key] = f0[i]
    return out


def selftest():
    """Two synthetic runs, V_r between the blocks (2000) and outside (5200), each with a free line above the driven peak,
    f0 wandering, a 4.2 s signal-clock lag. Pass: d_ref within 0.5 s and d_sig - d_ref within 1 s of truth, ref_amp 40 +- 2, signal offset measured (not the assumed default),
    every leg f0 within 0.2 Hz of the true f0 at the crossing (up and down differ by the wander, up to ~0.3 Hz), block phase difference within max(30 deg, 2 sigma) of 180 (V_r between)
    or 0 (outside) in both directions and on the right side of 90, V_r within max(500, 2 sigma) counts (it is poorly
    constrained outside the blocks, where the amplitude ratio approaches 1)."""
    ok = True
    for vr, flip in ((2000.0, True), (5200.0, False)):
        sched, sig, ref, base = synth(vr)
        d_ref, d_sig, how = find_offsets(sched, sig, ref)
        out = analyse(sched, sig, ref, 3.0, d_ref, d_sig, base)
        fits = fit_all(out)
        tc = crossing(sched, base)
        lines, res = summarise(fits)
        print('\n'.join(lines + coherence_lines(out)))
        c = [abs(d_ref - 0.4) < 0.5, abs(d_sig - d_ref - 4.2) < 1.0 and not how.startswith('ASSUMED'),
             abs(np.median([o['ref_amp'] for o in out]) - 40) < 2,
             all(abs(f['p'][0] - tc[k]) < 0.2 for k, f in fits.items())]
        for d in ('up', 'down'):
            ph = res[d]['dphi']
            err = abs(abs(ph) - 180) if flip else abs(ph)
            c.append(err < max(30, 2 * res[d]['dphi_sd']) and err < 90)
            c.append(abs(res[d]['vr'] - vr) < max(500, 2 * res[d]['vr_sd']))
        print(f'selftest V_r {vr:g}: checks {c}: {"PASS" if all(c) else "FAIL"}')
        ok &= all(c)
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
    r.add_argument('--output-on', type=float); r.add_argument('--output-off', type=float)
    r.add_argument('--d-ref', type=float); r.add_argument('--d-sig', type=float, help='override measured offsets (s)')
    r.add_argument('--out'); r.add_argument('--plot')
    a = p.parse_args()
    if a.cmd == 'selftest':
        raise SystemExit(0 if selftest() else 1)
    sched = read_schedule(a.schedule)
    if a.h5_sig and a.h5_ref:
        sig, ref = read_h5(a.h5_sig), read_h5(a.h5_ref)
    else:
        g0 = (a.output_on or min(r['fe_gps_start'] for r in sched)) - 305
        g1 = (a.output_off or max(r['fe_gps_start'] + r['duration'] for r in sched)) + 305
        sig, ref = fetch_nds([a.sig, a.ref], g0, g1)
    d_ref, d_sig, _ = find_offsets(sched, sig, ref)
    d_ref = d_ref if a.d_ref is None else a.d_ref
    d_sig = d_sig if a.d_sig is None else a.d_sig
    base = (a.output_on, a.output_off) if a.output_on and a.output_off else None
    out = analyse(sched, sig, ref, a.settle, d_ref, d_sig, base)
    fits = fit_all(out)
    print('\n'.join(summarise(fits)[0] + coherence_lines(out)))
    if a.out:
        write_csv(out, a.out)
    if a.plot:
        plot(out, fits, a.plot)


if __name__ == '__main__':
    main()
