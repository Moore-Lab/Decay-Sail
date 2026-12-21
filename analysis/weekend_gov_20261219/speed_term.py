#!/usr/bin/env python3
"""Why the speed term is steep on governed pairs: f_mean (mean rate over the fit window) depends on gamma itself.
Compares the speed term on df_mean = f_mean(-) - f_mean(+) with one on df_start = f_start(-) - f_start(+) (phase-fit rate
at the window start, set by the spin-up, not by the coast's own decay). usage: python3 speed_term.py (writes speed_term.png)"""
import os, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup')
def pairs(key, gov=None):
    c = pd.read_csv(f'{HERE}/coasts_s1_{key}.csv')
    if key == '1220n': c = c.merge(pd.read_csv(f'{DB}/2026-12-19/laser/night_govpat/series.csv')[['name', 'gov']], on='name')
    out = []
    for p, g in c.groupby('pair'):
        if set(g.dir) != {1, -1} or g.laser.nunique() != 1: continue
        m, pl = g[g.dir == -1].iloc[0], g[g.dir == 1].iloc[0]
        out.append(dict(dg=m.gamma - pl.gamma, l=int(m.laser == 'on'), dfm=1e3 * (m.f_mean - pl.f_mean), dfs=1e3 * (m.f_start - pl.f_start),
                        win=g.win_s.mean(), f0=g.f_start.mean(), gov=str(m.get('gov', 'on'))))
    P = pd.DataFrame(out); return P if gov is None else P[P.gov == gov]
def fit(P, col=None):
    X = np.column_stack([np.ones(len(P)), P.l] + ([P[col]] if col else [])); y = P.dg.values
    b, *_ = np.linalg.lstsq(X, y, rcond=None); r = y - X @ b; s2 = r @ r / (len(y) - X.shape[1])
    return b, np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X))), np.sqrt(s2)
SETS = [('12-18 governed', pairs('1218')), ('12-19/20 governor on', pairs('1220n', 'on')),
        ('12-19/20 governor off', pairs('1220n', 'off')), ('12-19 day, no governor', pairs('1219d'))]
print('k = d f_mean / d gamma expected = -f0*T/2 (mHz per uHz)')
fig, ax = plt.subplots(3, 4, figsize=(17, 12))
for j, (lab, P) in enumerate(SETS):
    k = -(P.f0 * P.win / 2).mean() * 1e-3                       # mHz per uHz
    b0, e0, s0 = fit(P); bm, em, sm = fit(P, 'dfm'); bs, es, ss = fit(P, 'dfs')
    print(f'{lab:24s} n={len(P)} k={k:+.4f} mHz/uHz | sd dfm {P.dfm.std():.2f} dfs {P.dfs.std():.2f} mHz | corr(dfm-dfs, dg) {np.corrcoef(P.dfm-P.dfs, P.dg)[0,1]:+.2f}')
    print(f'   none: laser {b0[1]:+.2f}±{e0[1]:.2f} sd {s0:.2f} | f_mean term: laser {bm[1]:+.2f}±{em[1]:.2f} slope {bm[2]*1e3:+.0f}±{em[2]*1e3:.0f} uHz/Hz sd {sm:.2f}'
          f' | f_start term: laser {bs[1]:+.2f}±{es[1]:.2f} slope {bs[2]*1e3:+.0f}±{es[2]*1e3:.0f} uHz/Hz sd {ss:.2f}')
    for i, (col, b, e, nm) in enumerate(((None, None, None, ''), ('dfm', bm, em, 'f_mean'), ('dfs', bs, es, 'f_start'))):
        a = ax[i, j]; x = P.dfm if col is None else P[col]
        if col is None:   # mechanical check: (dfm - dfs) vs dg, with the expected line k
            a.scatter(P.dg, P.dfm - P.dfs, c=np.where(P.l == 1, 'C3', 'C0'), s=18)
            xx = np.linspace(P.dg.min(), P.dg.max(), 2); a.plot(xx, k * xx + np.median(P.dfm - P.dfs - k * P.dg), 'k--', lw=1, label=f'expected slope {k:.3f} mHz/µHz')
            a.set_xlabel('Δγ (µHz)'); a.set_ylabel('df_mean − df_start (mHz)'); a.legend(fontsize=7); a.set_title(lab, fontsize=10); continue
        for l_, c_ in ((0, 'C0'), (1, 'C3')):
            q = P[P.l == l_]; a.scatter(q[col], q.dg, color=c_, s=18, label=f'laser {"on" if l_ else "off"}')
            xx = np.linspace(x.min(), x.max(), 2); a.plot(xx, b[0] + b[1] * l_ + b[2] * xx, color=c_, lw=1)
        a.set_xlabel(f'{"df_mean" if col == "dfm" else "df_start"} = f(−) − f(+) (mHz)'); a.set_ylabel('Δγ (µHz)')
        a.set_title(f'{nm} term: laser {b[1]:+.2f}±{e[1]:.2f}, slope {b[2]*1e3:+.0f}±{e[2]*1e3:.0f} µHz/Hz', fontsize=9)
        if j == 0: a.legend(fontsize=7)
fig.suptitle('Row 1: f_mean difference minus start-speed difference vs Δγ (does f_mean follow γ?).  Row 2: speed term on f_mean.  Row 3: speed term on f_start', fontsize=11)
fig.tight_layout(); fig.savefig(f'{HERE}/speed_term.png', dpi=100)
