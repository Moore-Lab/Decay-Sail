#!/usr/bin/env python3
"""ND2 nights compared (2026-11-30, for the PI meeting). Reads logged per-coast gamma only (no tracker recompute):
11-18 from analysis/laser_injection_20261116/coasts_table_2026-11-18.csv (gamma at 0.435 Hz, formal error);
11-24/27/28 from each run's tilt_log.csv (gamma at 0.465 Hz, jackknife error). Pair and direction from series.csv
(`pair`, `dir` columns when present; 11-18/24/27 ran fixed order + -). Laser state from laser.csv.
Temperature: TSP01B ext_T0_C. Outputs: plots/*.png (gitignored), summary.json.  python3 nd2_compare.py
"""
import csv, json, os
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup')
LI = os.path.join(HERE, '..', 'laser_injection_20261116')
NIGHTS = [('11-18', '2026-11-18/laser/nd2_run', 'old tilt, 600 s, +- order', 0.435, 7.44),
          ('11-24', '2026-11-24/laser/nd2_fast_tuned', 'tuned, 300 s, +- order, beam mis-aimed', 0.465, 1.77),
          ('11-27', '2026-11-27/laser/nd2_tuned_420_reaimed', 'tuned, 420 s, +- order, re-aimed', 0.465, 4.92),
          ('11-28', '2026-11-28/laser/nd2_alt_420', 'tuned, 420 s, alt order, re-aimed', 0.465, 6.63)]
OUT = os.path.join(HERE, 'plots'); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1)


def rd(p):
    return list(csv.DictReader(l for l in open(p) if not l.startswith('#')))


T = np.array([[float(r['unix']), float(r['ext_T0_C'])] for r in rd(os.path.join(S, '2026-11-17/env/tsp01b_host1794956558.csv'))])


def tmean(t0, t1):
    w = (T[:, 0] >= t0) & (T[:, 0] <= t1)
    return float(T[w, 1].mean()) if w.any() else np.nan


def load(tag, rel):
    d = os.path.join(S, rel)
    ser = {r['name']: r for r in rd(os.path.join(d, 'series.csv'))}
    las = {}
    for r in rd(os.path.join(d, 'laser.csv')):
        if r['event'].startswith('coast_start'):
            las[r['event'].split()[1]] = r['state']
    co = []
    if tag == '11-18':
        for r in rd(os.path.join(LI, 'coasts_table_2026-11-18.csv')):
            co.append((r['name'], int(r['dir']), 1e3 * float(r['gamma_mHz']), 1e3 * float(r['gamma_err_mHz'])))
    else:
        for r in rd(os.path.join(d, 'tilt_log.csv')):
            try:
                g, ge = float(r['gamma_uHz']), float(r['gamma_jk_uHz'])
            except (TypeError, ValueError):
                g = ge = np.nan
            co.append((r['coast'], int(r['dir']), g, ge))
    rows = []
    for name, dr, g, ge in co:
        s = ser[name]; k = int(name[1:])
        pair = int(s['pair']) if s.get('pair') else (k + 1) // 2
        t0, t1 = float(s['field_off_host']), float(s['coast_end_host'])
        state = las.get(name)
        if state is None:   # 11-18 laser.csv: per-pair 'set' events
            state = None
        rows.append(dict(name=name, dir=int(s['dir']), g=g, ge=ge, pair=pair, t0=t0, t1=t1, laser=state, T=tmean(t0, t1)))
    if tag == '11-18':
        lp = {}
        for r in rd(os.path.join(d, 'laser.csv')):
            if r['event'] == 'set':
                lp[int(r['pair'])] = r['state']
        for r in rows:
            r['laser'] = lp[r['pair']]
    return rows


def pairs_of(rows):
    by = {}
    for r in rows:
        by.setdefault(r['pair'], []).append(r)
    P = []
    for p, cs in sorted(by.items()):
        if len(cs) != 2:
            continue
        cp = [c for c in cs if c['dir'] > 0][0]; cm = [c for c in cs if c['dir'] < 0][0]
        if np.isnan(cp['g']) or np.isnan(cm['g']):
            continue
        P.append(dict(pair=p, laser=cp['laser'], dg=cm['g'] - cp['g'], dge=np.hypot(cm['ge'], cp['ge']),
                      gm=(cm['g'] + cp['g']) / 2, t=min(cp['t0'], cm['t0']), dT=cm['T'] - cp['T'], T=(cm['T'] + cp['T']) / 2,
                      first='+' if cp['t0'] < cm['t0'] else '-'))
    return P


