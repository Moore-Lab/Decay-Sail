import sys; sys.path.insert(0,'.')
from common import *
from scipy.optimize import least_squares
d=np.load(OUT+"/tracker.npz"); T=d['t']; A=d['a']; N=d['ncc']; RAW=d['raw']
s=series(); rows=[]
T0,T1=20.,5.
def phasefit(t,th):
    w0=(th[200]-th[0])/(t[200]-t[0]); 
    def res(p): return p[0]+p[1]/p[2]*(1-np.exp(-p[2]*t))-th
    r=least_squares(res,[th[0],w0,2e-3],x_scale=[1,abs(w0),1e-3])
    return r.x, np.std(r.fun)
def revfit(t,th,sgn):
    u=sgn*(th-th[0]); k=np.arange(1,int(u[-1]//360)+1)*360.
    tc=np.interp(k,u,t); tm=0.5*(tc[1:]+tc[:-1]); f=1/np.diff(tc)
    p=np.polyfit(tm,np.log(f),1); p2=np.polyfit(tm-tm.mean(),np.log(f),2)
    return -p[0], np.exp(np.polyval(p,0)), np.std(np.log(f)-np.polyval(p,tm)), p2[0], len(f)
for _,c in s.iterrows():
    i0,i1=np.searchsorted(T,[c.field_off_host+T0,c.coast_end_host-T1])
    t=T[i0:i1]-c.field_off_host; a=A[i0:i1]; n=N[i0:i1]
    th=np.rad2deg(np.unwrap(np.deg2rad(a)))
    ok=n>=0.7; 
    x,rs=phasefit(t[ok]-T0,th[ok]); sgn=np.sign(x[1])
    g_rev,f0rev,rsd,curv,nrev=revfit(t,th,sgn)
    h=len(t)//2
    xa,_=phasefit(t[:h]-T0,th[:h]); xb,_=phasefit(t[h:]-t[h],th[h:])
    fm=abs(th[-1]-th[0])/360/(t[-1]-t[0])
    rows.append(dict(name=c['name'],pair=c.pair,pos=c.pos,dir=c.dir,laser=c.laser,order=c.order,n=len(t),nbad=int((~ok).sum()),fracblank=1-RAW[i0:i1].mean(),
      maxgap=np.diff(t).max(),sgn=sgn,f_start=abs(x[1])/360,f_mean=fm,f_end=abs(x[1])/360*np.exp(-x[2]*(t[-1]-T0)),gamma=x[2],phase_rms_deg=rs,
      gamma_rev=g_rev,lnf_rms=rsd,lnf_curv=curv,nrev=nrev,gamma_h1=xa[2],gamma_h2=xb[2]))
r=pd.DataFrame(rows); r.to_csv(OUT+"/coast_gamma.csv",index=False)
pd.set_option('display.width',250)
print(r.describe().T.to_string())
print('sign agree with dir:',(r.sgn==r['dir']).mean(),(r.sgn==-r['dir']).mean())
print('gamma vs gamma_rev: corr',np.corrcoef(r.gamma,r.gamma_rev)[0,1],'std diff',(r.gamma-r.gamma_rev).std(),'mean diff',(r.gamma-r.gamma_rev).mean())
def pairs(col):
    p=r.pivot(index='pair',columns='dir',values=col); return p[-1]-p[1]
P=pd.DataFrame({'dgamma':pairs('gamma'),'dgamma_rev':pairs('gamma_rev'),'dgamma_h1':pairs('gamma_h1'),'dgamma_h2':pairs('gamma_h2'),'dfmean':pairs('f_mean'),'dfstart':pairs('f_start')})
P['gmean']=r.groupby('pair').gamma.mean(); P['laser']=r.groupby('pair').laser.first(); P['order']=r.groupby('pair').order.first()
P['resid']=P.dgamma-P.groupby('laser').dgamma.transform('mean')
P.to_csv(OUT+"/pairs_gamma.csv")
for col in ['dgamma','dgamma_rev','dgamma_h1','dgamma_h2']:
    g=P.groupby('laser')[col]; m=g.mean(); sd=g.std(); n=g.size()
    eff=m['on']-m['off']; err=np.sqrt((sd**2/n).sum()); pooled=np.sqrt(((n-1)*sd**2).sum()/(n.sum()-2))
    print(f"{col}: mean on {m['on']:.3e} off {m['off']:.3e} sd on {sd['on']:.3e} off {sd['off']:.3e} effect {eff:.3e} +- {err:.3e}  pooled scatter {pooled:.3e}")
print('mean gamma',r.gamma.mean(),'std',r.gamma.std(),'by dir',r.groupby('dir').gamma.agg(['mean','std']).to_string())
print('mean f_mean',r.f_mean.mean()); print(P.groupby(['laser','order']).dgamma.agg(['mean','std','size']))
print('lag1 autocorr of resid',np.corrcoef(P.resid[:-1],P.resid[1:])[0,1])
