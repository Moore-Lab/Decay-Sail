#!/usr/bin/env python3
"""G3: per-coast rotor edge heights vs per-coast gamma residual (Mac session, 2026-12-02). Read-only.
Method fixed with Molly 12-01 (README, G3 criteria): within each direction x laser state; three variables, counted for
significance: w0 height, w1 height (each minus the screw reference row when a screw table is given) and w0 - w1 (the
edge-height difference between the two rotor-angle windows, ~186 deg apart; called 'w0-w1' here, not 'tilt').
Inputs: per-coast gamma table from readout_curve.py --out (name, dir, state, g, t_mid); the run's series.csv (coast
times); z_loop_log.csv (per clip host_start/host_end, w0/w1_y_mean_px, w0/w1_y_sd_um); optional screw table (n, screw_y).
Clips used: fully inside [field_off + 5, coast_end - 2] and pass-to-pass sd <= SDMAX um in both windows.
Per coast: median over clips; error sd/sqrt(n). Residuals: minus the type mean. Pearson r with df = n - 4 (type means) - 2,
p x 3 (Bonferroni). Reliability of each variable: per-coast value from odd vs even clips, r across coasts (Spearman-Brown).
usage: python3 g3_correlate.py GAMMA_CSV SERIES_CSV Z_LOOP_LOG [--screw CSV] [--sdmax 3] [--tmax HOST] [--out CSV]"""
import argparse
import numpy as np, pandas as pd
from scipy import stats
UM = 1000 / 9.3   # um per px (A: scale 9.3 px/mm, README lever-arm section)
ap = argparse.ArgumentParser(); ap.add_argument('gamma'); ap.add_argument('series'); ap.add_argument('zlog')
ap.add_argument('--screw'); ap.add_argument('--sdmax', type=float, default=3.0); ap.add_argument('--tmax', type=float, default=np.inf)
ap.add_argument('--out'); a = ap.parse_args()
G = pd.read_csv(a.gamma).set_index('name'); S = pd.read_csv(a.series).set_index('name')
Z = pd.read_csv(a.zlog)
if a.screw:
    sc = pd.read_csv(a.screw); col = 'screw_y_px' if 'screw_y_px' in sc else 'screw_y'; key = 'n' if 'n' in sc else 'clip'
    Z = Z.merge(sc.groupby(key)[col].median().rename('screw').reset_index().rename(columns={key: 'n'}), on='n', how='left')
else:
    Z['screw'] = 0.0
Z['w0'] = (Z.w0_y_mean_px - Z.screw) * -UM; Z['w1'] = (Z.w1_y_mean_px - Z.screw) * -UM   # height up = positive, um
Z['w0-w1'] = Z.w0 - Z.w1
Z = Z[(Z.w0_y_sd_um <= a.sdmax) & (Z.w1_y_sd_um <= a.sdmax) & Z.w0.notna() & Z.w1.notna() & (Z.host_end <= a.tmax)]
Z['coast'] = None
for nm, r in S.iterrows():
    if nm in G.index and pd.notna(r.coast_end_host):
        m = (Z.host_start >= r.field_off_host + 5) & (Z.host_end <= min(r.coast_end_host - 2, a.tmax)); Z.loc[m, 'coast'] = nm
Z = Z[Z.coast.notna()].copy(); Z['k'] = Z.groupby('coast').cumcount()
V = ['w0', 'w1', 'w0-w1']
P = Z.groupby('coast')[V].median().join(Z.groupby('coast').size().rename('nclip'))
for v in V:
    P[v + '_err'] = Z.groupby('coast')[v].std() / np.sqrt(P.nclip)
d = G[['dir', 'state', 'g', 't_mid']].join(P, how='inner'); d['typ'] = list(zip(d.dir, d.state))
d['res'] = d.g - d.groupby('typ').g.transform('mean')
print(f'{len(d)} coasts with clips; clips per coast min {d.nclip.min()} median {d.nclip.median():.0f}; {len(Z)} clips (sd <= {a.sdmax} um)')
df = len(d) - 4 - 1   # 4 type means removed, 1 slope
for v in V:
    d[v + '_r'] = d[v] - d.groupby('typ')[v].transform('mean')
    r = np.corrcoef(d[v + '_r'], d.res)[0, 1]; t = r * np.sqrt(df / (1 - r ** 2)); p = 2 * stats.t.sf(abs(t), df)
    sl = np.polyfit(d[v + '_r'], d.res, 1)[0]
    odd = Z[Z.k % 2 == 1].groupby('coast')[v].median(); ev = Z[Z.k % 2 == 0].groupby('coast')[v].median()
    j = d.index.intersection(odd.index).intersection(ev.index)
    ty = (d.loc[j, 'dir'].astype(str) + d.loc[j, 'state']).values
    oo = odd[j].values - pd.Series(odd[j].values).groupby(ty).transform('mean').values
    ee = ev[j].values - pd.Series(ev[j].values).groupby(ty).transform('mean').values
    rel = np.corrcoef(oo, ee)[0, 1]; sb = 2 * rel / (1 + rel)
    print(f'{v:6s}: between-coast sd {d[v + "_r"].std(ddof=4):.2f} um, median per-coast error {d[v + "_err"].median():.2f} um; '
          f'r vs gamma residual {r:+.2f} (df {df}, p {p:.4f}, x3 {min(1, 3 * p):.4f}); slope {sl:+.2f} uHz/um; '
          f'odd/even-clip reliability r {rel:+.2f} (Spearman-Brown {sb:+.2f})')
print(f'gamma residual sd {d.res.std(ddof=4):.2f} uHz')
if a.out:
    d.drop(columns='typ').to_csv(a.out); print('->', a.out)
