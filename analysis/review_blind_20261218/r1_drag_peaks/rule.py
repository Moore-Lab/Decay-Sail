import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
from free2 import *
import scipy.signal as ss
d=load(FREE); t=d.host_time.values; T0=t[0]
tt,ph=unwrap_good(t,d.angle_deg.values,d.ncc.values,0.5); ph=(ph-ph[0])*np.sign(ph[-1]-ph[0])
N,step=8,1
df=gamma_curve(tt,ph,N,step); df['t']-=T0; p,s,m=baseline(df); ex=(df.g-np.polyval(p,df.f)).values
pk,pr=ss.find_peaks(ex,prominence=5*s,height=5*s,distance=3)
P=pd.DataFrame(dict(f=df.f.values[pk],t=df.t.values[pk],height=ex[pk],snr=ex[pk]/s,prom=pr['prominences']/s))
w=ss.peak_widths(ex,pk,rel_height=0.5); 
P['fwhm_f']=np.abs(np.interp(w[2],np.arange(len(df)),df.f)-np.interp(w[3],np.arange(len(df)),df.f)); P['fwhm_t']=w[0]*np.mean(np.diff(df.t))
print('N=8 step 1: baseline scatter s=%.2e'%s); 
# group peaks closer than 0.02 Hz
grp=np.cumsum(np.r_[0,(np.abs(np.diff(P.f))>0.02).astype(int)]); P['group']=grp
P['main']=False
for g in np.unique(grp):
    i=P[P.group==g].height.idxmax(); P.loc[i,'main']=True
print(P.round(5).to_string())
P.to_csv(OUT+'/free_peaks_components.csv',index=False)
M=P[P.main].reset_index(drop=True)
# group integrated excess
G=[]
for g in np.unique(grp):
    q=P[P.group==g]; lo,hi=q.f.min()-0.008,q.f.max()+0.008; k=(df.f>lo)&(df.f<hi)
    integ=(ex[k]*np.gradient(df.t.values)[k]).sum(); dur=np.gradient(df.t.values)[k].sum(); nind=dur/(N/df.f[k].mean())
    cen=(df.f[k]*np.clip(ex[k],0,None)).sum()/np.clip(ex[k],0,None).sum()
    G.append(dict(group=g,f_main=q[q.main].f.iloc[0],f_centroid=cen,f_lo=lo,f_hi=hi,dur_s=dur,dlnf=integ,sig=s*(N/df.f[k].mean())*np.sqrt(nind),ncomp=len(q),pk_height=q.height.max(),base=np.polyval(p,cen)))
G=pd.DataFrame(G); G['snr_int']=G.dlnf/G.sig; G['mean_excess_over_base']=G.dlnf/G.dur_s/G.base
print(G.round(6).to_string()); G.to_csv(OUT+'/free_features_groups.csv',index=False)
print('total excess dlnf %.4f of total ln ratio %.4f'%(G.dlnf.sum(),np.log(df.f.max()/df.f.min())))
# ---- rule 1: 1/f_k linear in k (equal spacing in period), is the offset an integer?
for label,fv in [('main peaks',M.f.values),('centroids',G.f_centroid.values)]:
    k=np.arange(len(fv)); A=np.polyfit(k,1/fv,1,cov=True); slope,icpt=A[0]; F=1/slope; n0=icpt/slope
    res=1/fv-np.polyval(A[0],k)
    # error on n0 by propagating
    J=np.array([-icpt/slope**2,1/slope]); en0=np.sqrt(J@A[1]@J); eF=np.sqrt(A[1][0,0])/slope**2
    print(f'{label}: 1/f = (n0+k)/F : F={F:.3f}±{eF:.3f} Hz, n0={n0:.2f}±{en0:.2f}; resid in f (mHz):',np.round(-res*fv**2*1e3,2))
    for n0i in [int(np.floor(n0)),int(np.ceil(n0))]:
        n=n0i+k; Fi=np.sum(n*n)/np.sum(n/fv)*1.0; Fi=np.mean(n*fv)  # simple mean of n f
        r=fv-Fi/n; print(f'   integer n0={n0i}: F=mean(n f)={Fi:.4f} (std of n*f {np.std(n*fv,ddof=1):.4f}), resid f-F/n (mHz) {np.round(r*1e3,2)}, rms {np.sqrt(np.mean(r**2))*1e3:.2f} mHz')
# ---- alternative rules: equal spacing in f; geometric
fv=M.f.values; k=np.arange(len(fv))
for name,y in [('linear in f',fv),('geometric (ln f linear)',np.log(fv)),('1/f linear',1/fv)]:
    c=np.polyfit(k,y,1); r=y-np.polyval(c,k); 
    rf=r if name=='linear in f' else (r*fv if 'geo' in name else -r*fv**2)
    print(f'{name}: rms resid {np.sqrt(np.mean(rf**2))*1e3:.2f} mHz (2 free params)')
# ---- scan F for F/n rule with all component peaks, compare to chance
def score(F,fv): x=F/fv; return np.sqrt(np.mean(((x-np.round(x))*fv**2/F)**2))  # rms resid in Hz
Fs=np.arange(3,40,0.002)
for label,fv in [('main',M.f.values),('all components',P.f.values)]:
    sc=np.array([score(F,fv) for F in Fs]); i=np.argsort(sc)[:1]
    # local minima list
    mn=ss.argrelmin(sc,order=50)[0]; best=mn[np.argsort(sc[mn])[:6]]
    print(label,'best F/n fits (F, rms mHz):',[(round(Fs[j],3),round(sc[j]*1e3,2)) for j in best])
# second series among non-main components
sec=P[~P.main]; print('non-main components f*n for n=round(12.9/f):'); 
for _,r in sec.iterrows(): print('  f=%.4f snr=%.0f  n=%d  n*f=%.3f'%(r.f,r.snr,round(12.9/r.f),round(12.9/r.f)*r.f))
print('main: n*f', [(round(f,4),round(12.78/f),round(round(12.78/f)*f,3)) for f in M.f])