def hl(a, b):
    return float(np.median(np.subtract.outer(a, b)))


summ = {}; allP = {}
for tag, rel, desc, fmid, logged in NIGHTS:
    rows = load(tag, rel); P = pairs_of(rows); allP[tag] = (rows, P)
    on = np.array([p['dg'] for p in P if p['laser'] == 'on']); off = np.array([p['dg'] for p in P if p['laser'] == 'off'])
    eff = on.mean() - off.mean(); err = np.hypot(on.std(ddof=1) / np.sqrt(len(on)), off.std(ddof=1) / np.sqrt(len(off)))
    bs = [hl(rng.choice(on, len(on)), rng.choice(off, len(off))) for _ in range(1000)]
    res = np.array([p['dg'] - (on.mean() if p['laser'] == 'on' else off.mean()) for p in P])
    t0 = min(r['t0'] for r in rows); t1 = max(r['t1'] for r in rows)
    Tw = T[(T[:, 0] >= t0) & (T[:, 0] <= t1), 1]
    dTs = np.array([p['dT'] for p in P]); r_dT = float(np.corrcoef(res, dTs)[0, 1])
    summ[tag] = dict(desc=desc, f_mid=fmid, n_pairs=len(P), n_on=len(on), n_off=len(off), effect=eff, err=err, logged=logged,
                     hl=hl(on, off), hl_err=float(np.std(bs)), off_mean=off.mean(), off_sd=off.std(ddof=1), on_mean=on.mean(),
                     on_sd=on.std(ddof=1), scatter=float(res.std(ddof=1)), gamma_mean=float(np.nanmean([r['g'] for r in rows])),
                     hours=(t1 - t0) / 3600, start=t0, T_mean=float(Tw.mean()), T_pp=float(np.ptp(Tw)), T_sd=float(Tw.std()),
                     r_res_dT=r_dT, prec_sqrt_h=err * np.sqrt((t1 - t0) / 3600))
    print(f"{tag}: {len(P)} pairs ({len(on)} on/{len(off)} off) effect {eff:+.2f} +- {err:.2f} (logged {logged:+.2f}); HL {summ[tag]['hl']:+.2f} +- {summ[tag]['hl_err']:.2f}; scatter {res.std(ddof=1):.2f}; T {Tw.mean():.2f} pp {np.ptp(Tw):.2f}")

