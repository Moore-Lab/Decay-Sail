import sys; sys.path.insert(0,'.')
from common import *
from scipy.stats import spearmanr
rng=np.random.default_rng(2)
P=pd.read_csv(OUT+"/pairs_all.csv"); A=pd.read_csv(OUT+"/coast_gamma.csv").merge(pd.read_csv(OUT+"/coast_lines.csv"),on='name')
las=(P.laser=='on').values
def demean(x): x=np.asarray(x,float).copy(); [x.__setitem__(m,x[m]-x[m].mean()) for m in (las,~las)]; return x
def eff(d):
    a,b=d[las],d[~las]; return a.mean()-b.mean(), np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)), np.sqrt(((len(a)-1)*a.var(ddof=1)+(len(b)-1)*b.var(ddof=1))/(len(d)-2))
y=demean(P.gamma); dg=P.gamma.values
print('raw: effect %.3e +- %.2e scatter %.3e'%eff(dg))
lines=[c+'_'+m for c in ['PIT','YAW','SUM'] for m in ['C0','SBm2','SBp2','SBm1','SBp1','CL','H2','M60']]
X=np.array([demean(P[c]) for c in lines]); X=X/X.std(1,keepdims=True)
r0=np.abs(X@y/len(y)/y.std()).max(); cnt=0
i_on=np.where(las)[0]; i_off=np.where(~las)[0]
for _ in range(20000):
    yp=y.copy(); yp[i_on]=y[rng.permutation(i_on)]; yp[i_off]=y[rng.permutation(i_off)]
    cnt+=np.abs(X@yp/len(y)/y.std()).max()>=r0
print('max |r| over 24 line-amplitude tests = %.3f, family-wise permutation p = %.4f'%(r0,(cnt+1)/20001))
def regress(names,label):
    Z=np.column_stack([demean(P[n]) for n in names]); b,*_=np.linalg.lstsq(Z,y,rcond=None)
    corr=dg-Z@b   # same coefficient applied to laser-demeaned regressor -> laser effect unchanged by construction
    Zr=np.column_stack([P[n].values-P[n].values.mean() for n in names]); corr2=dg-Zr@b  # regressor not laser-demeaned: effect may move
    e1=eff(corr); e2=eff(corr2); dof=len(y)-2-len(names)
    print(f"{label}: coef {b}, scatter {e1[2]*np.sqrt((len(y)-2)/dof):.3e} (dof-corrected; raw {e1[2]:.3e}), effect with regressor not laser-demeaned {e2[0]:.3e} +- {e2[1]*np.sqrt((len(y)-2)/dof):.2e}; laser on-off of regressor(s): {[round(eff(P[n].values)[0]/eff(P[n].values)[1],2) for n in names]} sigma")
    return y-Z@b
r_f=regress(['f_mean'],'speed only')
regress(['PIT_SBm2'],'SBm2 only'); regress(['PIT_C0'],'C0 only'); regress(['PIT_BB'],'PIT_BB only')
regress(['f_mean','PIT_C0'],'speed + C0'); regress(['f_mean','PIT_SBm2'],'speed + SBm2'); regress(['f_mean','PIT_BB'],'speed + BB')
print('\npartial correlations with dgamma resid after removing d f_mean (and r of metric with d f_mean):')
xf=demean(P.f_mean)
for c in ['PIT_C0','PIT_SBm2','PIT_SBp2','PIT_CL','SUM_H2','PIT_BB','YAW_BB','PIT_fc','PIT_SBm1','YAW_f60','PIT_DC','YAW_DC','SUM_DC','logPIT_C0']:
    x=demean(P[c]); rxf=np.corrcoef(x,xf)[0,1]; xr=x-xf*np.dot(x,xf)/np.dot(xf,xf); rp=np.corrcoef(xr,r_f)[0,1]
    cnt=0
    for _ in range(5000):
        q=r_f.copy(); q[i_on]=r_f[rng.permutation(i_on)]; q[i_off]=r_f[rng.permutation(i_off)]; cnt+=abs(np.corrcoef(xr,q)[0,1])>=abs(rp)
    h=np.arange(52)<26
    print(f"  {c:10s} r(x,df)={rxf:+.2f} raw r={np.corrcoef(x,y)[0,1]:+.2f} partial r={rp:+.2f} spearman={spearmanr(xr,r_f)[0]:+.2f} p={(cnt+1)/5001:.3f} h1={np.corrcoef(xr[h],r_f[h])[0,1]:+.2f} h2={np.corrcoef(xr[~h],r_f[~h])[0,1]:+.2f}")
# per-coast (unpaired)
print('\nper-coast (104) correlations with gamma: raw, and after removing a cubic trend in coast index + dir + laser means')
idx=np.arange(104); D=np.column_stack([np.ones(104),idx,idx**2,idx**3,A['dir'],(A.laser=='on')*1.])
def det(v): return v-D@np.linalg.lstsq(D,v,rcond=None)[0]
for c in ['f_mean','PIT_C0','PIT_SBm2','PIT_BB','PIT_fc','PIT_DC','SUM_DC']:
    print(f"  {c:9s} raw r={np.corrcoef(A[c],A.gamma)[0,1]:+.2f}  detrended r={np.corrcoef(det(A[c].values),det(A.gamma.values))[0,1]:+.2f}")
gd=det(A.gamma.values); fd=det(A.f_mean.values); b=np.dot(fd,gd)/np.dot(fd,fd); print('per-coast slope dgamma/df (detrended) = %.3e 1/s per Hz'%b)
print('within-coast: (gamma_h2-gamma_h1) mean %.3e ; f difference between half-window centres ~ %.4f Hz -> slope %.2e'%((A.gamma_h2-A.gamma_h1).mean(), -(A.f_start*(np.exp(-A.gamma*98.75)-np.exp(-A.gamma*296.25))).mean(), (A.gamma_h2-A.gamma_h1).mean()/-(A.f_start*(np.exp(-A.gamma*98.75)-np.exp(-A.gamma*296.25))).mean()))
print('d f_mean by order:',P.groupby('order').f_mean.agg(['mean','std']).to_string(),'\n f_mean by spinup pos:',A.groupby(['pos','dir']).f_mean.agg(['mean','std']).to_string())
P['resid_after_speed']=r_f; P.to_csv(OUT+"/pairs_all.csv",index=False)
