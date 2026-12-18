import os, sys, numpy as np, pandas as pd
R=os.path.expanduser("~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup")
OUT=os.path.dirname(os.path.abspath(__file__))
NIGHTS={
 '1127':dict(d='2026-11-27/laser/nd2_tuned_420_reaimed',trk='gps1479842442',fe='1479860359_1479910865',gps0=1479860359),
 '1128':dict(d='2026-11-28/laser/nd2_alt_420',trk='gps1479913156',fe='1479930815_1479980309',gps0=1479930815)}
def cfg(n): return NIGHTS[n]
def RD(n): return f"{R}/{NIGHTS[n]['d']}"
def fe(n,c): return f"{RD(n)}/fe/Y1_RDS-{c}_{NIGHTS[n]['fe']}.h5"
def od(n):
    p=f"{OUT}/{n}"; os.makedirs(p,exist_ok=True); return p
def series(n):
    s=pd.read_csv(RD(n)+"/series.csv"); l=pd.read_csv(RD(n)+"/laser.csv")
    # pair = latest 'set' row before each coast_start
    l=l.reset_index(drop=True); pair=[];state=[]; cur=None;cs=None
    m={}
    for _,r in l.iterrows():
        if r.event=='set': cur=int(r.pair); cs=r.state
        elif str(r.event).startswith('coast_start'): m[r.event.split()[1]]=(cur,cs)
    s['pair']=[m[x][0] for x in s.name]; s['laser']=[m[x][1] for x in s.name]
    return s
