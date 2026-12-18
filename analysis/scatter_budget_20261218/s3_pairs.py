"""Assemble per-coast tables (one per night + combined) and per-pair tables; run the covariate tests. Outputs: coasts_<night>.csv, coasts_all.csv, pairs_<night>.csv, pairs_all.csv, tests_pair.csv"""
import numpy as np, pandas as pd, sys
from scipy import stats
from common import *
rng = np.random.default_rng(20261218)
EXCL = {('1217c', 'O20')}   # never reached 1 Hz (brief)
frames = []
for k in RUNS:
    d = pd.read_csv(f"{CACHE}/coasts_s2_{k}.csv"); d['excluded'] = [(k, n) in EXCL or not np.isfinite(g) for n, g in zip(d.name, d.gamma)]; frames.append(d)
C = pd.concat(frames, ignore_index=True); C['night'] = C.night.astype(str)
C['f0'] = np.where(C.run.str.startswith('1217'), C.f_first_turn, C.f_start_pf)   # speed at window start
# 12-04 temperatures
t4 = pd.read_csv(f"{R}/2026-12-04/laser/nd2_alt_420_L3200_cbm/readout/coast_temps_nd2_alt_420_L3200_cbm.csv").rename(columns={'ext_T0': 'temp_ext', 'int_T': 'temp_int', 'rh': 'rh'})
C = C.merge(t4[['name', 'temp_ext', 'temp_int', 'rh']].assign(run='1204'), on=['run', 'name'], how='left')
C['prev_gamma'] = C.groupby('run').gamma.shift(1)   # previous coast in the run (NaN after an excluded coast is kept as logged gamma)
C['prev_gamma_dir_same'] = C.same_dir_as_prev
C['abs_clock_h'] = C.clock_h
C['gamma_pf_minus_gamma'] = C.gamma_pf - C.gamma
C.to_csv(f"{HERE}/coasts_all.csv", index=False)
for n in NIGHTS: C[C.night == n].to_csv(f"{HERE}/coasts_{n}.csv", index=False)
COVS = ['f0', 'f_start', 'f_mean', 'f_last3', 'f_start_err', 'spinup_dur', 'field_on_dur', 'gap_prev_s', 'stop_ontarget', 'gov_up', 'gov_brake', 'prev_gamma', 'same_dir_as_prev',
        'lesPIT_first10_mean', 'lesPIT_first10_sd', 'lesYAW_first10_mean', 'lesYAW_first10_sd', 'lesSUM_first10_mean', 'lesSUM_first10_sd',
        'lesPIT_win_mean', 'lesPIT_win_sd', 'lesYAW_win_mean', 'lesYAW_win_sd', 'lesSUM_win_mean', 'lesSUM_win_sd',
        'lesPIT_b3037_rms', 'lesYAW_b3037_rms', 'lesSUM_b3037_rms',
        'r_mean', 'r_sd', 'ncc_mean', 'frac_ncc_lt07', 'pd_mean', 'pd_sd', 'temp_ext', 'temp_int', 'rh', 'clock_h', 'phase_rms_deg']
SPEED = 'f_mean'
def build_pairs(night):
    D = C[(C.night == night) & ~C.excluded]
    rows = []
    for p, g in D.groupby('pair'):
        if len(g) != 2 or set(g['dir']) != {1, -1} or g.laser.nunique() != 1: continue
        m = g[g['dir'] == -1].iloc[0]; q = g[g['dir'] == 1].iloc[0]
        row = dict(night=night, pair=p, laser=m.laser, dgamma=m.gamma - q.gamma, gmean=(m.gamma + q.gamma) / 2, t_h=(m.clock_h + q.clock_h) / 2, name_m=m['name'], name_p=q['name'])
        for c in COVS:
            row['d_' + c] = m[c] - q[c]; row['m_' + c] = (m[c] + q[c]) / 2
        rows.append(row)
    return pd.DataFrame(rows)
P = pd.concat([build_pairs(n) for n in NIGHTS], ignore_index=True); P.to_csv(f"{HERE}/pairs_all.csv", index=False)
for n in NIGHTS: P[P.night == n].to_csv(f"{HERE}/pairs_{n}.csv", index=False)

def design(Pn, cols=()):
    """state dummies + optional columns"""
    st = (Pn.laser == 'on').astype(float).values
    return np.column_stack([1 - st, st] + [Pn[c].values for c in cols])
