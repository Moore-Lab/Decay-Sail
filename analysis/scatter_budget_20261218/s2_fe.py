"""FE-clock covariates per coast: SWSTAT field-off edge (48128 -> 44032 on V2, cross-checked V3/V4), LES PIT/YAW/SUM mean/sd over the first 10 s after
field-off and over the gamma window, LES 30-37 Hz band rms (Welch) over the window, PD mean/sd over the window. usage: s2_fe.py RUNKEY"""
import sys, h5py, numpy as np, pandas as pd
from scipy.signal import welch
from common import *
key = sys.argv[1]; r = RUNS[key]; hz1 = r['hz1']
b = pd.read_csv(f"{CACHE}/coasts_s1_{key}.csv"); s = series(r)
b = b.merge(s[['name', 'fe_gps_field_off']], on='name', how='left')
T0, T1 = (5., 2.) if hz1 else (20., 5.)
def rd(ch):
    return h5py.File(fepath(r, ch), 'r')
sw = {}
for v in ('V2', 'V3', 'V4'):
    with rd(f'OUTS_{v}_SWSTAT') as f: sw[v] = f['data'][:]; gps0 = f.attrs['gps_start']; sr = f.attrs['sample_rate']
def edges(x): return np.where((x[:-1] == 48128) & (x[1:] == 44032))[0] + 1
E2 = {v: gps0 + edges(sw[v]) / sr for v in sw}
print(key, 'edges V2/V3/V4:', [len(E2[v]) for v in E2])
e2 = E2['V2']
edge = []; edge3 = []
for _, c in b.iterrows():
    k = np.argmin(np.abs(e2 - c.fe_gps_field_off)); edge.append(e2[k] if abs(e2[k] - c.fe_gps_field_off) < 30 else np.nan)
    k3 = np.argmin(np.abs(E2['V3'] - edge[-1])) if np.isfinite(edge[-1]) else 0; edge3.append(E2['V3'][k3] - edge[-1] if np.isfinite(edge[-1]) else np.nan)
b['edge_fe'] = edge; b['edge_minus_logged'] = b.edge_fe - b.fe_gps_field_off; b['edge_v3_minus_v2'] = edge3
b['fe_minus_host'] = b.edge_fe - b.host_fieldoff
rise = gps0 + np.where((sw['V2'][:-1] == 44032) & (sw['V2'][1:] == 48128))[0] / sr + 1 / sr
def fon(e):
    p = rise[rise < e - 0.5]; return e - p[-1] if len(p) else np.nan
b['field_on_dur'] = [fon(e) if np.isfinite(e) else np.nan for e in b.edge_fe]
print(' edge-logged', b.edge_minus_logged.describe()[['count','mean','std','min','max']].round(3).to_dict(), ' V3-V2', b.edge_v3_minus_v2.abs().max())
chs = ['PIT', 'YAW', 'SUM'] if r['les'] else []
H = {c: rd(f'LES_{c}_IN1_DQ') for c in chs}; PD = rd('PD_IN1_DQ')
g0 = PD.attrs['gps_start']; fs = PD.attrs['sample_rate']
def sl(h, a, z): return h['data'][int(round((a - g0) * fs)):int(round((z - g0) * fs))].astype(np.float64)
rows = []
for _, c in b.iterrows():
    row = dict(name=c['name'])
    if not np.isfinite(c.edge_fe): rows.append(row); continue
    wa = c.edge_fe + T0; wz = c.edge_fe + (c.coast_end_host - c.host_fieldoff) - T1
    x = sl(PD, wa, wz); row.update(pd_mean=x.mean(), pd_sd=x.std())
    for ch in chs:
        e = sl(H[ch], c.edge_fe, c.edge_fe + 10); w = sl(H[ch], wa, wz)
        row.update({f'les{ch}_first10_mean': e.mean(), f'les{ch}_first10_sd': e.std(), f'les{ch}_win_mean': w.mean(), f'les{ch}_win_sd': w.std()})
        f, P = welch(w, fs=fs, nperseg=8192); m = (f >= 30) & (f <= 37)
        row[f'les{ch}_b3037_rms'] = np.sqrt(np.sum(P[m]) * (f[1] - f[0]))
    rows.append(row)
out = b.merge(pd.DataFrame(rows), on='name')
out.to_csv(f"{CACHE}/coasts_s2_{key}.csv", index=False)
print(key, 'done', out.shape)
