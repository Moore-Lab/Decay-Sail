#!/usr/bin/env python3
"""Earlier nights (scatter_budget_20261218 pair tables): laser effect with the speed term on f_mean (method B, as before)
vs on the start speed (d_f0: phase-fit rate at the window start; first-turn rate for the 1 Hz nights). usage: python3 earlier_nights_speed.py"""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(HERE, '..', 'scatter_budget_20261218')
def fit(d, col=None):
    X = np.column_stack([np.ones(len(d)), (d.laser == 'on').astype(float)] + ([d[col]] if col else [])); y = d.dgamma.values
    b, *_ = np.linalg.lstsq(X, y, rcond=None); r = y - X @ b; s2 = r @ r / (len(y) - X.shape[1])
    return b, np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X))), np.sqrt(s2)
rows = []
print('night  n   none                f_mean term (slope)                  start-speed term (slope)             corr(d_f_mean-d_f0, dgamma)')
for n in ('1127', '1128', '1204', '1206', '1217'):
    P = pd.read_csv(f'{B}/pairs_{n}.csv'); P = P[np.isfinite(P.d_f0) & np.isfinite(P.d_f_mean)]
    b0, e0, s0 = fit(P); bm, em, sm = fit(P, 'd_f_mean'); bs, es, ss = fit(P, 'd_f0')
    r = np.corrcoef(P.d_f_mean - P.d_f0, P.dgamma)[0, 1]
    print(f'{n}  {len(P):2d}  {b0[1]:+.2f}±{e0[1]:.2f} sd {s0:.2f}   {bm[1]:+.2f}±{em[1]:.2f} ({bm[2]:+.0f}±{em[2]:.0f}) sd {sm:.2f}   '
          f'{bs[1]:+.2f}±{es[1]:.2f} ({bs[2]:+.0f}±{es[2]:.0f}) sd {ss:.2f}   {r:+.2f}   d_f0 sd {1e3*P.d_f0.std():.1f} mHz')
    rows.append(dict(night=n, n=len(P), none=b0[1], none_err=e0[1], none_sd=s0, fmean=bm[1], fmean_err=em[1], fmean_slope=bm[2], fmean_sd=sm,
                     fstart=bs[1], fstart_err=es[1], fstart_slope=bs[2], fstart_sd=ss, corr=r))
pd.DataFrame(rows).to_csv(f'{HERE}/earlier_nights_speed.csv', index=False, float_format='%.3f')
