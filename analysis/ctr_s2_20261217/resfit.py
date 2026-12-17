# fit driven oscillator to ctr_excess cell table: tf(f) = A e^{i phi} / (f0^2 - f^2 - i f f0/Q)
import sys, re, numpy as np
from scipy.optimize import least_squares
rows=[]
for l in open(sys.argv[1]):
    m=re.match(r'\s*(\d+)\s+([\d.]+)\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+(-?\d+)\s',l)
    if m: v,f,N,a,e,ph=m.groups(); rows.append((int(v),float(f),float(a),float(e),float(ph)))
rows=np.array(rows)
f0g=float(sys.argv[2]) if len(sys.argv)>2 else 33.56
for v in np.unique(rows[:,0]):
    r=rows[rows[:,0]==v]; f=r[:,1]; tf=r[:,2]*np.exp(1j*np.radians(r[:,4])); e=np.maximum(r[:,3],1e-9)
    sg=[1]
    def model(p): A,ph,f0,lQ=p; return A*np.exp(1j*ph)/(f0**2-f**2-sg[0]*1j*f*f0/np.exp(lQ))
    def res(p): d=(model(p)-tf)/e; return np.r_[d.real,d.imag]
    best=None
    for sgn in (1,-1):
     sg[0]=sgn
     for ph0 in np.linspace(-np.pi,np.pi,8,endpoint=False):
        for q0 in (50,200,800):
            sg[0]=sgn; A0=np.abs(tf).max()*f0g**2/q0
            s=least_squares(res,[A0,ph0,f0g,np.log(q0)],bounds=([0,-10,33.0,np.log(5)],[np.inf,10,34.5,np.log(1e4)]))
            if best is None or s.cost<best.cost: best=s; bsg=sgn
    sg[0]=bsg; p=best.x; dof=2*len(f)-4
    try:
        J=best.jac; cov=np.linalg.inv(J.T@J)*max(1,2*best.cost/max(dof,1)); er=np.sqrt(np.diag(cov))
    except Exception: er=[np.nan]*4
    pk=np.abs(model([p[0],p[1],p[2],p[3]]))
    print(f'V_dc {int(v)}: f0 {p[2]:.3f}±{er[2]:.3f} Hz  Q {np.exp(p[3]):.0f} (+/-{np.exp(p[3])*er[3]:.0f})  peak |tf| {p[0]*np.exp(p[3])/p[2]**2:.4f}  chi2/dof {2*best.cost:.1f}/{dof}')
