#!/usr/bin/env python3
"""Pair scatter of coast gamma vs fit-window length, 0.47 Hz nights 12-04/05 and 12-06/07. Read-only.
usage: python3 window_scatter.py   (writes results.csv, scatter_vs_window.png next to this file)"""
import csv, os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tilt_tuning_20261123'))
from tilt_readout import read_window, turns, FPS
DB = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup')
NIGHTS = {'12-04/05': (f'{DB}/2026-12-04/laser/nd2_alt_420_L3200_cbm', 'tracker/blob_live_gps1480449967.csv'),
          '12-06/07': (f'{DB}/2026-12-06/laser/nd2_alt_420_L3200_cbm_beamoff', 'tracker/blob_live_gps1480641161.csv')}
F0 = 0.485
LS = [60, 120, 190, 250, 300]
rng = np.random.default_rng(1)


def load(d, trk):
    st = {r['event'].split()[1]: r['state'] for r in csv.DictReader(open(f'{d}/laser.csv')) if r['event'].startswith('coast_start')}
    out = []
    for r in csv.DictReader(open(f'{d}/series.csv')):
        if not r.get('coast_end_host'): continue
        t0 = float(r['field_off_host']) + 5; R = read_window(f'{d}/{trk}', t0, float(r['coast_end_host']) - 2)
        if len(R) < 500: continue
        k, h, a, rr, n = R.T; t = k / FPS; t = t + np.median(h - t) - t0
        tr, _ = turns(t, np.degrees(np.unwrap(np.radians(a))), int(r['dir']), n >= 0.5)
        out.append(dict(name=r['name'], pair=int(r['pair']), dir=int(r['dir']), state=st.get(r['name'], ''), T=tr[:, 0], F=tr[:, 1]))
    return out


def fitwin(c, L, place):
    T, F = c['T'], c['F']; Te = T.max()
    if L is None: lo, hi = -1e9, 1e9
    elif place == 'start': lo, hi = 0, L
    elif place == 'end': lo, hi = Te - L, Te + 1
    else: lo, hi = (Te - L) / 2, (Te + L) / 2
    s = (T >= lo) & (T <= hi)
    if s.sum() < 8: return np.nan, np.nan
    return -1e6 * np.polyfit(T[s], np.log(F[s]), 1)[0], F[s].mean()


def pairs(C):
    P = {}
    for c in C: P.setdefault(c['pair'], []).append(c)
    out = []
    for p, v in sorted(P.items()):
        if len(v) != 2 or v[0]['state'] != v[1]['state'] or {x['dir'] for x in v} != {1, -1}: continue
        g = {x['dir']: x['g'] for x in v}; f = np.mean([x['fm'] for x in v])
        if not all(np.isfinite(list(g.values()))): continue
        out.append((v[0]['state'], g[-1] - g[1], f))
    return out


def sd_pooled(st, dg):
    on, off = dg[st == 'on'], dg[st == 'off']
    res = np.r_[on - on.mean(), off - off.mean()]
    return np.sqrt((res ** 2).sum() / (len(res) - 2))


def stats(P):
    st = np.array([p[0] for p in P]); dg = np.array([p[1] for p in P])
    on, off = dg[st == 'on'], dg[st == 'off']
    eff = on.mean() - off.mean(); err = np.hypot(on.std(ddof=1) / len(on) ** .5, off.std(ddof=1) / len(off) ** .5)
    sd = sd_pooled(st, dg); bs = []
    for _ in range(1000):
        a = rng.choice(len(on), len(on)); b = rng.choice(len(off), len(off))
        bs.append(np.sqrt((((on[a] - on[a].mean()) ** 2).sum() + ((off[b] - off[b].mean()) ** 2).sum()) / (len(on) + len(off) - 2)))
    return dict(n=len(dg), n_on=len(on), n_off=len(off), sd=sd, sd_err=np.std(bs), eff=eff, eff_err=err)


rows = []
for night, (d, trk) in NIGHTS.items():
    C = load(d, trk); print(night, len(C), 'coasts', flush=True)
    configs = [('full', None, 'full')] + [(f'{L}', L, pl) for L in LS for pl in ('start', 'middle', 'end')]
    for lab, L, pl in configs:
        for c in C: c['g'], c['fm'] = fitwin(c, L, pl)
        ok = [c for c in C if np.isfinite(c['g'])]
        g = np.array([c['g'] for c in ok]); fm = np.array([c['fm'] for c in ok]); dd = np.array([c['dir'] for c in ok])
        sl = np.linalg.lstsq(np.column_stack([dd == 1, dd == -1, fm]).astype(float), g, rcond=None)[0][2]
        raw = stats(pairs(ok))
        for c in ok: c['g0'] = c['g']; c['g'] = c['g0'] + sl * (F0 - c['fm'])
        B = stats(pairs(ok))
        for c in ok: c['g'] = c['g0']
        fmean = np.mean(fm)
        rows.append(dict(night=night, L=lab if L is None else L, placement=pl, f_mean=fmean, slope=sl, n_pairs=B['n'], n_on=B['n_on'], n_off=B['n_off'],
                         sd_raw=raw['sd'], sd_raw_err=raw['sd_err'], eff_raw=raw['eff'], eff_raw_err=raw['eff_err'],
                         sd_B=B['sd'], sd_B_err=B['sd_err'], eff_B=B['eff'], eff_B_err=B['eff_err'], sd_B_torque=B['sd'] * fmean, sd_raw_torque=raw['sd'] * fmean))
        print(night, lab, pl, f"n={B['n']} f={fmean:.3f} sdraw={raw['sd']:.1f} sdB={B['sd']:.1f}+-{B['sd_err']:.1f} effB={B['eff']:.1f}+-{B['eff_err']:.1f}", flush=True)
with open(f'{HERE}/results.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)

fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
mk = {'start': 'o', 'middle': 's', 'end': '^'}
for k, (night, col) in enumerate((('12-04/05', 'C0'), ('12-06/07', 'C3'))):
    for j, (key, ek, yl) in enumerate((('sd_B', 'sd_B_err', 'pair scatter, method B (µHz)'), ('sd_B_torque', None, 'pair scatter × f_mean (10⁻⁶ Hz/s)'))):
        for pl in mk:
            R = [r for r in rows if r['night'] == night and r['placement'] == pl]
            y = [r[key] for r in R]; e = [r[ek] for r in R] if ek else None
            ax[j].errorbar(np.array([r['L'] for r in R], float) * (1 + 0.02 * (k - .5) + 0.01 * (list(mk).index(pl) - 1)), y, e, fmt=mk[pl], color=col, mfc=col if pl == 'start' else 'none', ms=6, capsize=2, label=f'{night} {pl}')
        F = [r for r in rows if r['night'] == night and r['placement'] == 'full'][0]
        ax[j].axhline(F[key], color=col, ls=':', lw=1)
for j in range(2): ax[j].set_xscale('log'); ax[j].set_yscale('log'); ax[j].set_xlabel('fit window L (s); dotted = full coast'); ax[j].axvline(190, color='0.8', lw=1)
ax[0].set_ylabel('pair scatter, method B (µHz)'); ax[1].set_ylabel('pair scatter × f_mean (10⁻⁶ Hz/s)'); ax[0].legend(fontsize=7)
fig.tight_layout(); fig.savefig(f'{HERE}/scatter_vs_window.png', dpi=130)
