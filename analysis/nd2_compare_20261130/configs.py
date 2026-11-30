#!/usr/bin/env python3
"""All CW/CCW coast-pair nights 11-14 .. 11-28: configuration, spin-up times, drag, pair scatter and cycle rate.
Reads logged per-coast gamma (coasts tables, tilt_log.csv, G3 JSON) and each run's series.csv; no tracker recompute.
Writes configs.csv, spinups.csv, plots/configs.png.   python3 configs.py
Figure of merit (D): error of a laser on-off effect after 1 h of ABBA pairs = 2 s / sqrt(pairs per hour), s = pair scatter.
"""
import csv, json, os
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__)); LI = os.path.join(HERE, '..', 'laser_injection_20261116')
S = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup')
rd = lambda p: list(csv.DictReader(l for l in open(p) if not l.startswith('#')))

# tag, run dir, gamma source, config
N = [('11-14', '2026-11-14/overnight/series', 'pt', dict(tilt='X0 Y0', spin='default', coast=600, order='+-', laser='none', aim='-')),
     ('11-16 ND4', '2026-11-16/laser/night_nd4_il2', ('ct', 'coasts_table.csv'), dict(tilt='X0 Y0', spin='default', coast=600, order='+-', laser='ND4 ABBA', aim='old')),
     ('11-17 ND3', '2026-11-17/laser/nd3_night', ('ct', 'coasts_table_2026-11-17.csv'), dict(tilt='X0 Y0', spin='default', coast=600, order='+-', laser='ND3 ABBA', aim='old')),
     ('11-18 ND2', '2026-11-18/laser/nd2_run', ('ct', 'coasts_table_2026-11-18.csv'), dict(tilt='X0 Y0', spin='default', coast=600, order='+-', laser='ND2 ABBA', aim='old')),
     ('11-22', '2026-11-22/fast_5min', 'g3', dict(tilt='X0 Y0', spin='fast', coast=300, order='+-', laser='none', aim='-')),
     ('11-24 ND2', '2026-11-24/laser/nd2_fast_tuned', 'tl', dict(tilt='X+27 Y+22', spin='fast', coast=300, order='+-', laser='ND2 ABBA', aim='edge (mis-aimed)')),
     ('11-27 ND2', '2026-11-27/laser/nd2_tuned_420_reaimed', 'tl', dict(tilt='X+27 Y+22', spin='fast', coast=420, order='+-', laser='ND2 ABBA', aim='re-aimed')),
     ('11-28 ND2', '2026-11-28/laser/nd2_alt_420', 'tl', dict(tilt='X+27 Y+22', spin='fast', coast=420, order='alt', laser='ND2 ABBA', aim='re-aimed'))]


def gammas(tag, d, src):
    """-> {coast: (gamma uHz, laser state)}"""
    g = {}
    if src == 'pt':
        for r in rd(os.path.join(HERE, '..', 'overnight_20261114', 'pair_table.csv')):
            a, b = r['pair'].split('/')
            g[a] = (1e3 * float(r['gamma_plus_mHz']), 'off'); g[b] = (1e3 * float(r['gamma_minus_mHz']), 'off')
    elif src == 'g3':
        for k, v in json.load(open(os.path.join(LI, 'g3_frozen_test_fast_5min.json')))['main_fmid_0.465']['gamma_by_coast'].items():
            g[k] = (float(v), 'off')
    elif src == 'tl':
        las = {r['event'].split()[1]: r['state'] for r in rd(os.path.join(d, 'laser.csv')) if r['event'].startswith('coast_start')}
        for r in rd(os.path.join(d, 'tilt_log.csv')):
            try:
                g[r['coast']] = (float(r['gamma_uHz']), las[r['coast']])
            except (ValueError, TypeError, KeyError):
                pass
    else:
        run = os.path.basename(d)
        for r in rd(os.path.join(LI, src[1])):
            if r['run'] == run and r['gamma_mHz']:
                g[r['name']] = (1e3 * float(r['gamma_mHz']), r['laser'])
    return g