C_ON, C_OFF, C_P, C_M = '#c0392b', '#555b66', '#1f3b73', '#2a8c9a'
for tag, rel, desc, fmid, logged in NIGHTS:
    rows, P = allP[tag]; s = summ[tag]; t0 = s['start']
    fig, ax = plt.subplots(4, 1, figsize=(10, 11), sharex=True, gridspec_kw=dict(height_ratios=[1.2, 1.2, 1, 0.8]))
    for r in rows:
        if np.isnan(r['g']):
            continue
        h = (r['t0'] - t0) / 3600; on = r['laser'] == 'on'; c = C_P if r['dir'] > 0 else C_M
        ax[0].errorbar(h, r['g'], r['ge'], fmt='o' if r['dir'] > 0 else 's', color=c, mfc=c if on else 'white', ms=5, lw=0.8)
    ax[0].set_ylabel(f'γ at {fmid} Hz (µHz)')
    ax[0].set_title(f'2026-{tag}  ND2: {desc}.  γ per coast (filled = laser on; ● + dir, ■ − dir)', fontsize=10)
    for st, c in (('off', C_OFF), ('on', C_ON)):
        Q = [p for p in P if p['laser'] == st]
        ax[1].errorbar([(p['t'] - t0) / 3600 for p in Q], [p['dg'] for p in Q], [p['dge'] for p in Q], fmt='o', color=c, ms=4, lw=0.8,
                       label=f"laser {st}: mean {s[st + '_mean']:+.2f}, sd {s[st + '_sd']:.2f} µHz ({len(Q)} pairs)")
        ax[1].axhline(s[st + '_mean'], color=c, ls='--', lw=1)
    ax[1].set_ylabel('Δγ = γ(−) − γ(+) (µHz)'); ax[1].legend(fontsize=8, loc='best')
    ax[1].set_title(f"laser effect (on − off) {s['effect']:+.2f} ± {s['err']:.2f} µHz; Hodges–Lehmann {s['hl']:+.2f} ± {s['hl_err']:.2f}", fontsize=10)
    hh = np.array([(p['t'] - t0) / 3600 for p in P]); res = np.array([p['dg'] - s[p['laser'] + '_mean'] for p in P])
    ax[2].plot(hh, res, 'o', color='k', ms=3.5)
    k = 6
    if len(res) >= k:
        rs = [res[i:i + k].std(ddof=1) for i in range(len(res) - k + 1)]
        ax2 = ax[2].twinx(); ax2.plot(hh[k // 2:len(res) - k + 1 + k // 2], rs, color='#d68910', lw=1.5)
        ax2.set_ylabel(f'rolling sd, {k} pairs (µHz)', color='#d68910', fontsize=8); ax2.set_ylim(0, None)
    ax[2].axhline(0, color='0.6', lw=0.8); ax[2].set_ylabel('Δγ − state mean (µHz)')
    ax[2].set_title(f"pair residuals; scatter {s['scatter']:.2f} µHz", fontsize=10)
    w = (T[:, 0] >= t0 - 600) & (T[:, 0] <= t0 + s['hours'] * 3600 + 600)
    ax[3].plot((T[w, 0] - t0) / 3600, T[w, 1], color='#7d3c98', lw=0.8)
    ax[3].set_ylabel('air T (°C)'); ax[3].set_xlabel('hours since run start')
    ax[3].set_title(f"TSP01B ext probe: mean {s['T_mean']:.2f} °C, p-p {s['T_pp']:.2f}, sd {s['T_sd']:.2f}", fontsize=10)
    for a in ax:
        a.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, f'night_{tag}.png'), dpi=90); plt.close(fig)

# cross-night
fig, ax = plt.subplots(1, 3, figsize=(14, 4.2))
tags = [n[0] for n in NIGHTS]; x = np.arange(len(tags))
ax[0].errorbar(x - 0.1, [summ[t]['effect'] for t in tags], [summ[t]['err'] for t in tags], fmt='o', color='k', label='mean (all pairs)')
ax[0].errorbar(x + 0.1, [summ[t]['hl'] for t in tags], [summ[t]['hl_err'] for t in tags], fmt='s', color='#d68910', label='Hodges–Lehmann')
ax[0].axhspan(4.8, 5.8, color='g', alpha=0.15, label='expected +5.3 ± 0.5 (D, ND1 scaled)')
ax[0].set_xticks(x); ax[0].set_xticklabels(tags); ax[0].set_ylabel('laser effect on Δγ (µHz)'); ax[0].legend(fontsize=8); ax[0].set_title('laser effect per night')
ax[1].bar(x - 0.2, [summ[t]['scatter'] for t in tags], 0.4, color='#555b66', label='pair scatter (µHz)')
ax[1].bar(x + 0.2, [summ[t]['prec_sqrt_h'] for t in tags], 0.4, color='#2a8c9a', label='error × √hours')
ax[1].set_xticks(x); ax[1].set_xticklabels(tags); ax[1].legend(fontsize=8); ax[1].set_title('scatter and precision')
cols = ['#888', '#d68910', '#2a8c9a', '#c0392b']
for t, c in zip(tags, cols):
    rows, P = allP[t]; s = summ[t]
    ax[2].plot([p['dT'] for p in P], [p['dg'] - s[p['laser'] + '_mean'] for p in P], 'o', ms=3.5, color=c, label=f"{t}: r {s['r_res_dT']:+.2f}")
ax[2].set_xlabel('T(− coast) − T(+ coast) per pair (°C)'); ax[2].set_ylabel('pair residual (µHz)'); ax[2].legend(fontsize=8)
ax[2].set_title('residual vs temperature difference within pair')
for a in ax:
    a.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'cross_night.png'), dpi=90); plt.close(fig)
json.dump(summ, open(os.path.join(HERE, 'summary.json'), 'w'), indent=1, default=float)
