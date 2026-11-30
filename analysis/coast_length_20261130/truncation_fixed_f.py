#!/usr/bin/env python3
"""Coast-length truncation at FIXED frequency (2026-11-30): for each coast keep only the first T s after field off + 5 s,
fit a quadratic in ln f to those turns, and evaluate gamma at a fixed frequency f_e (the established readout's way; a
fixed TIME mixes in the coast-to-coast spread of start speed). Pair dgamma, laser effect, pooled scatter vs T.
Writes truncation_fixed_f.csv."""
import csv, glob, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import early_coast as ec, window_readout as w  # noqa: E402
from tilt_readout import read_window, turns, FPS  # noqa: E402
CASES = [(120, 0.488), (180, 0.485), (240, 0.485), (300, 0.485), (420, 0.485), (180, 0.480), (300, 0.465), (420, 0.465)]
out = []
for tag, rd, td, note in ec.RUNS[3:]:
    run = ec.D + rd
    csvp = sorted(glob.glob(os.path.join(run, 'tracker', 'blob_live_gps*.csv')))[-1]
    TR = []
    for c in ec.coasts(run):
        R = read_window(csvp, c['t_off'] + 5, c['t_end'] - 2)
        if len(R) < 500: continue
        k, h, a, r, n = R.T; t = k / FPS; t = t + np.median(h - t) - (c['t_off'] + 5)
        tr, _ = turns(t, np.degrees(np.unwrap(np.radians(a))), c['dir'], n >= 0.5); TR.append((c, tr))
    print(f'== {tag} ({note})')
    for T, fe in CASES:
        rows, miss = [], 0
        for c, tr in TR:
            m = tr[:, 0] <= T
            if tr[m, 0].max() < 0.9 * T or tr[m, 1].min() > fe or tr[m, 1].max() < fe:
                miss += 1; continue
            p = np.polyfit(tr[m, 0], np.log(tr[m, 1]), 2); te = tr[m, 0][np.argmin(abs(tr[m, 1] - fe))]
            rows.append({**c, 'gamma': -1e6 * (2 * p[0] * te + p[1]), 't_mid': 0, 'f_w': fe})
        if len(rows) < 20: continue
        s, _ = w.summarise(rows)
        print(f'   T {T:3d}s  f_e {fe:.3f}  coasts used {len(rows)} (skip {miss})  pairs {s["n_on"]}/{s["n_off"]}  effect {s["effect"]:+5.2f} +- {s["err"]:.2f}  off {s["off"]:+5.2f}  scatter {s["scatter"]:5.2f}')
        out.append(dict(run=tag, T=T, f_e=fe, n_on=s['n_on'], n_off=s['n_off'], effect=round(s['effect'], 3), err=round(s['err'], 3), off=round(s['off'], 3), scatter=round(s['scatter'], 3)))
with open(os.path.join(HERE, 'truncation_fixed_f.csv'), 'w') as fh:
    wr = csv.DictWriter(fh, fieldnames=list(out[0])); wr.writeheader(); wr.writerows(out)
