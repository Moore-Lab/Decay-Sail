#!/usr/bin/env python3
"""Segment readout of long coasts (Mac session, 2026-12-01). Read-only.
usage: python3 readout_segments.py RUN_DIR REPO_DIR [--drop PAIR ...]
Per coast (turns from field_off+5 to coast_end-2, as readout_fixed_f.py): linear ln f fit in each segment ->
gamma at the segment's mean f. Segments: 'first180' (0-180 s), 'first420' (0-420 s), 'full', and thirds 'T1' 'T2' 'T3'
of the coast. Each segment set is moved to 0.485 Hz with its own slope d gamma/d f (regression over all coasts and
segments of that kind with a dir offset; for the thirds one common slope from all three thirds).
Prints laser effect (on - off, pair dgamma = g(-) - g(+)), pooled pair scatter, and for the thirds the correlation across
coasts of the per-coast residual (gamma minus its type mean) between thirds: high -> offset set for the whole coast."""
import argparse, csv, glob, os, sys
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('run'); ap.add_argument('repo'); ap.add_argument('--drop', type=int, nargs='*', default=[])
a = ap.parse_args()
sys.path.insert(0, os.path.join(a.repo, 'analysis', 'tilt_tuning_20261123'))
from tilt_readout import read_window, turns, FPS
F_E = 0.485
LZ = [r for r in csv.DictReader(open(os.path.join(a.run, 'laser.csv'))) if r['event'].startswith('coast_start')]
st = {r['event'].split()[1]: r['state'] for r in LZ}; pr = {r['event'].split()[1]: r.get('pair') for r in LZ}
trk = sorted(glob.glob(os.path.join(a.run, 'tracker', 'blob_live_gps*.csv')))[-1]
SEG = ['first180', 'first420', 'full', 'T1', 'T2', 'T3']
C = []
for r in csv.DictReader(open(os.path.join(a.run, 'series.csv'))):
    if not r.get('coast_end_host'): continue
    pair = int(r.get('pair') or pr[r['name']])
    if pair in a.drop: continue
    t0 = float(r['field_off_host']) + 5; t1 = float(r['coast_end_host']) - 2; R = read_window(trk, t0, t1)
    if len(R) < 500: continue
    k, h, ang, rr, n = R.T; t = k / FPS; t = t + np.median(h - t) - t0
    tr, _ = turns(t, np.degrees(np.unwrap(np.radians(ang))), int(r['dir']), n >= 0.5)
    if len(tr) < 20: continue
    T, F = tr[:, 0], tr[:, 1]; L = t1 - t0
    lim = {'first180': (0, 180), 'first420': (0, 420), 'full': (0, L), 'T1': (0, L / 3), 'T2': (L / 3, 2 * L / 3), 'T3': (2 * L / 3, L)}
    c = dict(name=r['name'], pair=pair, dir=int(r['dir']), state=st.get(r['name'], ''))
    for s, (u0, u1) in lim.items():
        m = (T >= u0) & (T < u1)
        if m.sum() < 8 or (s == 'first420' and L < 400): c[s] = (np.nan, np.nan); continue
        c[s] = (-1e6 * np.polyfit(T[m], np.log(F[m]), 1)[0], F[m].mean())
    C.append(c)
d = np.array([c['dir'] for c in C])


def slope(keys):
    g = np.concatenate([[c[s][0] for c in C] for s in keys]); f = np.concatenate([[c[s][1] for c in C] for s in keys])
    dd = np.tile(d, len(keys)); ok = np.isfinite(g)
    X = np.column_stack([dd == 1, dd == -1, f]).astype(float)[ok]
    return np.linalg.lstsq(X, g[ok], rcond=None)[0][2]


def effect(gc):
    P = {}
    for c, g in zip(C, gc): P.setdefault(c['pair'], []).append((c, g))
    on, off = [], []
    for v in P.values():
        if len(v) != 2 or v[0][0]['state'] != v[1][0]['state']: continue
        gg = {x['dir']: g for x, g in v}
        if set(gg) != {1, -1} or not np.isfinite(gg[1]) or not np.isfinite(gg[-1]): continue
        (on if v[0][0]['state'] == 'on' else off).append(gg[-1] - gg[1])
    on, off = np.array(on), np.array(off)
    res = np.r_[on - on.mean(), off - off.mean()]; sc = np.sqrt(np.sum(res ** 2) / (len(res) - 2))
    err = np.hypot(on.std(ddof=1) / np.sqrt(len(on)), off.std(ddof=1) / np.sqrt(len(off)))
    return on.mean() - off.mean(), err, sc, len(on), len(off), off.std(ddof=1), on.std(ddof=1)


print(f'{len(C)} coasts (dropped pairs {a.drop})')
GC = {}
for keys in (['first180'], ['first420'], ['full'], ['T1', 'T2', 'T3']):
    b = slope(keys)
    for s in keys:
        GC[s] = np.array([c[s][0] + b * (F_E - c[s][1]) for c in C])
        fm = np.nanmean([c[s][1] for c in C])
        e, err, sc, non, noff, soff, son = effect(GC[s])
        print(f'{s:9s} slope {b:+5.0f} uHz/Hz, mean f {fm:.3f}: laser effect {e:+6.2f} +- {err:.2f} uHz, scatter {sc:5.2f} '
              f'(pairs on/off {non}/{noff}; sd off {soff:.2f}, on {son:.2f})')
typ = [(c['dir'], c['state']) for c in C]
res = {}
for s in ('T1', 'T2', 'T3'):
    g = GC[s].copy()
    for t_ in set(typ):
        m = np.array([x == t_ for x in typ]); g[m] -= np.nanmean(g[m])
    res[s] = g
print('per-coast residual sd (type means removed): ' + ', '.join(f'{s} {np.nanstd(res[s], ddof=4):.2f}' for s in res))
for s1, s2 in (('T1', 'T2'), ('T2', 'T3'), ('T1', 'T3')):
    ok = np.isfinite(res[s1]) & np.isfinite(res[s2])
    print(f'corr {s1}-{s2}: r = {np.corrcoef(res[s1][ok], res[s2][ok])[0, 1]:+.2f} (n={ok.sum()})')
