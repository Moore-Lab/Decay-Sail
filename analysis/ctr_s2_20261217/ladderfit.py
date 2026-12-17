# joint fit over V_dc levels: tf(V,f) = c (V - Vr) e^{i phi} / (f0(V)^2 - f^2 - s i f f0(V)/Q),  f0(V) = f00 + b (V/1000)^2
# usage: python3 ladderfit.py ctr_excess_table.txt
import sys, re, numpy as np
from scipy.optimize import least_squares
r=[]
for l in open(sys.argv[1]):
    m=re.match(r'\s*(\d+)\s+([\d.]+)\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+(-?\d+)\s',l)
    if m: v,f,N,a,e,ph=m.groups(); r.append((float(v),float(f),float(a),float(e),float(ph)))
r=np.array(r); V,f=r[:,0],r[:,1]; tf=r[:,2]*np.exp(1j*np.radians(r[:,4])); e=np.maximum(r[:,3],1e-9)
def model(p,s,V=V,f=f):
    c,Vr,ph,f00,b,lQ=p; f0=f00+b*(V/1000)**2
    return c*(V-Vr)*np.exp(1j*ph)/(f0**2-f**2-s*1j*f*f0/np.exp(lQ))
best=None
for s in (1,-1):
    for ph0 in np.linspace(-np.pi,np.pi,8,endpoint=False):
        for Vr0 in (-2000,0,2000):
            p0=[np.abs(tf).max()*33.5**2/300/4000,Vr0,ph0,33.58,-0.003,np.log(300)]
            fit=least_squares(lambda p: np.r_[((model(p,s)-tf)/e).real,((model(p,s)-tf)/e).imag],p0,
                              bounds=([0,-1e5,-10,33,-1,np.log(5)],[np.inf,1e5,10,34.5,1,np.log(1e4)]))
            if best is None or fit.cost<best[0].cost: best=(fit,s)
fit,s=best; p=fit.x; dof=2*len(f)-6; chi2=2*fit.cost
cov=np.linalg.inv(fit.jac.T@fit.jac)*max(1,chi2/dof); er=np.sqrt(np.diag(cov))
print(f'cells {len(f)}, levels {sorted(set(V.astype(int)))}, chi2/dof {chi2:.1f}/{dof}')
print(f'V_r (zero of the force) {p[1]:.0f} ± {er[1]:.0f} counts   (~{p[1]*0.0134:.2f} ± {er[1]*0.0134:.2f} V at 0.0134 V/count, EXC calibration)')
print(f'f0 at V=0 {p[3]:.3f} ± {er[3]:.3f} Hz; shift {p[4]*1000:.1f} ± {er[4]*1000:.1f} mHz per (kcount)^2; Q {np.exp(p[5]):.0f} ± {np.exp(p[5])*er[5]:.0f}')
for v in sorted(set(V)):
    f0=p[3]+p[4]*(v/1000)**2; pk=p[0]*abs(v-p[1])*np.exp(p[5])/f0**2
    print(f'  V_dc {v:.0f}: f0 {f0:.3f} Hz, peak |tf| {pk:.4f}')
# per-level free amplitude (independent check of linearity): fit each level with shape fixed
print('per-level signed amplitude (shape fixed from joint fit):')
for v in sorted(set(V)):
    k=V==v; g=model([1,0,p[2],p[3],p[4],p[5]],s,V=np.full(k.sum(),1.0),f=f[k])*(1.0)
    g=model([1,0,p[2],p[3],p[4],p[5]],s,V=V[k],f=f[k])/V[k]
    w=1/e[k]**2; a=np.sum(w*(np.conj(g)*tf[k]).real)/np.sum(w*np.abs(g)**2); ae=1/np.sqrt(np.sum(w*np.abs(g)**2))
    print(f'  V_dc {v:.0f}: A {a:.3e} ± {ae:.1e}  (A/(V_dc) {a/v:.3e})')
