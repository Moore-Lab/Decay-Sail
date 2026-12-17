"""Coherent driven response for ctr_probe sweeps (read-only). Method from analysis/ctr_sweep_20261216/REVIEW.md.

Per segment: demodulate LES and V1_OUT_DQ at the drive frequency, tf = LES / V1 (complex). A driven response keeps
its phase from repeat to repeat; the free line does not. So per (V_dc, freq) cell: mean tf over repeats and a
Rayleigh-type significance Z = N |mean tf|^2 / mean |tf|^2 (about 1 for noise). No resonance fit.

  python3 -I ctr_excess.py FE_DIR SCHEDULE.csv [--chan LES_PIT] [--dt -0.19] [--inject K]
--dt: LES time minus OUT_DQ time, s (12-16 G0: -0.19). --inject K adds K x (V1 AC) to LES, delayed 0.01 s, as a check.
"""
import argparse
import csv
import glob

import h5py
import numpy as np
from scipy.stats import chi2, norm

SETTLE, CUT = 5.0, 1.0     # s dropped at the start (V_dc ramp, ringing) and end of each segment


def load(fe_dir, chan):
    f = h5py.File(glob.glob(f'{fe_dir}/Y1_RDS-{chan}_*.h5')[0], 'r')
    return np.asarray(f['data'], float), float(f.attrs['gps_start']), float(f.attrs['sample_rate'])


def demod(x, fs, f):
    t = np.arange(len(x)) / fs
    w = np.hanning(len(x))
    return 2 * np.sum(w * (x - x.mean()) * np.exp(-2j * np.pi * f * t)) / np.sum(w)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('fe_dir'); p.add_argument('schedule')
    p.add_argument('--chan', default='LES_PIT_IN1_DQ'); p.add_argument('--dt', type=float, default=-0.19)
    p.add_argument('--inject', type=float, default=0)
    p.add_argument('--fmin', type=float, default=0); p.add_argument('--fmax', type=float, default=1e9)
    a = p.parse_args()

    sig, s0, fs = load(a.fe_dir, a.chan)
    ref, r0, _ = load(a.fe_dir, 'OUTS_V1_OUT_DQ')
    rows = [r for r in csv.DictReader(l for l in open(a.schedule) if not l.startswith('#'))]
    cells = {}
    for r in rows:
        f, t0, dur = float(r['freq']), float(r['fe_gps_start']), float(r['duration'])
        if not a.fmin <= f <= a.fmax:
            continue
        i = int((t0 + SETTLE - r0) * fs); n = int((dur - SETTLE - CUT) * fs)
        j = int((t0 + SETTLE + a.dt - s0) * fs)
        x, y = sig[j:j + n].copy(), ref[i:i + n]
        if a.inject:
            k = int(0.01 * fs)
            x += a.inject * (ref[i - k:i - k + n] - y.mean())
        R, S = demod(y, fs, f), demod(x, fs, f)
        cells.setdefault((float(r['vdc']), f), []).append((S / R, abs(S), abs(R)))

    print(f'{a.chan}, dt {a.dt} s, settle {SETTLE} s, inject {a.inject}')
    print(' V_dc    freq  N   |mean tf|   sd/sqrtN    phase    Z     p    |LES| median  |ref| median')
    pooled = {}
    mean_tf = {}
    for (vdc, f), v in sorted(cells.items()):
        tf = np.array([c[0] for c in v]); N = len(tf)
        m = tf.mean(); z = N * abs(m) ** 2 / np.mean(abs(tf) ** 2)
        err = np.std(tf) / np.sqrt(N)
        pooled.setdefault(vdc, []).append(z); mean_tf[(vdc, f)] = m
        print(f'{vdc:5.0f} {f:7.3f} {N:2d}  {abs(m):9.5f}  {err:9.5f}  {np.degrees(np.angle(m)):6.0f}  {z:5.2f}  '
              f'{np.exp(-z):.3f}  {np.median([c[1] for c in v]):8.3f}  {np.median([c[2] for c in v]):8.2f}')
    for vdc, zs in pooled.items():      # under noise 2Z ~ chi2(2) per cell, roughly
        pv = chi2.sf(2 * sum(zs), 2 * len(zs))
        print(f'V_dc {vdc:.0f}: pooled p {pv:.2g} ({norm.isf(max(pv, 1e-300)):.1f} sigma, {len(zs)} cells)')
    vs = sorted(pooled)
    if len(vs) == 2:
        for f in sorted({f for _, f in mean_tf}):
            if (vs[0], f) in mean_tf and (vs[1], f) in mean_tf:
                d = np.degrees(np.angle(mean_tf[(vs[1], f)] * np.conj(mean_tf[(vs[0], f)])))
                r = abs(mean_tf[(vs[0], f)]) / abs(mean_tf[(vs[1], f)])
                print(f'{f:7.3f} Hz: phase({vs[1]:.0f}) - phase({vs[0]:.0f}) {d:6.0f} deg, |tf {vs[0]:.0f} / tf {vs[1]:.0f}| {r:.2f}')


if __name__ == '__main__':
    main()
