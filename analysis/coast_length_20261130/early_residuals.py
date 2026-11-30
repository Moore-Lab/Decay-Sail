#!/usr/bin/env python3
"""Spin-up after-effect test (2026-11-30): gamma in 30 s windows of every coast, minus the night's gamma-vs-speed curve,
as a function of time since field off. Per night: fit gamma_w = a_s + b/f + c/f^2 over all windows (a_s = one offset per
dir x laser state), residual r. Then per 30 s time bin: mean r by direction, sd of r, n. A spin-up after-effect would
show as early bins with a mean offset (opposite for + and - if it is a torque) or a larger sd than later bins.
Also: per coast, mean r over the first 60 s vs spin-up duration (Spearman). Writes early_residuals.csv,
plots/early_residuals.png."""
import csv, glob, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import early_coast as ec  # noqa: E402
from tilt_readout import read_window, turns, FPS  # noqa: E402
BW = 30.0


def spearman(x, y):
    rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y)); return np.corrcoef(rx, ry)[0, 1]


rows, plotd = [], {}
for tag, rd, td, note in ec.RUNS[1:]:
    run = ec.D + rd
    csvp = sorted(glob.glob(os.path.join(ec.D + td if td else run, 'tracker' if not td else '', 'blob_live_gps*.csv')))[-1]
    W = []
    for ci, c in enumerate(ec.coasts(run)):
        t0 = c['t_off'] + 5; R = read_window(csvp, t0, c['t_end'] - 2)
        if len(R) < 500: continue
        k, h, a, r, n = R.T; t = k / FPS; t = t + np.median(h - t) - t0
        tr, _ = turns(t, np.degrees(np.unwrap(np.radians(a))), c['dir'], n >= 0.5)
        for j in range(int(tr[-1, 0] // BW)):
            s = (tr[:, 0] >= j * BW) & (tr[:, 0] < (j + 1) * BW)
            if s.sum() < 8: continue
            g = -1e6 * np.polyfit(tr[s, 0], np.log(tr[s, 1]), 1)[0]
            W.append((ci, c['dir'], c['state'] == 'on', 5 + (j + 0.5) * BW, tr[s, 1].mean(), g, c['spin']))
    W = np.array(W); ci, d, on, tm, f, g = W[:, 0], W[:, 1], W[:, 2], W[:, 3], W[:, 4], W[:, 5]
    X = np.column_stack([(d == 1) & ~(on == 1), (d == -1) & ~(on == 1), (d == 1) & (on == 1), (d == -1) & (on == 1), 1 / f, 1 / f ** 2]).astype(float)
    keep = np.abs(g - np.median(g)) < 10 * np.median(np.abs(g - np.median(g)))
    beta = np.linalg.lstsq(X[keep], g[keep], rcond=None)[0]; res = g - X @ beta
    print(f'== {tag} ({note}): {int(ci.max()) + 1} coasts, {len(g)} windows; residual sd all {np.std(res[keep]):.2f} uHz')
    print('   t(s)   n    mean r(+)  mean r(-)   r(-)-r(+)   sd r')
    T = np.unique(tm); pd = []
    for tt in T:
        m = (tm == tt) & keep
        if m.sum() < 20: continue
        mp, mm = res[m & (d == 1)].mean(), res[m & (d == -1)].mean()
        print(f'   {tt:5.0f} {m.sum():4d}   {mp:+7.2f}    {mm:+7.2f}    {mm - mp:+7.2f}    {res[m].std():6.2f}')
        rows.append(dict(run=tag, t=tt, n=int(m.sum()), r_plus=round(mp, 3), r_minus=round(mm, 3), sd=round(res[m].std(), 3)))
        pd.append((tt, mp, mm, res[m].std()))
    plotd[tag] = np.array(pd)
    # first-60 s residual per coast vs spin-up time
    e = [(res[(ci == k) & (tm < 65) & keep].mean(), W[ci == k, 6][0], W[ci == k, 1][0]) for k in np.unique(ci) if np.any((ci == k) & (tm < 65) & keep)]
    e = np.array(e)
    for dd, nm in ((1, '+'), (-1, '-')):
        m = e[:, 2] == dd
        print(f'   first 60 s residual vs spin-up duration, {nm} coasts: spearman {spearman(e[m, 1], e[m, 0]):+.2f} (n {m.sum()})')
with open(os.path.join(HERE, 'early_residuals.csv'), 'w') as fh:
    wr = csv.DictWriter(fh, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
for tag, P in plotd.items():
    l, = ax[0].plot(P[:, 0], P[:, 2] - P[:, 1], 'o-', label=tag); ax[1].plot(P[:, 0], P[:, 3], 'o-', color=l.get_color(), label=tag)
ax[0].set_ylabel('mean residual, - coasts minus + coasts (uHz)'); ax[1].set_ylabel('sd of window residuals (uHz)')
for a in ax: a.set_xlabel('time since field off (s), 30 s windows'); a.grid(alpha=.3); a.legend(fontsize=8)
ax[0].set_title('direction-dependent offset vs time (gamma-vs-speed removed)'); ax[1].set_title('residual spread vs time')
fig.tight_layout(); os.makedirs(os.path.join(HERE, 'plots'), exist_ok=True); fig.savefig(os.path.join(HERE, 'plots', 'early_residuals.png'), dpi=120)
