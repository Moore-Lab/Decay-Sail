#!/usr/bin/env python3
"""pin_fit.py STEP_DIR TRACKER_CSV [coasts...]: fit r = r0 + A1 cos(theta-phi) (+2nd harmonic) over each coast window; print A1, phi, implied centre."""
import sys, csv, re, numpy as np
step, C = sys.argv[1], sys.argv[2]; coasts = sys.argv[3:] or ['O01', 'O02']
m = re.search(r'centre=\(([\d.]+),([\d.]+)\)', open(C).readline()); cx, cy = float(m.group(1)), float(m.group(2))
wins = {r['name']: (float(r['field_off_host']), float(r['coast_end_host'])) for r in csv.DictReader(open(f'{step}/series.csv'))}
t=[];a=[];r=[];n=[]
for l in open(C):
    if not l[0].isdigit(): continue
    p = l.split(','); t.append(float(p[1])); a.append(float(p[2])); r.append(float(p[3])); n.append(float(p[4]))
t=np.array(t);a=np.array(a);r=np.array(r);n=np.array(n)
for c in coasts:
    t0,t1 = wins[c]; w=(t>=t0)&(t<=t1); k=w&(n>0.5); th=np.deg2rad(a[k]); rr=r[k]
    low=(n[w]<0.8).mean()*100; nm=np.median(n[w])
    X=np.column_stack([np.ones_like(th),np.cos(th),np.sin(th),np.cos(2*th),np.sin(2*th)]); q,*_=np.linalg.lstsq(X,rr,rcond=None)
    A1=np.hypot(q[1],q[2]); ph=np.degrees(np.arctan2(q[2],q[1])); A2=np.hypot(q[3],q[4])
    print(f'pin_fit {c}: pin ({cx:.2f},{cy:.2f})  r0 {q[0]:.2f}  A1 {A1:.2f} px  phi {ph:+.1f} deg  (dx,dy) ({q[1]:+.2f},{q[2]:+.2f})  implied centre ({cx+q[1]:.2f},{cy+q[2]:.2f})  A2 {A2:.2f}  n {k.sum()}  ncc<0.8: {low:.2f} % of {w.sum()} frames  ncc_med {nm:.3f}')
