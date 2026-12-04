#!/usr/bin/env python3
"""Trap cut-off check (2026-12-03): (1) fit U (M 24) on the first and last third of post-knock coasts: tracking ripple scales with w^2,
a real trap does not; (2) compare with the swing-derived trap of the 12-03 G1 re-measure (reviewer's weak-form hat fit, 123-195 deg).
Read-only. D, not reviewed. usage: python3 trap_check.py"""
import os, sys, numpy as np, pandas as pd
from scipy.signal import savgol_filter
HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-01/laser/nd2_alt_900_night')
S = pd.read_csv(os.path.join(R, 'series.csv')).set_index('name')
T = pd.read_csv(os.path.join(R, 'tracker', 'blob_live_gps1480212097.csv'), comment='#', usecols=['frame', 'host_time', 'angle_deg', 'ncc'])
toff = np.median(T.host_time.values - T.frame.values / 50); T['t'] = T.frame / 50 + toff
grid = np.radians(np.arange(0, 360, 0.5))
def fit(tt, x, ww, M, NE=2):
    ts = (tt - tt[0]) / (tt[-1] - tt[0])
    A = np.column_stack([ts ** p for p in range(NE + 1)] + sum([[-np.cos(j * x), -np.sin(j * x)] for j in range(1, M + 1)], []))
    c, *_ = np.linalg.lstsq(A, 0.5 * ww ** 2, rcond=None); u = c[NE + 1:]
    acc = -sum(j * (-u[2 * j - 2] * np.sin(j * grid) + u[2 * j - 1] * np.cos(j * grid)) for j in range(1, M + 1))
    amp = {j: np.hypot(u[2 * j - 2], u[2 * j - 1]) for j in range(1, M + 1)}
    return acc, amp
sys.path.insert(0, os.path.join(HERE, '..', 'spinup_g1_20261111', 'review_20261203'))
from integ import analyse
P, N, info = analyse('1203'); kn, c = info['knots'], info['c']; K = len(kn); sw = c[:K]   # F(theta) at knots, rad/s^2
for nm in ('O06', 'O11', 'O05'):
    s = S.loc[nm]; d = T[(T.t > s.field_off_host + 5) & (T.t < s.coast_end_host - 2)]
    th = np.degrees(np.unwrap(np.radians(d.angle_deg.values))); w = np.radians(savgol_filter(th, 9, 3, deriv=1, delta=0.02)); k = d.ncc.values >= 0.85
    tt, x, ww = d.t.values[k], np.radians(th[k]), w[k]; n = len(tt); parts = [slice(0, n // 3), slice(2 * n // 3, n)]
    res = [fit(tt[p], x[p], ww[p], 24) for p in parts]; f = [np.mean(np.abs(ww[p])) / 2 / np.pi for p in parts]
    print(f'{nm} dir {int(s.dir):+d}: mean f first third {f[0]:.3f} Hz, last third {f[1]:.3f} Hz (w^2 ratio {(f[0] / f[1]) ** 2:.2f})')
    print('   |U_m| first/last third, m = 1, 2, 3, 4, 8, 16, 24: ' + ', '.join(f'{m}: {res[0][1][m]:.3f}/{res[1][1][m]:.3f}' for m in (1, 2, 3, 4, 8, 16, 24)))
    for M in (4, 8, 12, 24):
        acc, _ = fit(tt, x, ww, M); a_k = np.interp(np.degrees(kn) % 360, np.degrees(grid), acc)
        m = (np.degrees(kn) > 128) & (np.degrees(kn) < 190)
        print(f'   M {M:2d}: vs swing trap 128-190 deg: rms diff {np.sqrt(np.mean((a_k[m] - sw[m]) ** 2)):.2f} rad/s^2 (swing trap rms {np.sqrt(np.mean(sw[m] ** 2)):.2f}), corr {np.corrcoef(a_k[m], sw[m])[0, 1]:+.2f}')
