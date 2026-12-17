import sys, re, numpy as np
from scipy.optimize import least_squares
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
def load(fn):
    r=[]
    for l in open(fn):
        m=re.match(r'\s*(\d+)\s+([\d.]+)\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+(-?\d+)\s',l)
        if m: v,f,N,a,e,ph=m.groups(); r.append((int(v),float(f),float(a),float(e),float(ph)))
    return np.array(r)
def fit(f,tf,e):
    best=None
    for sg in (1,-1):
        for ph0 in np.linspace(-np.pi,np.pi,8,endpoint=False):
            for q0 in (50,200,800):
                mod=lambda p,ff=f,s=sg: p[0]*np.exp(1j*p[1])/(p[2]**2-ff**2-s*1j*ff*p[2]/np.exp(p[3]))
                res=lambda p: np.r_[((mod(p)-tf)/e).real,((mod(p)-tf)/e).imag]
                s=least_squares(res,[np.abs(tf).max()*33.5**2/q0,ph0,33.55,np.log(q0)],bounds=([0,-10,33,np.log(5)],[np.inf,10,34.5,np.log(1e4)]))
                if best is None or s.cost<best[0].cost: best=(s,sg)
    s,sg=best; p=s.x
    return lambda ff: p[0]*np.exp(1j*p[1])/(p[2]**2-ff**2-sg*1j*ff*p[2]/np.exp(p[3])), p
fig,ax=plt.subplots(2,2,figsize=(12,7),sharex=True)
for j,ch in enumerate(['PIT','YAW']):
    r=load(f's2_LES_{ch}_IN1_DQ.txt')
    for v,c in ((1200,'C0'),(4000,'C3')):
        k=r[:,0]==v; f=r[k,1]; tf=r[k,2]*np.exp(1j*np.radians(r[k,4])); e=r[k,3]
        m,p=fit(f,tf,e); ff=np.linspace(33.35,33.85,400); ref=np.angle(m(np.array([33.3])))[0]
        ax[0,j].errorbar(f,np.abs(tf)*1e3,e*1e3,fmt='o',color=c,label=f'V_dc {v}')
        ax[0,j].plot(ff,np.abs(m(ff))*1e3,color=c,lw=1,label=f'fit f0 {p[2]:.3f} Hz, Q {np.exp(p[3]):.0f}')
        ax[1,j].errorbar(f,np.degrees(np.unwrap(np.angle(tf))),np.degrees(e/np.abs(tf)),fmt='o',color=c)
        ax[1,j].plot(ff,np.degrees(np.unwrap(np.angle(m(ff)))),color=c,lw=1)
    ax[0,j].set_title(f'S2 12-17, LES_{ch}: driven response to V1 (amp 800)'); ax[0,j].set_ylabel('|tf| x1e-3 (LES counts per V1 count)'); ax[0,j].legend(fontsize=8)
    ax[1,j].set_ylabel('phase (deg, offset set by dt)'); ax[1,j].set_xlabel('drive frequency (Hz)')
fig.tight_layout(); fig.savefig('s2_resonance_20261217.png',dpi=110)