def resid_of(y, X):
    b, *_ = np.linalg.lstsq(X, y, rcond=None); return y - X @ b, b
def corr_cols(y, X):   # y (P,n) perms; X (n,k) with NaN; returns (P,k)
    M = np.isfinite(X).astype(float); Xz = np.where(M > 0, X, 0.0); n = M.sum(0)
    Sx = Xz.sum(0); Sxx = (Xz ** 2).sum(0); Sy = y @ M; Syy = (y ** 2) @ M; Sxy = y @ Xz
    with np.errstate(all='ignore'):
        return (n * Sxy - Sx * Sy) / np.sqrt((n * Sxx - Sx ** 2) * (n * Syy - Sy ** 2))
NPERM = 10000
out = []
for night in NIGHTS:
    Pn = P[P.night == night].reset_index(drop=True)
    y = Pn.dgamma.values
    r0, _ = resid_of(y, design(Pn)); rs, bs = resid_of(y, design(Pn, ['d_' + SPEED]))
    Pn['resid_state'] = r0; Pn['resid_speed'] = rs
    P.loc[P.night == night, 'resid_state'] = r0; P.loc[P.night == night, 'resid_speed'] = rs
    st = (Pn.laser == 'on').values
    pp = pd.Series(rs).shift(1).values; pp[np.r_[False, np.diff(Pn.pair.values) > 1]] = np.nan   # previous pair's residual (NaN across a gap/run join)
    Pn['d_prevpair_resid'] = pp; P.loc[P.night == night, 'd_prevpair_resid'] = pp
    for kind in ('d', 'm'):
        cols = [kind + '_' + c for c in COVS + (['prevpair_resid'] if kind == 'd' else []) if (kind + '_' + c) in Pn and Pn[kind + '_' + c].notna().sum() >= 10 and Pn[kind + '_' + c].std() > 0]
        X = Pn[cols].values.astype(float)
        # permute residual within laser state
        perms = np.empty((NPERM, len(rs)))
        for i in range(NPERM):
            q = rs.copy()
            for s_ in (True, False):
                ix = np.where(st == s_)[0]; q[ix] = rs[rng.permutation(ix)]
            perms[i] = q
        r_obs = corr_cols(rs[None, :], X)[0]; rp = corr_cols(perms, X)
        p_nom = ((np.abs(rp) >= np.abs(r_obs) - 1e-12).sum(0) + 1) / (NPERM + 1)
        mx = np.nanmax(np.abs(rp), axis=1); p_fwe = ((mx[:, None] >= np.abs(r_obs)[None, :] - 1e-12).sum(0) + 1) / (NPERM + 1)
        for j, c in enumerate(cols):
            ok = np.isfinite(X[:, j]); sp = stats.spearmanr(X[ok, j], rs[ok])
            out.append(dict(night=night, kind=kind, cov=c[2:], n=int(ok.sum()), pearson=r_obs[j], spearman=sp[0], p_perm=p_nom[j], p_fwe=p_fwe[j], n_tests=len(cols)))
T = pd.DataFrame(out); T.to_csv(f"{HERE}/tests_pair.csv", index=False)
P.to_csv(f"{HERE}/pairs_all.csv", index=False)
for n in NIGHTS: P[P.night == n].to_csv(f"{HERE}/pairs_{n}.csv", index=False)
print(P.groupby('night').size().to_dict())
print(P.groupby('night')[['dgamma', 'resid_state', 'resid_speed']].agg(lambda x: np.sqrt((x ** 2).mean())).round(2))
for n in NIGHTS:
    Pn = P[P.night == n]; r0, _ = resid_of(Pn.dgamma.values, design(Pn)); rs, b = resid_of(Pn.dgamma.values, design(Pn, ['d_f_mean']))
    print(n, 'n', len(Pn), 'sd state-only', np.sqrt((r0**2).sum()/(len(r0)-2)).round(2), 'sd +speed', np.sqrt((rs**2).sum()/(len(rs)-3)).round(2), 'slope uHz per Hz', b[2].round(1), 'r(dg resid,dfmean)', np.corrcoef(r0, Pn.d_f_mean)[0,1].round(3))
for kind in ('d', 'm'):
    t = T[T.kind == kind]; print(kind, 'top per night'); print(t.sort_values('p_perm').groupby('night').head(4)[['night','cov','n','pearson','spearman','p_perm','p_fwe']].round(3).to_string())
