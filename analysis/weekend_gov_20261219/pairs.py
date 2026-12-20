#!/usr/bin/env python3
"""Pair readout for the weekend runs from coasts_s1_*.csv. dgamma = gamma(-) - gamma(+) per pair; laser effect = on - off
(state dummies), optional order term and speed term (df = f_mean(-) - f_mean(+)); residual sd with dof correction.
usage: python3 pairs.py   (writes pairs_KEY.csv)"""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup')
def build(key, gov_series=None):
    c = pd.read_csv(f'{HERE}/coasts_s1_{key}.csv')
    if gov_series: c = c.merge(pd.read_csv(gov_series)[['name', 'gov']], on='name')
    rows = []
    for p, g in c.groupby('pair'):
        if set(g.dir) != {1, -1} or g.laser.nunique() != 1: continue
        m, pl = g[g.dir == -1].iloc[0], g[g.dir == 1].iloc[0]
        rows.append(dict(pair=p, dg=m.gamma - pl.gamma, l=int(m.laser == 'on'), o=int(g.sort_values('pos').iloc[0].dir == 1),
                         df=m.f_mean - pl.f_mean, fm=g.f_mean.mean(), gov=int(str(m.get('gov', 1)) in ('on', '1', 'True'))))
    P = pd.DataFrame(rows); P.to_csv(f'{HERE}/pairs_{key}.csv', index=False); return P
def fit(d, cols, lab):
    X = np.column_stack([np.ones(len(d))] + [d[c] for c in cols]); y = d.dg.values
    b, *_ = np.linalg.lstsq(X, y, rcond=None); r = y - X @ b; s2 = r @ r / (len(y) - X.shape[1])
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
    print(f"{lab:36s} n={len(d):2d} sd={np.sqrt(s2):5.2f}  " + '  '.join(f"{n}={v:+.2f}±{e:.2f}" for n, v, e in zip(['c'] + cols, b, se)))
for key, lab in (('1218', '12-18 governed night'), ('1219d', '12-19 day, no governor')):
    P = build(key); print(f'-- {lab}: df sd {P.df.std()*1e3:.2f} mHz, f_mean {P.fm.mean():.4f}')
    fit(P, ['l'], 'laser'); fit(P, ['l', 'o'], 'laser+order'); fit(P, ['l', 'df'], 'laser+speed')
P = build('1220n', f'{DB}/2026-12-19/laser/night_govpat/series.csv')
print('-- 12-19/20 interleaved night; cells (gov, laser, order):', P.groupby(['gov', 'l', 'o']).size().tolist())
for gv, nm in ((1, 'gov ON '), (0, 'gov OFF')):
    d = P[P.gov == gv]; print(f'   {nm}: df sd {d.df.std()*1e3:.2f} mHz, f_mean {d.fm.mean():.4f}')
    fit(d, ['l'], nm + ' laser'); fit(d, ['l', 'o'], nm + ' laser+order'); fit(d, ['l', 'df'], nm + ' laser+speed')
P['lg'] = P.l * P.gov; P['dfo'] = P.df * (1 - P.gov)
fit(P, ['l', 'gov', 'lg', 'o'], 'joint (no speed)'); fit(P, ['l', 'gov', 'lg', 'o', 'dfo'], 'joint + speed (gov off only)')
