#!/usr/bin/env python3
"""How alike are coasts of the same type, and does that depend on how far apart in time they are? (Mac session, 2026-12-01.)
Read-only, on the per-coast tables from readout_fixed_f.py (gamma 'gc' = method B at 0.485 Hz, 'jk' = within-coast jackknife).
Type = (direction, laser state). Residual = gc - that type's mean over the night (no drift removed, so drift shows).
Semivariogram: for every pair of same-type coasts i, j: d = gc_i - gc_j, lag = |t_i - t_j|; per lag bin sqrt(mean(d^2)/2).
For independent coasts this is flat at the per-coast sd; drift makes it grow with lag; the floor expected from
within-coast noise alone is the rms jackknife.
usage: python3 coast_structure.py OUT_PNG_PREFIX LABEL=coasts.csv [LABEL=coasts.csv ...]"""
import sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

out, runs = sys.argv[1], [a.split('=', 1) for a in sys.argv[2:]]
TYPES = [((1, 'off'), '#1f3a68', 'o', 'none'), ((1, 'on'), '#1f3a68', 'o', 'full'),
         ((-1, 'off'), '#2a8c8c', 's', 'none'), ((-1, 'on'), '#2a8c8c', 's', 'full')]
BINS = np.array([0, 0.5, 1, 2, 3, 4, 6, 8, 11, 15])
fig, ax = plt.subplots(len(runs), 1, figsize=(10, 2.6 * len(runs)), sharex=True, squeeze=False)
fv, av = plt.subplots(figsize=(7, 4.5))
for k, (lab, path) in enumerate(runs):
    C = pd.read_csv(path); C['h'] = (C.t_mid - C.t_mid.min()) / 3600
    C['res'] = C.gc - C.groupby(['dir', 'state']).gc.transform('mean')
    a = ax[k, 0]
    for (d, s), col, m, fill in TYPES:
        S = C[(C.dir == d) & (C.state == s)]
        a.errorbar(S.h, S.res, S.jk, fmt=m, ms=5, color=col, mfc=col if fill == 'full' else 'white', elinewidth=1,
                   label=f'{"+" if d == 1 else "−"} dir, laser {s}')
    a.axhline(0, color='0.6', lw=0.8)
    half = C.h < C.h.median()
    sd1, sd2 = C.res[half].std(ddof=4), C.res[~half].std(ddof=4)
    a.set_title(f'{lab}: γ − own-type mean; sd {C.res.std(ddof=4):.2f} µHz (first half {sd1:.2f}, second half {sd2:.2f}); '
                f'rms within-coast {np.sqrt((C.jk ** 2).mean()):.2f}', fontsize=9, loc='left')
    a.set_ylabel('µHz'); a.grid(alpha=0.3)
    print(f'{lab}: n={len(C)}, residual sd {C.res.std(ddof=4):.2f} (halves {sd1:.2f} / {sd2:.2f}), rms jk {np.sqrt((C.jk ** 2).mean()):.2f} uHz')
    # semivariogram over same-type coast pairs
    L, D = [], []
    for (d, s), *_ in TYPES:
        S = C[(C.dir == d) & (C.state == s)]
        h, g = S.h.values, S.gc.values
        i, j = np.triu_indices(len(S), 1); L.append(abs(h[i] - h[j])); D.append(g[i] - g[j])
    L, D = np.concatenate(L), np.concatenate(D)
    idx = np.digitize(L, BINS) - 1; xs, ys, ns = [], [], []
    for b in range(len(BINS) - 1):
        sel = idx == b
        if sel.sum() >= 5: xs.append(L[sel].mean()); ys.append(np.sqrt(np.mean(D[sel] ** 2) / 2)); ns.append(sel.sum())
    print('   lag h -> rms same-type difference/sqrt2 (n pairs): ' + ', '.join(f'{x:.1f}: {y:.2f} ({n})' for x, y, n in zip(xs, ys, ns)))
    line, = av.plot(xs, ys, 'o-', lw=2, ms=6, label=lab)
    av.axhline(np.sqrt((C.jk ** 2).mean()), color=line.get_color(), ls=':', lw=1.2)
ax[0, 0].legend(fontsize=7, ncol=4, loc='upper right')
ax[-1, 0].set_xlabel('hours since run start')
fig.tight_layout(); fig.savefig(out + '_residuals.png', dpi=130)
av.set_xlabel('time between the two coasts (h)'); av.set_ylabel('rms difference / √2 (µHz)')
av.set_title('Same-type coasts: how different, vs how far apart in time\n(dotted: expected from within-coast noise alone)', fontsize=10)
av.set_ylim(0, None); av.grid(alpha=0.3); av.legend(fontsize=8)
fv.tight_layout(); fv.savefig(out + '_vs_lag.png', dpi=130)
print('->', out + '_residuals.png', out + '_vs_lag.png')
