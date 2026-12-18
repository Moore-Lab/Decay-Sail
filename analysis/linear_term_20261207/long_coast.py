#!/usr/bin/env python3
"""One long free coast: gamma and deceleration -df/dt = gamma*f in speed bins (Mac, 2026-12-07). Read-only.
usage: python3 long_coast.py TRACKER_CSV T0_HOST T1_HOST DIR REPO_DIR [--win 60]
Turns as readout_fixed_f.py; gamma per WIN-s window (linear ln f). Bins of 0.03 Hz: mean gamma, mean gamma*f, n windows."""
import argparse, os, sys
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('trk'); ap.add_argument('t0', type=float); ap.add_argument('t1', type=float)
ap.add_argument('dir', type=int); ap.add_argument('repo'); ap.add_argument('--win', type=float, default=60)
ap.add_argument("--fmax", type=float, default=0.70)
a = ap.parse_args()
sys.path.insert(0, os.path.join(a.repo, 'analysis', 'tilt_tuning_20261123'))
from tilt_readout import read_window, turns, FPS
R = read_window(os.path.expanduser(a.trk), a.t0, a.t1)
k, h, ang, rr, n = R.T; t = k / FPS; t = t + np.median(h - t) - a.t0
tr, _ = turns(t, np.degrees(np.unwrap(np.radians(ang))), a.dir, n >= 0.5)
T, F = tr[:, 0], tr[:, 1]
print(f'{len(T)} turns, {T.max():.0f} s, f {F[:5].mean():.3f} -> {F[-5:].mean():.3f} Hz')
W = []
for w0 in np.arange(0, T.max() - a.win, a.win):
    m = (T >= w0) & (T < w0 + a.win)
    if m.sum() >= 10: W.append((F[m].mean(), -1e6 * np.polyfit(T[m], np.log(F[m]), 1)[0]))
W = np.array(W)
print(' f bin (Hz) | windows | gamma (uHz) | -df/dt = gamma*f (1e-6 Hz/s)')
for lo in np.arange(0.15, a.fmax, 0.03):
    m = (W[:, 0] >= lo) & (W[:, 0] < lo + 0.03)
    if m.sum() < 2: continue
    g, gf = W[m, 1], W[m, 1] * W[m, 0]
    print(f' {lo:.2f}-{lo + 0.03:.2f} | {m.sum():3d} | {g.mean():6.1f} ± {g.std() / np.sqrt(m.sum()):4.1f} | {gf.mean():6.1f} ± {gf.std() / np.sqrt(m.sum()):4.1f}')
