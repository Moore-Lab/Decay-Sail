#!/usr/bin/env python3
"""Night figure from a per-coast table (Mac session, 2026-12-02). Read-only. Same four panels as
analysis/nd2_compare_20261130/nd2_compare.py, but reads readout_fixed_f.py output (gamma 'gc' at 0.485 Hz, method B,
jackknife 'jk') instead of tilt_log.csv (11-30 tilt_log has a short-coast row shift), and temperature per coast from a
coast_temps CSV (the Dropbox TSP01B log stops 11-30 10:42).
Panels: gamma per coast; pair dgamma = g(-) - g(+) by laser state; pair residuals with rolling sd; air T per coast.
Prints the numbers used in the notes (effect, Hodges-Lehmann, scatter by half and by clock hour, r with dT).
usage: python3 night_figure.py COASTS_CSV TEMPS_CSV|- 'TITLE' OUT_PNG"""
import sys
from datetime import datetime
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

cpath, tpath, title, out = sys.argv[1:5]
C = pd.read_csv(cpath)
if tpath != '-':
    C = C.merge(pd.read_csv(tpath)[['name', 'ext_T0']], on='name', how='left')
else:
    C['ext_T0'] = np.nan
t0 = C.t_mid.min(); C['h'] = (C.t_mid - t0) / 3600
P = []
for p, g in C.groupby('pair'):
    if len(g) != 2 or set(g.dir) != {1, -1}: continue
    cp, cm = g[g.dir == 1].iloc[0], g[g.dir == -1].iloc[0]
    P.append(dict(pair=p, state=cp.state, dg=cm.gc - cp.gc, dge=np.hypot(cm.jk, cp.jk), h=min(cp.h, cm.h),
                  t=min(cp.t_mid, cm.t_mid), dT=cm.ext_T0 - cp.ext_T0))
P = pd.DataFrame(P).sort_values('h').reset_index(drop=True)
on, off = P[P.state == 'on'].dg.values, P[P.state == 'off'].dg.values
eff = on.mean() - off.mean(); err = np.hypot(on.std(ddof=1) / np.sqrt(len(on)), off.std(ddof=1) / np.sqrt(len(off)))
rng = np.random.default_rng(1)
hl = lambda a, b: float(np.median(np.subtract.outer(a, b)))
hle = np.std([hl(rng.choice(on, len(on)), rng.choice(off, len(off))) for _ in range(1000)])
P['res'] = P.dg - P.state.map({'on': on.mean(), 'off': off.mean()})
sc = np.sqrt((P.res ** 2).sum() / (len(P) - 2))
print(f'{len(C)} coasts, {len(P)} pairs ({len(on)} on / {len(off)} off), {C.h.max():.1f} h')
print(f'laser effect {eff:+.2f} +- {err:.2f} uHz; HL {hl(on, off):+.2f} +- {hle:.2f}; off {off.mean():+.2f} sd {off.std(ddof=1):.2f}; '
      f'on {on.mean():+.2f} sd {on.std(ddof=1):.2f}; scatter {sc:.2f}; median jk per coast {C.jk.median():.2f}')
half = P.h < P.h.median()
for lab, m in (('first half', half), ('second half', ~half)):
    Q = P[m]; o, f = Q[Q.state == 'on'].dg, Q[Q.state == 'off'].dg
    print(f'  {lab}: effect {o.mean() - f.mean():+.2f} +- {np.hypot(o.std(ddof=1) / np.sqrt(len(o)), f.std(ddof=1) / np.sqrt(len(f))):.2f}, '
          f'residual sd {Q.res.std(ddof=1):.2f} ({len(Q)} pairs)')
P['clock'] = [datetime.fromtimestamp(t).hour for t in P.t]
print('  residual rms by clock hour (local): ' + ', '.join(f'{h:02d}h {np.sqrt((g.res ** 2).mean()):.1f} ({len(g)})' for h, g in P.groupby('clock')))
if P.dT.notna().sum() > 5:
    ok = P.dT.notna(); print(f'  r(pair residual, T(-) - T(+)) = {np.corrcoef(P.res[ok], P.dT[ok])[0, 1]:+.2f} (n={ok.sum()})')
    ok = C.ext_T0.notna(); print(f'  air T per coast: mean {C.ext_T0[ok].mean():.2f}, p-p {np.ptp(C.ext_T0[ok]):.2f}, sd {C.ext_T0[ok].std():.2f} C')

C_ON, C_OFF, C_P, C_M = '#c0392b', '#555b66', '#1f3b73', '#2a8c9a'
fig, ax = plt.subplots(4, 1, figsize=(10, 11), sharex=True, gridspec_kw=dict(height_ratios=[1.2, 1.2, 1, 0.8]))
for _, r in C.iterrows():
    c = C_P if r.dir > 0 else C_M
    ax[0].errorbar(r.h, r.gc, r.jk, fmt='o' if r.dir > 0 else 's', color=c, mfc=c if r.state == 'on' else 'white', ms=4, lw=0.8)
ax[0].set_ylabel('γ at 0.485 Hz (µHz)')
ax[0].set_title(f'{title}.  γ per coast (filled = laser on; ● + dir, ■ − dir)', fontsize=10)
for st, c, v in (('off', C_OFF, off), ('on', C_ON, on)):
    Q = P[P.state == st]
    ax[1].errorbar(Q.h, Q.dg, Q.dge, fmt='o', color=c, ms=3.5, lw=0.8,
                   label=f'laser {st}: mean {v.mean():+.2f}, sd {v.std(ddof=1):.2f} µHz ({len(v)} pairs)')
    ax[1].axhline(v.mean(), color=c, ls='--', lw=1)
ax[1].set_ylabel('Δγ = γ(−) − γ(+) (µHz)'); ax[1].legend(fontsize=8, loc='best')
ax[1].set_title(f'laser effect (on − off) {eff:+.2f} ± {err:.2f} µHz; Hodges–Lehmann {hl(on, off):+.2f} ± {hle:.2f}', fontsize=10)
ax[2].plot(P.h, P.res, 'o', color='k', ms=3)
k = 6; rs = [P.res[i:i + k].std(ddof=1) for i in range(len(P) - k + 1)]
a2 = ax[2].twinx(); a2.plot(P.h.values[k // 2:len(P) - k + 1 + k // 2], rs, color='#d68910', lw=1.5)
a2.set_ylabel(f'rolling sd, {k} pairs (µHz)', color='#d68910', fontsize=8); a2.set_ylim(0, None)
ax[2].axhline(0, color='0.6', lw=0.8); ax[2].set_ylabel('Δγ − state mean (µHz)')
ax[2].set_title(f'pair residuals; scatter {sc:.2f} µHz', fontsize=10)
ok = C.ext_T0.notna()
ax[3].plot(C.h[ok], C.ext_T0[ok], '.', color='#7d3c98', ms=3)
ax[3].set_ylabel('air T (°C)'); ax[3].set_xlabel('hours since first coast')
if ok.any():
    ax[3].set_title(f'TSP01B ext probe, mean per coast: {C.ext_T0[ok].mean():.2f} °C, p-p {np.ptp(C.ext_T0[ok]):.2f}, sd {C.ext_T0[ok].std():.2f}', fontsize=10)
for a in ax: a.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(out, dpi=90); print('->', out)
