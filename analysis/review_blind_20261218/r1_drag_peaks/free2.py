import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
def gamma_curve(tt,ph,N,step):
    rows=[]; k=ph[0]
    while k+N<=ph[-1]:
        i0,i1=np.searchsorted(ph,[k,k+N]); rows.append(quadfit(tt[i0:i1],ph[i0:i1])); k+=step
    a=np.array(rows); df=pd.DataFrame(dict(t=a[:,0],f=a[:,1],fdot=a[:,2])); df['g']=-df.fdot/df.f; return df
def baseline(df,order=2,nit=8,clip=2.5):
    m=np.ones(len(df),bool)
    for _ in range(nit):
        p=np.polyfit(df.f[m],df.g[m],order); r=df.g-np.polyval(p,df.f)
        s=1.4826*np.median(np.abs(r[m]-np.median(r[m]))); m=np.abs(r)<clip*s
    return p,s,m
def find_features(df,p,s,N,step,thr=3.0):
    """contiguous runs where excess (smoothed over independent-window scale) exceeds thr*s"""
    ex=(df.g-np.polyval(p,df.f)).values; hit=np.abs(ex)>thr*s
    feats=[]; i=0; n=len(df)
    while i<n:
        if hit[i]:
            j=i
            while j+1<n and (hit[j+1] or (j+2<n and hit[j+2])): j+=1
            # extend to where excess drops below 1 s
            a=i
            while a>0 and abs(ex[a-1])>1*s and np.sign(ex[a-1])==np.sign(ex[i]): a-=1
            b=j
            while b+1<n and abs(ex[b+1])>1*s and np.sign(ex[b+1])==np.sign(ex[j]): b+=1
            seg=slice(a,b+1); e=ex[seg]; f=df.f.values[seg]; t=df.t.values[seg]
            w=np.abs(e); fc=(f*w).sum()/w.sum(); tc=(t*w).sum()/w.sum()
            ipk=np.argmax(np.abs(e)); half=np.abs(e)>=0.5*abs(e[ipk])
            fw=f[half].max()-f[half].min(); tw=t[half].max()-t[half].min()
            dt=np.gradient(df.t.values)[seg]
            integ=(e*dt).sum()   # = extra fractional loss  -Delta ln f
            nind=max(1.0,(b-a+1)*step/N); sig_int=s*np.sqrt(nind)*(N*np.mean(np.gradient(df.t.values)[seg])/step)
            feats.append(dict(f_c=fc,f_pk=f[ipk],t_c=tc,fwhm_f=fw,fwhm_t=tw,height=e[ipk],base=np.polyval(p,f[ipk]),ratio=e[ipk]/np.polyval(p,f[ipk]),snr_pk=e[ipk]/s,dlnf=integ,snr_int=integ/sig_int,npts=b-a+1))
            i=b+1
        else: i+=1
    return pd.DataFrame(feats)
if __name__=='__main__':
    d=load(FREE); t=d.host_time.values; T0=t[0]
    tt,ph=unwrap_good(t,d.angle_deg.values,d.ncc.values,0.5); ph=(ph-ph[0])*np.sign(ph[-1]-ph[0])
    fig,ax=plt.subplots(2,1,figsize=(13,9))
    for a,(N,step) in zip(ax,[(6,1),(16,2)]):
        df=gamma_curve(tt,ph,N,step); df['t']-=T0
        p,s,m=baseline(df); F=find_features(df,p,s,N,step)
        print(f'--- N={N} turns step {step}: baseline poly(f) {p}, scatter s={s:.2e} /s, clipped frac {1-m.mean():.2f}')
        print(F.round(6).to_string())
        F.to_csv(f'{OUT}/free_features_N{N}.csv',index=False); df.to_csv(f'{OUT}/free_gcurve_N{N}.csv',index=False)
        a.plot(df.f,df.g*1e4,lw=.7); a.plot(df.f,np.polyval(p,df.f)*1e4,'k--',lw=.8)
        a.fill_between(df.f,(np.polyval(p,df.f)-3*s)*1e4,(np.polyval(p,df.f)+3*s)*1e4,color='k',alpha=.1)
        for _,r in F.iterrows(): a.axvline(r.f_c,color='r',lw=.4,alpha=.6)
        a.set_title(f'free coast, {N}-turn quadratic phase fits, step {step} turn; baseline quadratic in f, band ±3 s'); a.set_ylabel('gamma (1e-4/s)'); a.grid(alpha=.3); a.invert_xaxis()
    ax[-1].set_xlabel('rotor f (Hz)'); plt.tight_layout(); plt.savefig(OUT+'/free_gamma_fine.png',dpi=130)
