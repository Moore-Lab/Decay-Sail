#!/usr/bin/env python3
"""Per coast: 33.5 Hz line (z bounce) and 12.8 Hz band power in LES/PD (FE DQ, 1024 Hz), next to the coast's gamma.
usage: bounce.py RUN_DIR READOUT_CSV OUT_CSV     (RUN_DIR has series.csv and fe/*.h5; READOUT_CSV from readout_fixed_f.py)"""
import csv, glob, os, sys
import numpy as np, h5py
from scipy.signal import welch

run, ro, out = sys.argv[1:4]
CH = ['LES_SUM', 'LES_PIT', 'LES_YAW', 'PD']
H = {}
for c in CH:
    f = glob.glob(os.path.join(run, 'fe', f'Y1_RDS-{c}_IN1_DQ_*.h5'))
    if f: H[c] = h5py.File(f[0])
g0 = {c: int(h['segments/gps_start'][0]) for c, h in H.items()}
G = {r['name']: r for r in csv.DictReader(open(ro))}
FS = 1024
rows = []
for r in csv.DictReader(open(os.path.join(run, 'series.csv'))):
    if not r.get('coast_end_host') or r['name'] not in G: continue
    a = float(r['fe_gps_field_off']) + 10; b = a + float(r['coast_end_host']) - float(r['field_off_host']) - 15
    row = dict(name=r['name'], pair=r['pair'], dir=r['dir'], state=G[r['name']]['state'], gl=G[r['name']]['gl'],
               gc=G[r['name']]['gc'], fm=G[r['name']]['fm'])
    for c, h in H.items():
        i0, i1 = int((a - g0[c]) * FS), int((b - g0[c]) * FS)
        x = h['data'][i0:i1].astype(float); x -= x.mean()
        f, p = welch(x, FS, nperseg=16 * FS)          # 1/16 Hz bins
        df = f[1] - f[0]
        ln = (f >= 33.0) & (f <= 34.2); bg = (f >= 30) & (f <= 37) & ~ln
        row[f'{c}_335'] = np.sqrt(max(0, (p[ln] - np.median(p[bg])).sum() * df))   # line amplitude (rms, counts)
        row[f'{c}_335f'] = f[ln][np.argmax(p[ln])]
        b2 = (f >= 12.0) & (f <= 13.6); bg2 = (f >= 10) & (f <= 15.5) & ~b2
        row[f'{c}_128'] = np.sqrt(max(0, (p[b2] - np.median(p[bg2])).sum() * df))
        row[f'{c}_128f'] = f[b2][np.argmax(p[b2])]
    rows.append(row)
with open(out, 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), 'coasts ->', out, '; channels', list(H))
