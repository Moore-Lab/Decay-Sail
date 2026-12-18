"""Cross-night ranking of covariates (writes ranking.csv) and the variance budget (budget.csv)."""
import numpy as np, pandas as pd
from scipy import stats
from common import *
T = pd.read_csv(f"{HERE}/tests_pair.csv", dtype={'night': str}); P = pd.read_csv(f"{HERE}/pairs_all.csv", dtype={'night': str})
T['z'] = np.sign(T.pearson) * stats.norm.isf(np.clip(T.p_perm, 1e-6, 1) / 2)
rows = []
for (kind, cov), g in T.groupby(['kind', 'cov']):
    sg = np.sign(g.pearson); maj = np.sign(sg.sum()) or 1
    sig = g[(g.p_perm < 0.05)]
    nsig_same = int(((np.sign(sig.pearson) == maj)).sum()) if len(sig) else 0
    rows.append(dict(kind=kind, cov=cov, nights=len(g), mean_r=g.pearson.mean(), nights_same_sign=int((sg == maj).sum()), n_sig_p05_majority_sign=nsig_same,
                     n_sig_p05_any=len(sig), n_fwe05=int((g.p_fwe < 0.05).sum()), stouffer_z=g.z.sum() / np.sqrt(len(g)),
                     per_night=' '.join(f"{n}:{r:+.2f}" + ('*' if p < .05 else '') + ('#' if f < .05 else '') for n, r, p, f in zip(g.night, g.pearson, g.p_perm, g.p_fwe))))
K = pd.DataFrame(rows).sort_values(['n_sig_p05_majority_sign', 'stouffer_z'], key=lambda s: s if s.name == 'n_sig_p05_majority_sign' else -s.abs(), ascending=[False, True])
K.to_csv(f"{HERE}/ranking.csv", index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_colwidth', 120)
print(K.head(25).round(2).to_string())

# ---------- variance budget ----------
def sdev(r, k): return np.sqrt((r ** 2).sum() / (len(r) - k))
def part_state(Pn, y):       # remove laser-state means
    st = (Pn.laser == 'on').values; r = y.copy(); r[st] -= y[st].mean(); r[~st] -= y[~st].mean(); return r
def pooled_slopes(Ps, cols):
    """common slopes over nights: within-night, within-state demeaned OLS"""
    Y = []; X = []
    for n, Pn in Ps.groupby('night'):
        Pn = Pn.dropna(subset=['dgamma'] + cols); 
        if len(Pn) < 10: continue
        Y.append(part_state(Pn, Pn.dgamma.values)); X.append(np.column_stack([part_state(Pn, Pn[c].values) for c in cols]))
    Y = np.concatenate(Y); X = np.vstack(X); return np.linalg.lstsq(X, Y, rcond=None)[0]
def budget(night, cols, train_nights):
    Pn = P[P.night == night].dropna(subset=['dgamma'] + cols); y = Pn.dgamma.values
    r_raw = y - y.mean()
    r_state = part_state(Pn, y)
    out = dict(night=night, n=len(Pn), sd_raw_about_grand=sdev(r_raw, 1), sd_state=sdev(r_state, 2))
    # in-sample, all columns
    X = np.column_stack([part_state(Pn, Pn[c].values) for c in cols]); b = np.linalg.lstsq(X, r_state, rcond=None)[0]
    out['sd_insample'] = sdev(r_state - X @ b, 2 + len(cols)); out['b_insample'] = ' '.join(f"{v:.3g}" for v in b)
    tr = P[P.night.isin(train_nights)]; 
    if len(train_nights):
        bl = pooled_slopes(tr, cols); out['sd_lono'] = sdev(r_state - X @ bl, 2); out['b_lono'] = ' '.join(f"{v:.3g}" for v in bl)
    else: out['sd_lono'] = np.nan; out['b_lono'] = ''
    return out
def table(label, cols):
    rows = []
    for n in NIGHTS:
        if any(P[P.night == n][c].notna().sum() < 10 for c in cols): continue
        hz = ['1127', '1128', '1204', '1206'] if n != '1217' else ['1217']
        train = [m for m in hz if m != n]
        o = budget(n, cols, train); o['model'] = label; o['cols'] = '+'.join(cols); rows.append(o)
    return pd.DataFrame(rows)
for c in ['d_lesPIT_b3037_rms', 'd_lesYAW_b3037_rms', 'd_lesSUM_b3037_rms', 'd_prev_gamma', 'd_lesSUM_first10_sd']:
    P['z' + c] = P.groupby('night')[c].transform(lambda x: x / x.std())    # unit-free (per-night sd of the pair difference) so slopes transfer between nights
cands = [['d_f_mean']]
for c in ['zd_lesSUM_b3037_rms', 'zd_lesYAW_b3037_rms', 'zd_lesPIT_b3037_rms', 'zd_prev_gamma']: cands.append(['d_f_mean', c])
cands.append(['d_f_mean', 'zd_lesSUM_b3037_rms', 'zd_prev_gamma'])
B = pd.concat([table(f"model{i}", c) for i, c in enumerate(cands)], ignore_index=True)
B.to_csv(f"{HERE}/budget.csv", index=False)
print(B[['model', 'night', 'n', 'sd_raw_about_grand', 'sd_state', 'sd_insample', 'sd_lono', 'b_insample', 'b_lono']].round(2).to_string())
