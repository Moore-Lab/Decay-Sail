#!/usr/bin/env python3
"""Pair scatter of dgamma vs WHERE in the coast gamma is evaluated (2026-11-30). One quadratic in ln f over each whole
coast (field off + 5 s to coast end - 2 s); gamma = -d ln f/dt evaluated at t_e s after field off; dgamma, laser effect
and pooled pair scatter for each t_e. Also the median formal (fit) error of dgamma at t_e, for comparison.
Writes scatter_vs_eval_time.csv."""
import csv, glob, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import early_coast as ec, window_readout as w  # noqa: E402
from tilt_readout import read_window, turns, FPS  # noqa: E402

TE = [20, 60, 100, 140, 180, 220, 260, 300, 340, 380, 420, 500, 580]
out = []
for tag, rd, td, note in ec.RUNS[1:]:
    run = ec.D + rd
    csvp = sorted(glob.glob(os.path.join(ec.D + td if td else run, 'tracker' if not td else '', 'blob_live_gps*.csv')))[-1]
    C = ec.coasts(run); per = {te: [] for te in TE}; ferr = {te: [] for te in TE}
    for c in C:
        t0 = c['t_off'] + 5; R = read_window(csvp, t0, c['t_end'] - 2)
        if len(R) < 500: continue
        k, h, a, r, n = R.T; t = k / FPS; t = t + np.median(h - t) - t0
        tr, _ = turns(t, np.degrees(np.unwrap(np.radians(a))), c['dir'], n >= 0.5)
        p, cov = np.polyfit(tr[:, 0], np.log(tr[:, 1]), 2, cov=True)
        for te in TE:
            if te > tr[-1, 0] - 10: continue
            J = np.array([2 * (te - 5), 1, 0])
            per[te].append({**c, 'gamma': -1e6 * (J @ p), 't_mid': 0, 'f_w': 0}); ferr[te].append(1e6 * np.sqrt(J @ cov @ J))
    print(f'== {tag} ({note})')
    for te in TE:
        if len(per[te]) < 20: continue
        try: s, _ = w.summarise(per[te])
        except Exception: continue
        fe = np.sqrt(2) * np.median(ferr[te])
        print(f'   t_e {te:4d}s  pairs {s["n_on"]}/{s["n_off"]}  effect {s["effect"]:+6.2f} +- {s["err"]:.2f}  off {s["off"]:+6.2f}  scatter {s["scatter"]:5.2f}  formal {fe:5.2f}')
        out.append(dict(run=tag, t_e=te, n_on=s['n_on'], n_off=s['n_off'], effect=round(s['effect'], 3), err=round(s['err'], 3),
                        off=round(s['off'], 3), scatter=round(s['scatter'], 3), formal=round(fe, 3)))
with open(os.path.join(HERE, 'scatter_vs_eval_time.csv'), 'w') as fh:
    wr = csv.DictWriter(fh, fieldnames=list(out[0])); wr.writeheader(); wr.writerows(out)
