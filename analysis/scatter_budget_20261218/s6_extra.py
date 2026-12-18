"""Extras: (a) coast-level residual structure (partner correlation, lag-1), (b) 1 Hz sensitivity to c-O17, (c) bounce-night-only LONO for the 30-37 Hz covariate. Writes extras.txt"""
import numpy as np, pandas as pd, sys, io
from scipy import stats
from common import *
out = io.StringIO()
def pr(*a): print(*a); print(*a, file=out)
C = pd.read_csv(f"{HERE}/coasts_all.csv", dtype={'night': str}); C = C[~C.excluded].copy()
P = pd.read_csv(f"{HERE}/pairs_all.csv", dtype={'night': str})
pr('(a) coast-level residual of gamma about a per-direction linear time trend + f_mean + laser-state offset (per night, per direction), uHz')
for n in NIGHTS:
    D = C[C.night == n].copy(); D['res'] = np.nan
    for d in (1, -1):
        m = (D['dir'] == d).values; A = np.column_stack([np.ones(m.sum()), D.clock_h[m], D.f_mean[m], (D.laser[m] == 'on').astype(float)]); y = D.gamma[m].values
        D.loc[m, 'res'] = y - A @ np.linalg.lstsq(A, y, rcond=None)[0]
    sd = D.res.std(); pv = D.pivot_table(index='pair', columns='dir', values='res').dropna()
    rho, rp = stats.pearsonr(pv[1], pv[-1])
    D = D.sort_values('host_fieldoff'); r = D.res.values; ac1 = np.corrcoef(r[:-1], r[1:])[0, 1]; ac2 = np.corrcoef(r[:-2], r[2:])[0, 1]
    # same-direction neighbours (coasts k and k+2 differ by pair, same dir pattern within pairs?) -> lag-1 within direction
    ac_d = np.mean([np.corrcoef(g.res.values[:-1], g.res.values[1:])[0, 1] for _, g in D.groupby('dir')])
    pr(f"  {n}: sd per-coast resid {sd:.2f}; partner (same pair) corr rho={rho:+.2f} (p={rp:.2f}, n={len(pv)}); lag-1 acf (coast order) {ac1:+.2f}, lag-2 {ac2:+.2f}; lag-1 within direction {ac_d:+.2f}; "
       f"sd(pair diff of resid)={np.sqrt(np.mean((pv[-1]-pv[1])**2)):.2f} vs sqrt(2)*sd={np.sqrt(2)*sd:.2f}")
pr('(b) 1 Hz night, excluding c-O17 as well (notes.py G1 set): pair scatter and speed slope')
Pn = P[P.night == '1217']; keep = ~Pn.pair.isin(C[(C.run == '1217c') & (C.name == 'O17')].pair)
def sd_state(Q, cols=()):
    st = (Q.laser == 'on').values; X = np.column_stack([~st, st] + [Q[c].values for c in cols]).astype(float); y = Q.dgamma.values
    b = np.linalg.lstsq(X, y, rcond=None)[0]; r = y - X @ b; return np.sqrt((r ** 2).sum() / (len(y) - X.shape[1])), b
for lab, Q in (('with O17', Pn), ('without O17', Pn[keep])):
    s0, _ = sd_state(Q); s1, b = sd_state(Q, ['d_f_mean']); pr(f"  {lab}: n={len(Q)} sd about state means {s0:.2f}; +speed {s1:.2f} (slope {b[2]:+.1f} uHz/Hz)")
pr('(c) 30-37 Hz covariate (z-scored within night) trained on the OTHER bounce night only (1204 <-> 1217), SUM / YAW / PIT channels')
def zc(Q, c): return (Q[c] / Q[c].std()).values
for ch in ('SUM', 'YAW', 'PIT'):
    c = f'd_les{ch}_b3037_rms'; res = {}
    for te, tr in (('1204', '1217'), ('1217', '1204')):
        Qt, Qe = P[P.night == tr].copy(), P[P.night == te].copy()
        # remove state means (+ speed only on the 0.47 Hz night) from y and cov in train
        def adj(Q, speed):
            st = (Q.laser == 'on').values; cols = [Q.dgamma.values, zc(Q, c)] + ([Q.d_f_mean.values] if speed else [])
            out_ = []
            for v in cols: v = v.copy(); v[st] -= v[st].mean(); v[~st] -= v[~st].mean(); out_.append(v)
            return out_
        tt = adj(Qt, tr == '1204'); X = np.column_stack(tt[1:]); b = np.linalg.lstsq(X, tt[0], rcond=None)[0]
        te_ = adj(Qe, te == '1204'); Xe = np.column_stack(te_[1:])
        # slope for the covariate from the other night; speed slope for 1204 taken from the 0.47 Hz nights 1127/1128/1206 (pooled), none for 1217
        if te == '1204':
            Z = P[P.night.isin(['1127', '1128', '1206'])]; ys = []; xs = []
            for nn, Q in Z.groupby('night'):
                a = adj(Q, True); ys.append(a[0]); xs.append(a[2])
            bs = np.linalg.lstsq(np.concatenate(xs)[:, None], np.concatenate(ys), rcond=None)[0][0]
            pred = Xe[:, 0] * b[0]; base = te_[0] - Xe[:, 1] * bs
        else:
            pred = Xe[:, 0] * b[0]; base = te_[0]
        n_ = len(base); res[te] = (np.sqrt((base ** 2).sum() / (n_ - 2)), np.sqrt(((base - pred) ** 2).sum() / (n_ - 2)), b[0])
    pr(f"  {ch}: " + '; '.join(f"test {k}: sd before {v[0]:.2f} -> after {v[1]:.2f} (z-slope from other night {v[2]:+.2f} uHz/sd)" for k, v in res.items()))
open(f"{HERE}/extras.txt", 'w').write(out.getvalue())
