"""Task 5 (direction) and Task 2 (settling). Writes direction.csv, settling.csv, settling.png"""
import numpy as np, pandas as pd
from scipy import stats
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from common import *
C = pd.read_csv(f"{HERE}/coasts_all.csv", dtype={'night': str}); C = C[~C.excluded]
# ---------- Task 5 ----------
rows = []
for n in NIGHTS:
    D = C[C.night == n]; r = dict(night=n)
    res = {}
    for d in (1, -1):
        g = D[D['dir'] == d]; x = g.clock_h.values; y = g.gamma.values
        A = np.column_stack([np.ones_like(x), x]); b = np.linalg.lstsq(A, y, rcond=None)[0]; e1 = y - A @ b
        A2 = np.column_stack([A, g.f_mean.values]); b2 = np.linalg.lstsq(A2, y, rcond=None)[0]; e2 = y - A2 @ b2
        res[d] = (e1, e2)
        s = '+' if d == 1 else '-'
        r.update({f'n_{s}': len(g), f'gamma_mean_{s}': y.mean(), f'sd_raw_{s}': y.std(ddof=1), f'sd_trend_{s}': np.sqrt((e1**2).sum()/(len(y)-2)), f'sd_trend_speed_{s}': np.sqrt((e2**2).sum()/(len(y)-3)),
                  f'slope_g_vs_fmean_{s}': b2[2], f'f0_mean_{s}': g.f0.mean(), f'f0_sd_{s}': g.f0.std(ddof=1), f'fmean_mean_{s}': g.f_mean.mean(), f'fmean_sd_{s}': g.f_mean.std(ddof=1),
                  f'spinup_dur_mean_{s}': g.spinup_dur.mean(), f'spinup_dur_sd_{s}': g.spinup_dur.std(ddof=1), f'g_first120_minus_late_{s}': (g[['gw0', 'gw60']].mean(1) - g[['gw180', 'gw240', 'gw300']].mean(1)).mean()})
    r['levene_p_trend'] = stats.levene(res[1][0], res[-1][0])[1]; r['levene_p_trend_speed'] = stats.levene(res[1][1], res[-1][1])[1]
    r['levene_p_f0'] = stats.levene(D[D['dir'] == 1].f0, D[D['dir'] == -1].f0)[1]
    r['ttest_f0_p'] = stats.ttest_ind(D[D['dir'] == 1].f0, D[D['dir'] == -1].f0, equal_var=False)[1]
    rows.append(r)
Dr = pd.DataFrame(rows); Dr.to_csv(f"{HERE}/direction.csv", index=False)
pd.set_option('display.width', 250)
print(Dr.set_index('night').T.round(4).to_string())
# ---------- Task 2 ----------
W = list(range(0, 420, 60)); S = []
for n in NIGHTS:
    for d in (1, -1):
        g = C[(C.night == n) & (C['dir'] == d)]
        for w in W:
            v = g[f'gw{w}'].dropna()
            # expected fit noise: OLS standard error of the slope of ln f for each coast's window turns
            ses = []
            for _, c in g.iterrows():
                tf = np.load(f"{CACHE}/turns_{c.run}.npz")[c['name']]; m = (tf[:, 0] >= w) & (tf[:, 0] < w + 60)
                if m.sum() >= 8:
                    t_, y_ = tf[m, 0], np.log(tf[m, 1]); p, cv = np.polyfit(t_, y_, 1, cov=True); ses.append(1e6 * np.sqrt(cv[0, 0]))
            S.append(dict(night=n, dir=d, t0=w, n=len(v), mean=v.mean(), sem=v.std(ddof=1) / np.sqrt(len(v)) if len(v) > 1 else np.nan, sd=v.std(ddof=1) if len(v) > 1 else np.nan,
                          fit_se_median=np.median(ses) if ses else np.nan))
S = pd.DataFrame(S); S['sd_excess'] = np.sqrt(np.clip(S.sd**2 - S.fit_se_median**2, 0, None)); S.to_csv(f"{HERE}/settling.csv", index=False)
print(S[S.night.isin(['1127', '1217'])].round(2).to_string())
fig, ax = plt.subplots(3, 5, figsize=(19, 9.5), sharex=True)
col = {1: '#1b6ca8', -1: '#d1495b'}
for j, n in enumerate(NIGHTS):
    for d in (1, -1):
        s = S[(S.night == n) & (S['dir'] == d)]; x = s.t0 + 30
        ax[0, j].errorbar(x + (3 if d == 1 else -3), s['mean'], s['sem'], color=col[d], marker='o', ms=4, capsize=2, label=f'dir {d:+d}')
        ax[1, j].plot(x, s.sd, color=col[d], marker='o', ms=4, label=f'sd across coasts, dir {d:+d}')
        ax[1, j].plot(x, s.fit_se_median, color=col[d], ls=':', label='median fit se (expected)')
        ax[2, j].plot(x, s.sd_excess, color=col[d], marker='s', ms=4)
    ax[0, j].set_title(f"night {n}" + (" (1 Hz, all-pass fit: drag peaks)" if n == '1217' else " (0.47 Hz)")); ax[2, j].set_xlabel('time since field-off [s] (60 s window centre)')
ax[0, 0].set_ylabel('mean gamma [uHz], local 60 s fit'); ax[1, 0].set_ylabel('sd across coasts [uHz]'); ax[2, 0].set_ylabel('excess sd = sqrt(sd^2 - se^2) [uHz]')
ax[0, 0].legend(fontsize=8); ax[1, 0].legend(fontsize=7)
fig.suptitle('Settling: gamma in successive 60 s windows after field-off, mean +- sem over coasts, by night and direction'); fig.tight_layout(); fig.savefig(f"{HERE}/settling.png", dpi=110)
