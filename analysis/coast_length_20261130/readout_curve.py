#!/usr/bin/env python3
"""Per-coast gamma at a fixed frequency using a night-wide gamma(f) curve (Mac session, 2026-12-01). Read-only.
For long coasts the speed falls a lot (900 s: 0.50 -> 0.39 Hz), so a straight line in ln f (readout_fixed_f.py method B)
is biased and noisy. Here: gamma in WIN-s windows of every coast (linear ln f fit per window), then one least-squares fit
over the night:  gamma_w = a_coast(seg) + b (f_w - F_E) + c (f_w - F_E)^2,  shared b, c; a = gamma at F_E for that coast
(or coast segment). Segments: whole coast up to --tmax s; with --thirds the coast is split in three equal parts, each
with its own a (b, c still shared). Laser effect from pair dgamma = a(-) - a(+), error from the pair spread.
Per-coast within error: sd of that coast's window residuals / sqrt(n windows) (D; windows assumed independent).
usage: python3 readout_curve.py RUN_DIR REPO_DIR [--tmax S] [--thirds] [--drop PAIR ...] [--win 60] [--out CSV]"""
import argparse, csv, glob, os, sys
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('run'); ap.add_argument('repo')
ap.add_argument('--tmax', type=float, default=1e9); ap.add_argument('--thirds', action='store_true')
ap.add_argument('--drop', type=int, nargs='*', default=[]); ap.add_argument('--win', type=float, default=60); ap.add_argument('--out')
a = ap.parse_args()
sys.path.insert(0, os.path.join(a.repo, 'analysis', 'tilt_tuning_20261123'))
from tilt_readout import read_window, turns, FPS
F_E = 0.485
LZ = [r for r in csv.DictReader(open(os.path.join(a.run, 'laser.csv'))) if r['event'].startswith('coast_start')]
st = {r['event'].split()[1]: r['state'] for r in LZ}; pr = {r['event'].split()[1]: r.get('pair') for r in LZ}
trk = sorted(glob.glob(os.path.join(a.run, 'tracker', 'blob_live_gps*.csv')))[-1]
C, W = [], []   # coasts; windows (seg index, f, gamma)
for r in csv.DictReader(open(os.path.join(a.run, 'series.csv'))):
    if not r.get('coast_end_host'): continue
    pair = int(r.get('pair') or pr[r['name']])
    if pair in a.drop: continue
    t0 = float(r['field_off_host']) + 5; t1 = min(float(r['coast_end_host']) - 2, t0 + a.tmax); R = read_window(trk, t0, t1)
    if len(R) < 500: continue
    k, h, ang, rr, n = R.T; t = k / FPS; t = t + np.median(h - t) - t0
    tr, _ = turns(t, np.degrees(np.unwrap(np.radians(ang))), int(r['dir']), n >= 0.5)
    if len(tr) < 20: continue
    T, F = tr[:, 0], tr[:, 1]; L = t1 - t0; nseg = 3 if a.thirds else 1
    for s in range(nseg):
        C.append(dict(name=r['name'], pair=pair, dir=int(r['dir']), state=st.get(r['name'], ''), seg=s, t_mid=t0 + L * (s + 0.5) / nseg))
        u0, u1 = L * s / nseg, L * (s + 1) / nseg
        for j in range(int((u1 - u0) // a.win)):
            m = (T >= u0 + j * a.win) & (T < u0 + (j + 1) * a.win)
            if m.sum() < 8: continue
            W.append((len(C) - 1, F[m].mean(), -1e6 * np.polyfit(T[m], np.log(F[m]), 1)[0]))
W = np.array(W); ci = W[:, 0].astype(int); x = W[:, 1] - F_E; g = W[:, 2]
X = np.zeros((len(W), len(C) + 2)); X[np.arange(len(W)), ci] = 1; X[:, -2] = x; X[:, -1] = x ** 2
beta = np.linalg.lstsq(X, g, rcond=None)[0]; res = g - X @ beta
for i, c in enumerate(C):
    rr = res[ci == i]; c['g'] = beta[i]; c['err'] = rr.std(ddof=1) / np.sqrt(len(rr)) if len(rr) > 2 else np.nan; c['nwin'] = len(rr)
print(f'{len({c["name"] for c in C})} coasts, {len(W)} windows of {a.win:.0f} s; tmax {a.tmax:g}; curve b {beta[-2]:+.0f} uHz/Hz, '
      f'c {beta[-1]:+.0f} uHz/Hz^2; window residual sd {res.std():.2f} uHz; median per-coast within error {np.nanmedian([c["err"] for c in C]):.2f}')
for s in range(3 if a.thirds else 1):
    P = {}
    for c in C:
        if c['seg'] == s: P.setdefault(c['pair'], []).append(c)
    on, off = [], []
    for v in P.values():
        if len(v) != 2 or v[0]['state'] != v[1]['state']: continue
        gg = {x_['dir']: x_['g'] for x_ in v}
        if set(gg) != {1, -1}: continue
        (on if v[0]['state'] == 'on' else off).append(gg[-1] - gg[1])
    on, off = np.array(on), np.array(off)
    rs = np.r_[on - on.mean(), off - off.mean()]; sc = np.sqrt(np.sum(rs ** 2) / (len(rs) - 2))
    err = np.hypot(on.std(ddof=1) / np.sqrt(len(on)), off.std(ddof=1) / np.sqrt(len(off)))
    print(f'{"third " + str(s + 1) if a.thirds else "coast"}: laser effect {on.mean() - off.mean():+.2f} +- {err:.2f} uHz, scatter {sc:.2f} '
          f'(pairs on/off {len(on)}/{len(off)}; sd off {off.std(ddof=1):.2f}, on {on.std(ddof=1):.2f})')
if a.thirds:
    typ = {(c['dir'], c['state']) for c in C}; R3 = {}
    for s in range(3):
        cs = [c for c in C if c['seg'] == s]; v = np.array([c['g'] for c in cs])
        for t_ in typ:
            m = np.array([(c['dir'], c['state']) == t_ for c in cs]); v[m] -= v[m].mean()
        R3[s] = dict(zip([c['name'] for c in cs], v))
    names = sorted(set(R3[0]) & set(R3[1]) & set(R3[2]))
    for s1, s2 in ((0, 1), (1, 2), (0, 2)):
        print(f'corr third {s1 + 1} vs {s2 + 1} of per-coast residual: r = {np.corrcoef([R3[s1][n_] for n_ in names], [R3[s2][n_] for n_ in names])[0, 1]:+.2f} (n={len(names)})')
    print('per-coast residual sd by third: ' + ', '.join(f'{np.std(list(R3[s].values()), ddof=4):.2f}' for s in range(3)))
if a.out:
    with open(a.out, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(C[0])); w.writeheader(); w.writerows(C)
    print('->', a.out)
