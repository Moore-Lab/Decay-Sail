#!/usr/bin/env python3
"""Gate B input (2026-12-03, Mac session): full-circle trap after the 12-01 17:33 knock, from free coasts of nd2_alt_900_night.
Same method as ../spinup_spin_20261111/coast_trap.py (1/2 w^2 = E(t) - U(theta), U Fourier m 1..24, E poly order 4), fitted per
coast; coasts of both directions as a consistency check (the trap does not depend on direction). Read-only. D, not reviewed.
usage: python3 trap_postknock.py O02 O05 O10 ...   -> trap_postknock.json (mean over the coasts given) and per-coast summary"""
import json, os, sys
import numpy as np, pandas as pd
from scipy.signal import savgol_filter
HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-01/laser/nd2_alt_900_night')
M, NE, FPS = int(os.environ.get("TRAP_M", 24)), 4, 50.0
S = pd.read_csv(os.path.join(R, 'series.csv')).set_index('name')
T = pd.read_csv(os.path.join(R, 'tracker', 'blob_live_gps1480212097.csv'), comment='#', usecols=['frame', 'host_time', 'angle_deg', 'ncc'])
toff = np.median(T.host_time.values - T.frame.values / FPS); T['t'] = T.frame / FPS + toff   # jitter-free frame clock
grid = np.radians(np.arange(0, 360, 0.5)); out = []
for nm in sys.argv[1:]:
    s = S.loc[nm]; m = (T.t > s.field_off_host + 5) & (T.t < s.coast_end_host - 2)
    d = T[m]; th = np.degrees(np.unwrap(np.radians(d.angle_deg.values)))
    w = np.radians(savgol_filter(th, 9, 3, deriv=1, delta=1 / FPS)); k = d.ncc.values >= 0.85
    tt, x, ww = d.t.values[k], np.radians(th[k]), w[k]; ts = (tt - tt[0]) / (tt[-1] - tt[0])
    A = np.column_stack([ts ** p for p in range(NE + 1)] + sum([[-np.cos(j * x), -np.sin(j * x)] for j in range(1, M + 1)], []))
    c, *_ = np.linalg.lstsq(A, 0.5 * ww ** 2, rcond=None); u = c[NE + 1:]
    U = sum(u[2 * j - 2] * np.cos(j * grid) + u[2 * j - 1] * np.sin(j * grid) for j in range(1, M + 1))
    acc = -sum(j * (-u[2 * j - 2] * np.sin(j * grid) + u[2 * j - 1] * np.cos(j * grid)) for j in range(1, M + 1))
    out.append(dict(name=nm, dir=int(s.dir), U=U - U.min(), acc=acc, umin=np.degrees(grid[np.argmin(U)]), umax=np.degrees(grid[np.argmax(U)]),
                    barrier=float(U.max() - U.min()), f0=float(np.mean(np.abs(ww[:500])) / 2 / np.pi), n=int(k.sum())))
    print(f'{nm} dir {int(s.dir):+d}: frames {k.sum()}, f start {out[-1]["f0"]:.3f} Hz, U min {out[-1]["umin"]:.1f} deg, '
          f'max {out[-1]["umax"]:.1f}, barrier {out[-1]["barrier"]:.2f} rad^2/s^2, acc {acc.min():+.2f}..{acc.max():+.2f} rad/s^2')
acc = np.array([o['acc'] for o in out]); Um = np.array([o['U'] for o in out]).mean(0)
for o in out:
    print(f'  {o["name"]}: rms acc difference from the mean of the others {np.sqrt(np.mean((o["acc"] - np.delete(acc, out.index(o), 0).mean(0)) ** 2)):.2f} rad/s^2')
old = json.load(open(os.path.join(HERE, '..', 'spinup_spin_20261111', 'coast_trap.json')))
print(f'old 11-11 coast trap: U min {old["U_min_deg"]:.1f}, barrier {old["barrier_rad2_s2"]:.2f}, acc {old["acc_min"]:+.2f}..{old["acc_max"]:+.2f}')
json.dump(dict(note='post-knock trap, nd2_alt_900_night coasts ' + ' '.join(sys.argv[1:]) + '; D, not reviewed', theta_deg=list(np.degrees(grid)),
               U=list(Um - Um.min()), acc=list(acc.mean(0)), U_min_deg=float(np.degrees(grid[np.argmin(Um)])), barrier_rad2_s2=float(Um.max() - Um.min())),
          open(os.path.join(HERE, 'trap_postknock.json'), 'w'))