rows, sp = [], []
for tag, rel, src, cfg in N:
    d = os.path.join(S, rel); ser = rd(os.path.join(d, 'series.csv')); g = gammas(tag, d, src)
    prev = None
    for i, s in enumerate(ser):
        if not s.get('field_off_host') or not s.get('spin_start_host'):
            continue
        dr = int(s['dir']); typ = 'first' if prev is None else ('reversal' if dr != prev else 'same dir')
        prev = dr
        sp.append(dict(night=tag, coast=s['name'], dir='+' if dr > 0 else '-', type=typ,
                       laser=g.get(s['name'], (None, cfg['laser'] == 'none' and 'off' or '?'))[1],
                       spinup_s=float(s['field_off_host']) - float(s['spin_start_host'])))
    # pairs
    by = {}
    for i, s in enumerate(ser):
        if s['name'] not in g:
            continue
        p = int(s['pair']) if s.get('pair') else (int(s['name'][1:]) + 1) // 2
        by.setdefault(p, {})[int(s['dir'])] = g[s['name']]
    P = [(v[-1][0] - v[1][0], v[1][1]) for v in by.values() if 1 in v and -1 in v]
    dg = np.array([x for x, _ in P]); st = np.array([y for _, y in P])
    res = dg.copy()
    for k in set(st):
        res[st == k] -= dg[st == k].mean()
    t0 = float(ser[0]['spin_start_host']); t1 = max(float(s['coast_end_host']) for s in ser if s.get('coast_end_host'))
    n_run = sum(1 for s in ser if s.get('coast_end_host')) // 2   # pairs run (some 11-14 pairs not analysed)
    rate = n_run / ((t1 - t0) / 3600)
    sd = res.std(ddof=1); mad = 1.4826 * np.median(np.abs(res - np.median(res)))
    spn = [x for x in sp if x['night'] == tag and x['type'] != 'first']
    rows.append(dict(night=tag, **cfg, pairs=len(P), pairs_run=n_run, hours=round((t1 - t0) / 3600, 2), gamma=round(float(np.mean([v[0] for v in g.values()])), 1),
                     spinup_med_s=round(float(np.median([x['spinup_s'] for x in spn])), 1),
                     min_per_pair=round(60 / rate, 1), scatter_sd=round(sd, 2), scatter_robust=round(mad, 2),
                     fom_sd=round(2 * sd / np.sqrt(rate), 2), fom_robust=round(2 * mad / np.sqrt(rate), 2)))
    print(rows[-1])

with open(os.path.join(HERE, 'configs.csv'), 'w') as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
with open(os.path.join(HERE, 'spinups.csv'), 'w') as f:
    w = csv.DictWriter(f, sp[0].keys()); w.writeheader(); w.writerows(sp)

# spin-up breakdown
print('\nspin-up medians (s): night | all | + | - | reversal | same dir | laser on | laser off')
brk = []
for tag, *_ in N:
    X = [x for x in sp if x['night'] == tag and x['type'] != 'first']
    m = lambda f: (round(float(np.median([x['spinup_s'] for x in X if f(x)])), 1) if any(f(x) for x in X) else None)
    b = dict(night=tag, all=m(lambda x: True), plus=m(lambda x: x['dir'] == '+'), minus=m(lambda x: x['dir'] == '-'),
             reversal=m(lambda x: x['type'] == 'reversal'), same=m(lambda x: x['type'] == 'same dir'),
             on=m(lambda x: x['laser'] == 'on'), off=m(lambda x: x['laser'] == 'off'),
             mean=round(float(np.mean([x['spinup_s'] for x in X])), 1), n=len(X))
    brk.append(b); print(b)
json.dump(dict(configs=rows, spinup=brk), open(os.path.join(HERE, 'configs.json'), 'w'), indent=1)

# figure
tags = [r['night'] for r in rows]; x = np.arange(len(tags))
col = ['#7b8494' if r['tilt'] == 'X0 Y0' else '#1f3b73' for r in rows]
fig, ax = plt.subplots(2, 2, figsize=(13, 8))
panels = [('gamma', 'drag γ (µHz)', 'Drag: tilt tuning cut γ by ~40 %'),
          ('min_per_pair', 'minutes per pair', 'Cycle time per pair (spin-ups + 2 coasts)'),
          (('scatter_sd', 'scatter_robust'), 'pair scatter (µHz)', 'Pair-to-pair scatter of Δγ (bar: sd; dot: robust 1.48·MAD)'),
          (('fom_sd', 'fom_robust'), 'µHz after 1 h', 'Precision per hour: error of on−off after 1 h (D)')]
for a, (k, yl, ti) in zip(ax.flat, panels):
    if isinstance(k, tuple):
        a.bar(x, [r[k[0]] for r in rows], color=col); a.plot(x, [r[k[1]] for r in rows], 'o', color='#d68910', label='robust')
        for xi, r in zip(x, rows):
            a.text(xi, r[k[0]], f"{r[k[0]]:.1f}", ha='center', va='bottom', fontsize=8)
    else:
        a.bar(x, [r[k] for r in rows], color=col)
        for xi, r in zip(x, rows):
            a.text(xi, r[k], f"{r[k]:.0f}" if k == 'gamma' else f"{r[k]:.1f}", ha='center', va='bottom', fontsize=8)
    a.set_xticks(x); a.set_xticklabels([t.replace(' ', '\n') for t in tags], fontsize=8); a.set_ylabel(yl); a.set_title(ti, fontsize=10); a.grid(alpha=0.3, axis='y')
from matplotlib.patches import Patch
ax[0, 0].legend(handles=[Patch(color='#7b8494', label='before tilt tuning (X0 Y0)'), Patch(color='#1f3b73', label='tuned (X+27 Y+22)')], fontsize=8)
fig.suptitle('CW/CCW coast-pair nights, 14–28 Nov 2026 (11-22 on: fast spin-up recipe; 11-24: beam mis-aimed; γ at 0.435 Hz before 11-22, 0.465 Hz from 11-22)', fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'plots', 'configs.png'), dpi=100)
