"""Governor push vs speed by direction (2026-12-20 spin2hz, gov140_check run a, gov140_check_b run b): df/dt from a quadratic fit of the unwrapped
angle in 4-s windows. usage: python3 accel.py, then python3 lead_fit.py. Read-only. M/D, not reviewed."""
import numpy as np, pandas as pd, io, os
D=os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-20')
def load(p):
    L=[l for l in open(p) if not l.startswith('#')]
    fr=[l for l in L if not l.startswith('M,') and not l.startswith('host_t')]
    m=[l for l in L if l.startswith('M,')]
    F=pd.read_csv(io.StringIO(''.join(fr)),header=None,names='host_t,frame,frame_t,angle,ncc,theta,omega,tframe,sent,note'.split(','),usecols=range(10),on_bad_lines='skip')
    M=pd.read_csv(io.StringIO(''.join(m)),header=None,names='M,host_t,THP,FMEAN,STATE,GAIN,NACC,AGE,V2,V4,V3'.split(','),on_bad_lines='skip')
    return F,M
def accel(p,lab,w=4.0):
    F,M=load(p); F=F[np.isfinite(F.theta)&(F.ncc>0.7)]; t=F.frame_t.values; t0=t[0]; t=t-t0; th=F.theta.values
    g=np.interp(t, M.host_t.values-t0, M.GAIN.values) if len(M) else np.ones_like(t)
    out=[]
    for s in np.arange(0,t[-1]-w,w/2):
        k=(t>=s)&(t<s+w)
        if k.sum()<20: continue
        p=np.polyfit(t[k]-t[k].mean(),th[k],2); out.append((abs(p[1])/360, np.sign(p[1])*2*p[0]/360, np.median(g[k])))
    O=np.array(out); print(f'== {lab}'); 
    for lo in np.arange(0.4,1.9,0.1):
        k=(O[:,0]>=lo)&(O[:,0]<lo+0.1)
        if k.sum(): print(f'  f {lo:.1f}-{lo+0.1:.1f}: df/dt {1e3*np.median(O[k,1]):+6.1f} mHz/s  gain {np.median(O[k,2]):.2f}  n={k.sum()}')
    return O
R={}
R['+ 2Hz']=accel(f'{D}/spin2hz/govern_1797794124.csv','spin2hz dir +1 lead .03')
R['+ 1.4']=accel(f'{D}/gov140_check/govern_1797822985.csv','gov140 O01 dir +1')
R['- 1.4 a']=accel(f'{D}/gov140_check/govern_1797823733.csv','gov140 O02 dir -1')
R['- 1.4 b']=accel(f'{D}/gov140_check/govern_1797824275.csv','gov140 O03 dir -1')
R['+ brake']=accel(f'{D}/gov140_check/govern_1797823527.csv','gov140 brake dir +1 (target .45)')
# run b (2026-12-21 08:21-08:48, --gov-lead 0.03,0.0)
R['b + 1.4']=accel(f'{D}/gov140_check_b/govern_1797859385.csv','run b O01 dir +1 lead .03')
R['b - 1.4 a']=accel(f'{D}/gov140_check_b/govern_1797860115.csv','run b O02 dir -1 lead 0.0')
R['b - 1.4 b']=accel(f'{D}/gov140_check_b/govern_1797860657.csv','run b O03 dir -1 lead 0.0')
R['b + brake']=accel(f'{D}/gov140_check_b/govern_1797859927.csv','run b brake dir +1 (target .45)')
np.savez(os.path.join(os.path.dirname(os.path.abspath(__file__)),'accel.npz'),**{k.replace(' ','_'):v for k,v in R.items()})
