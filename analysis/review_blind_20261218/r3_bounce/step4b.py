import sys; sys.path.insert(0,'.')
from common import *
import h5py
from scipy.signal import butter, sosfiltfilt
from scipy.stats import spearmanr
rng=np.random.default_rng(3)
P=pd.read_csv(OUT+"/pairs_all.csv"); A=pd.read_csv(OUT+"/coast_gamma.csv").merge(pd.read_csv(OUT+"/coast_lines.csv"),on='name')
las=(P.laser=='on').values; i_on=np.where(las)[0]; i_off=np.where(~las)[0]; h=np.arange(52)<26
def demean(x): x=np.asarray(x,float).copy(); [x.__setitem__(m,x[m]-x[m].mean()) for m in (las,~las)]; return x
xf=demean(P.f_mean); y=demean(P.gamma); rf=y-xf*np.dot(xf,y)/np.dot(xf,xf)
def part(x): x=demean(x); return x-xf*np.dot(x,xf)/np.dot(xf,xf)
lines=[c+'_'+m for c in ['PIT','YAW','SUM'] for m in ['C0','SBm2','SBp2','SBm1','SBp1','CL','H2','M60']]
X=np.array([part(P[c]) for c in lines]); X=X/X.std(1,keepdims=True); st=lambda q:np.abs(X@q/len(q)/q.std())
r0=st(rf); print('partial r per line metric:'); print(pd.Series(X@rf/len(rf)/rf.std(),index=lines).round(2).to_string())
cnt=0; mx=[]
for _ in range(20000):
    q=rf.copy(); q[i_on]=rf[rng.permutation(i_on)]; q[i_off]=rf[rng.permutation(i_off)]; mx.append(st(q).max())
mx=np.array(mx); print('family-wise (24 tests) permutation: observed max |r| %.3f, null 95/99/max %.3f %.3f %.3f, p=%.5f'%(r0.max(),*np.percentile(mx,[95,99]),mx.max(),((mx>=r0.max()).sum()+1)/20001))
x=part(P.PIT_C0); r=np.corrcoef(x,rf)[0,1]
sh=[np.corrcoef(x,np.roll(rf,k))[0,1] for k in range(1,52)]; print('PIT_C0 partial r=%.3f; circular shifts: max |r| %.3f, n>=obs %d of 51'%(r,np.abs(sh).max(),np.sum(np.abs(sh)>=abs(r))))
cnt=0
for _ in range(20000):
    o=rng.permutation(13); idx=np.concatenate([np.arange(b*4,b*4+4) for b in o]); cnt+=abs(np.corrcoef(x,rf[idx])[0,1])>=abs(r)
print('block-of-4 permutation p=%.5f'%((cnt+1)/20001))
for k,m in [('h1',h),('h2',~h),('on',las),('off',~las),('order +-',(P.order=='+-').values),('order -+',(P.order=='-+').values)]:
    xm=x[m]-x[m].mean(); ym=rf[m]-rf[m].mean(); b=np.dot(xm,ym)/np.dot(xm,xm); se=np.sqrt((ym-b*xm).var(ddof=2)/np.dot(xm,xm))
    print(f'  {k:9s} n={m.sum()} r={np.corrcoef(xm,ym)[0,1]:+.2f} spearman={spearmanr(xm,ym)[0]:+.2f} slope={b:.2e}+-{se:.1e}')
b=np.dot(x,rf)/np.dot(x,x); se=np.sqrt((rf-b*x).var(ddof=4)/np.dot(x,x)); print('all: slope %.3e +- %.2e 1/s per count rms (PIT C0); sd of d(C0) %.3f counts; mean C0 %.2f'%(b,se,x.std(ddof=3),A.PIT_C0.mean()))
# jackknife influence
rj=[np.corrcoef(np.delete(x,i),np.delete(rf,i))[0,1] for i in range(52)]; print('leave-one-pair-out r range',min(rj),max(rj))
# joint with fc
Z=np.column_stack([part(P.PIT_C0),part(P.PIT_fc)]); print('corr(dC0,dfc | speed)=%.2f'%np.corrcoef(Z.T)[0,1]); bb=np.linalg.lstsq(Z,rf,rcond=None)[0]; res=rf-Z@bb
print('speed+C0+fc: resid scatter %.3e (dof 47)'%np.sqrt((res**2).sum()/47), ' fc partial r after C0: %.2f'%np.corrcoef(Z[:,1]-Z[:,0]*np.dot(Z[:,0],Z[:,1])/np.dot(Z[:,0],Z[:,0]),rf-Z[:,0]*np.dot(Z[:,0],rf)/np.dot(Z[:,0],Z[:,0]))[0,1])
# using per-turn gamma instead
y2=demean(P.gamma_rev); r2=y2-xf*np.dot(xf,y2)/np.dot(xf,xf); print('with per-turn gamma: raw r(C0)=%.2f partial r=%.2f ; r(df)=%.2f'%(np.corrcoef(demean(P.PIT_C0),y2)[0,1],np.corrcoef(x,r2)[0,1],np.corrcoef(xf,y2)[0,1]))
# within-coast time dependence of the carrier band (PIT), 33.2-34.0 Hz rms in 5 sub-windows
e=pd.read_csv(OUT+"/edges.csv"); sos=butter(4,[33.2,34.0],'bandpass',fs=1024,output='sos'); T=[]
with h5py.File(fe('LES_PIT_IN1_DQ'),'r') as f:
    for t in e.sw_off_fe:
        i0=int(round((t+10-GPS0)*1024)); xx=sosfiltfilt(sos,f['data'][i0:i0+410*1024].astype(float))[5*1024:405*1024]
        T.append(np.sqrt((xx.reshape(5,-1)**2).mean(1)))
T=np.array(T); np.save(OUT+"/c0_time.npy",T)
print('carrier band rms in 80 s sub-windows from +15 s (mean over coasts):',T.mean(0).round(2),' ratio last/first: median %.2f, 5-95%% %.2f-%.2f'%(np.median(T[:,4]/T[:,0]),*np.percentile(T[:,4]/T[:,0],[5,95])))
for j in range(5):
    A['tmp']=T[:,j]; p=A.pivot(index='pair',columns='dir',values='tmp'); xx=part((p[-1]-p[1]).values); print('  sub-window %d partial r = %+.2f'%(j,np.corrcoef(xx,rf)[0,1]))
