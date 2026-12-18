import numpy as np, pandas as pd, os
R=os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-17')
FREE=R+'/coast_1hz/tracker/blob_live_gps1481599212.csv'
NIGHT=R+'/laser/night_gov1hz/tracker/blob_live_gps1481603720.csv'
OUT=__import__('os').path.dirname(__import__('os').path.abspath(__file__))
def load(path):
    d=pd.read_csv(path,comment='#',usecols=['frame','host_time','angle_deg','r_px','ncc'])
    return d
def unwrap_good(t,a,ncc,thr):
    """keep frames with ncc>=thr, unwrap angle (deg) -> turns. returns t, phase_turns (sign as tracked)"""
    g=(ncc>=thr)&np.isfinite(a)
    t=t[g]; ph=np.unwrap(np.deg2rad(a[g]))/(2*np.pi)
    return t,ph
def quadfit(t,ph,harm=2):
    """fit ph = c0+c1 x+c2 x^2 + harmonics of ph (angle-dependent tracker bias). returns f(centre), fdot, their errors, rms resid"""
    t0=0.5*(t[0]+t[-1]); x=t-t0
    cols=[np.ones_like(x),x,x*x]
    for h in range(1,harm+1):
        cols+= [np.sin(2*np.pi*h*ph),np.cos(2*np.pi*h*ph)]
    A=np.stack(cols,1)
    c,res,rk,sv=np.linalg.lstsq(A,ph,rcond=None)
    r=ph-A@c; s2=r.var(ddof=A.shape[1])
    cov=s2*np.linalg.inv(A.T@A)
    return t0,c[1],2*c[2],np.sqrt(cov[1,1]),2*np.sqrt(cov[2,2]),r.std()
