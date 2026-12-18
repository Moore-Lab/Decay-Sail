import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
from free2 import gamma_curve, baseline, find_features
from les1 import les
import pickle, scipy.signal as ss
# 1 control: synthetic smooth exponential coast with tracker-like sampling, angle-dependent bias and noise
rng=np.random.default_rng(1); t=np.cumsum(np.full(161000,0.02)+rng.normal(0,1e-4,161000)); g=2.3e-4; f0=0.964
ph=f0/g*(1-np.exp(-g*t)); obs=ph+0.002*np.sin(2*np.pi*ph)+0.001*np.cos(4*np.pi*ph)+rng.normal(0,1e-3,len(t))
obs=np.round(obs*36000)/36000
df=gamma_curve(t,obs,16,2); p,s,m=baseline(df); F=find_features(df,p,s,16,2)
print('CONTROL synthetic smooth coast: recovered gamma median %.4e (true 2.3e-4), scatter %.2e, features >3s found: %d, max |snr_pk| %.1f'%(df.g.median(),s,len(F),np.abs(F.snr_pk).max() if len(F) else 0))
# with an injected step loss dlnf=0.006 over 13 s at f=0.85
tc=np.interp(0.85,(f0*np.exp(-g*t))[::-1],t[::-1]); gam=g+0.006/(13*np.sqrt(2*np.pi)/2.355)*np.exp(-0.5*((t-tc)/(13/2.355))**2)
lf=np.log(f0)-np.cumsum(gam*np.gradient(t)); ph2=np.cumsum(np.exp(lf)*np.gradient(t)); obs2=ph2+rng.normal(0,1e-3,len(t))
df2=gamma_curve(t,obs2,16,2); p2,s2,m2=baseline(df2); F2=find_features(df2,p2,s2,16,2); print('CONTROL injected dlnf=0.006 at 0.850: recovered',F2[['f_c','f_pk','dlnf','snr_int']].round(5).to_dict('records'))
# 2 FULL-window gamma vs start frequency
D=pd.read_csv(OUT+'/night_per_coast_gamma.csv'); D=D[~((D.series=='c')&(D.name.isin(['O20','O17'])))]
for w in ['FULL','CLEAN-A','CLEAN-B']:
    d=D[D.window==w]; a=np.polyfit(d.f20,d.g,1,cov=True); r=np.corrcoef(d.f20,d.g)[0,1]
    print(f'{w}: per-coast gamma vs f(20 s): slope {a[0][0]*1e4:.2f} ± {np.sqrt(a[1][0,0])*1e4:.2f} e-4 /s per Hz, r={r:.2f}, n={len(d)}; f20 mean dir+ {d[d.dir>0].f20.mean():.4f} sd {d[d.dir>0].f20.std():.4f}; dir- {d[d.dir<0].f20.mean():.4f} sd {d[d.dir<0].f20.std():.4f}')
# 3 alternative estimator: quadratic phase fit over CLEAN-A span (all frames)
C=pickle.load(open(OUT+'/night_curves.pkl','rb')); 
d=D[D.window=='CLEAN-A'].set_index(['series','name'])
# use c8s to find the time span where f in range then compare gamma from mean of 16-turn local gammas (crude 2nd estimator)
alt=[]
for c in C:
    if (c['series'],c['name']) not in d.index: continue
    q=c['c16']; k=(q.f>=0.935)&(q.f<=0.965); alt.append((d.loc[(c['series'],c['name'])].g, q[k].g.iloc[::8].mean()))
alt=np.array(alt); print('CLEAN-A: ln-f regression vs mean of local 16-turn gammas: mean ratio %.4f, corr %.2f, rms diff %.2e'%(np.mean(alt[:,1]/alt[:,0]),np.corrcoef(alt.T)[0,1],np.std(alt[:,1]-alt[:,0])))
# 4 free coast: amplitude of the 33.67 / 33.81 Hz fixed lines vs time, against excess gamma (LES PIT curve, FE clock)
x=les('PIT')[0][:int(3330*1024)]; fs=1024; tt=np.arange(len(x))/fs
lc=pd.read_csv(OUT+'/les_gcurve_PIT_N16.csv'); p,s,m=baseline(lc); ex=lc.g-np.polyval(p,lc.f)
for f0l in [33.672,33.812,32.641]:
    z=(x-x.mean())*np.exp(-2j*np.pi*f0l*tt); W=8*fs; nb=len(x)//W; A=2*np.abs(z[:nb*W].reshape(nb,W).mean(1)); tb=(np.arange(nb)+.5)*8
    e=np.interp(tb,lc.t,ex,left=np.nan,right=np.nan); k=np.isfinite(e)
    hi=k&(e>5*s); lo=k&(np.abs(e)<2*s)
    print(f'line {f0l} Hz (PIT, 8 s bins, ±0.06 Hz): median amp {np.median(A[k]):.3f} cts, p5-p95 {np.percentile(A[k],5):.3f}-{np.percentile(A[k],95):.3f}; in feature bins (n={hi.sum()}) median {np.median(A[hi]):.3f}, quiet bins (n={lo.sum()}) {np.median(A[lo]):.3f}; Spearman(A, excess gamma) = {pd.Series(A[k]).corr(pd.Series(e[k]),method="spearman"):.2f}')
