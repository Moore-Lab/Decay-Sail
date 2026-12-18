#!/usr/bin/env python3
"""Fixed-frequency readout (Mac session, 2026-11-30; per-coast CSV + jackknife added 12-01). Read-only.
usage: python3 readout_fixed_f.py RUN_DIR REPO_DIR [OUT_CSV]   (REPO_DIR has analysis/tilt_tuning_20261123/tilt_readout.py)
Per coast: turns over field_off+5 .. coast_end-2. (A) quadratic in ln f, gamma at F_E=0.485 Hz if the coast covers it.
(B) linear in ln f over the whole coast -> gamma at the coast's mean f, then moved to F_E with the night's slope
d gamma/d f (regression over all coasts). Pair dgamma = gamma(-) - gamma(+) (pair, dir from series.csv; laser state
from laser.csv coast_start rows). Laser effect on - off, error sqrt(sem_on^2+sem_off^2), pooled scatter."""
import csv, glob, os, sys
import numpy as np
run, repo = os.path.expanduser(sys.argv[1]), os.path.expanduser(sys.argv[2])
sys.path.insert(0, os.path.join(repo, 'analysis', 'tilt_tuning_20261123'))
from tilt_readout import read_window, turns, FPS
F_E = float(os.environ.get("F_E", 0.485))   # reference speed (Hz); F_E=0.95 for the 1 Hz nights
LZ = [r for r in csv.DictReader(open(os.path.join(run, 'laser.csv'))) if r['event'].startswith('coast_start')]
st = {r['event'].split()[1]: r['state'] for r in LZ}
pr = {r['event'].split()[1]: r.get('pair') for r in LZ}   # older runs (11-24/27): pair only in laser.csv
trk = sorted(glob.glob(os.path.join(run, 'tracker', 'blob_live_gps*.csv')))[-1]
C = []
for r in csv.DictReader(open(os.path.join(run, 'series.csv'))):
    if not r.get('coast_end_host'): continue
    t0 = float(r['field_off_host']) + 5; R = read_window(trk, t0, float(r['coast_end_host']) - 2)
    if len(R) < 500: continue
    k, h, a, rr, n = R.T; t = k / FPS; t = t + np.median(h - t) - t0
    tr, _ = turns(t, np.degrees(np.unwrap(np.radians(a))), int(r['dir']), n >= 0.5)
    if len(tr) < 20: continue
    T, F = tr[:, 0], tr[:, 1]
    gq = np.nan
    if F.min() < F_E < F.max():
        p = np.polyfit(T, np.log(F), 2); te = T[np.argmin(abs(F - F_E))]; gq = -1e6 * (2 * p[0] * te + p[1])
    gl = -1e6 * np.polyfit(T, np.log(F), 1)[0]
    blk = np.array_split(np.arange(len(T)), 10)   # 10-block jackknife of the linear-fit gamma
    jk = np.array([-1e6 * np.polyfit(np.delete(T, b_), np.log(np.delete(F, b_)), 1)[0] for b_ in blk])
    gjk = np.sqrt(9 / 10 * np.sum((jk - jk.mean()) ** 2))
    C.append(dict(name=r['name'], pair=int(r.get('pair') or pr[r['name']]), dir=int(r['dir']), state=st.get(r['name'], ''), gq=gq, gl=gl, jk=gjk, t_mid=(t0 + float(r['coast_end_host'])) / 2, fm=F.mean(),
                  f0=F[0], f1=F[-1]))
fm = np.array([c['fm'] for c in C]); gl = np.array([c['gl'] for c in C]); d = np.array([c['dir'] for c in C])
X = np.column_stack([d == 1, d == -1, fm]).astype(float); b = np.linalg.lstsq(X, gl, rcond=None)[0]
for c in C: c['gc'] = c['gl'] + b[2] * (F_E - c['fm'])
print(f'{len(C)} coasts; f_start {min(c["f0"] for c in C):.3f}-{max(c["f0"] for c in C):.3f}, f_end {min(c["f1"] for c in C):.3f}-{max(c["f1"] for c in C):.3f}; night slope d gamma/d f = {b[2]:+.0f} uHz/Hz')
for key, lab in (('gq', 'A quadratic at 0.485 (coasts covering it)'), ('gc', 'B linear, moved to 0.485 (all coasts)')):
    P = {}
    for c in C: P.setdefault(c['pair'], []).append(c)
    on, off = [], []
    for v in P.values():
        if len(v) != 2 or v[0]['state'] != v[1]['state']: continue
        g = {x['dir']: x[key] for x in v}
        if set(g) != {1, -1} or np.isnan(g[1]) or np.isnan(g[-1]): continue
        (on if v[0]['state'] == 'on' else off).append(g[-1] - g[1])
    on, off = np.array(on), np.array(off)
    if len(on) < 2 or len(off) < 2: print(lab, ': too few pairs'); continue
    res = np.r_[on - on.mean(), off - off.mean()]; sc = np.sqrt(np.sum(res ** 2) / (len(res) - 2))
    err = np.hypot(on.std(ddof=1) / np.sqrt(len(on)), off.std(ddof=1) / np.sqrt(len(off)))
    print(f'{lab}: pairs on/off {len(on)}/{len(off)}; dgamma off {off.mean():+.2f}, on {on.mean():+.2f}; laser effect {on.mean() - off.mean():+.2f} +- {err:.2f} uHz; scatter {sc:.2f} uHz')

if len(sys.argv) > 3:
    with open(sys.argv[3], 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(C[0])); w.writeheader(); w.writerows(C)
    print('per-coast table ->', sys.argv[3])
