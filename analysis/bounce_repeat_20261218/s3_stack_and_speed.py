import sys; sys.path.insert(0,'.')
from common import *
from scipy.stats import spearmanr
rng=np.random.default_rng(3)
out=[]
# --- stacked limit
for n in ['1127','1128']:
    S=np.load(od(n)+"/spectra.npz"); f=S['f16']; df=f[1]
    for c in ['PIT','YAW','SUM']:
        P=S[c+'16']; bgm=((f>=30)&(f<=30.8))|((f>=36.3)&(f<=37)); bg=np.median(P[:,bgm],1)
        R=P/bg[:,None]; mean=R.mean(0)   # stack of normalised PSD
        m=(f>=33.0)&(f<=34.2); ref=(f>=34.6)&(f<=37)
        sd_ref=mean[ref].std(); 
        # amplitude limit: 5-sigma excess in one bin of stacked normalised PSD -> rms amplitude sqrt(excess*bg*df*~1.5 (hann ENBW))
        lim=np.sqrt(5*sd_ref*np.median(bg)*df*1.5)
        out.append(dict(night=n,ch=c,stack_max_in_33_34=mean[m].max(),stack_mean_ref=mean[ref].mean(),stack_sd_ref=sd_ref,
                        peak_f=f[m][np.argmax(mean[m])],lim5sigma_rms_counts=lim,bg_asd=np.sqrt(np.median(bg))))
L=pd.DataFrame(out); print(L.to_string()); L.to_csv(OUT+"/stack_limit.csv",index=False)
# --- pairs, speed
def pairs(g,col):
    p=g.pivot(index='pair',columns='dir',values=col); return p[-1]-p[1]
def demean(x,las): x=np.asarray(x,float).copy(); x[las]-=x[las].mean(); x[~las]-=x[~las].mean(); return x
def eff(d,las):
    a,b=d[las],d[~las]; return a.mean()-b.mean(), np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)), np.sqrt(((len(a)-1)*a.var(ddof=1)+(len(b)-1)*b.var(ddof=1))/(len(d)-2))
allP=[]
for n in ['1127','1128']:
    g=pd.read_csv(od(n)+"/coast_gamma.csv")
    P=pd.DataFrame({'dgamma':pairs(g,'gamma'),'dfmean':pairs(g,'f_mean'),'dfstart':pairs(g,'f_start'),'dgamma_rev':pairs(g,'gamma_rev')})
    P['laser']=g.groupby('pair').laser.first(); P['night']=n; allP.append(P); P.to_csv(od(n)+"/pairs.csv")
    las=(P.laser=='on').values; y=demean(P.dgamma,las); x=demean(P.dfmean,las)
    r=np.corrcoef(x,y)[0,1]; b=x@y/(x@x)
    i_on=np.where(las)[0]; i_off=np.where(~las)[0]; cnt=0
    for _ in range(20000):
        yp=y.copy(); yp[i_on]=y[rng.permutation(i_on)]; yp[i_off]=y[rng.permutation(i_off)]; cnt+=abs(np.corrcoef(x,yp)[0,1])>=abs(r)
    h=np.arange(len(y))<len(y)//2
    e0=eff(P.dgamma.values,las); res=P.dgamma.values-(x@y/(x@x))*P.dfmean.values  # regressor not laser-demeaned
    res2=P.dgamma.values-b*x   # laser-demeaned regressor
    dof=len(y)-3; e1=eff(res2,las); sc=e1[2]*np.sqrt((len(y)-2)/dof); e2=eff(res,las)
    print(f"\n{n}: laser effect raw {e0[0]:.3e} +- {e0[1]:.2e} scatter {e0[2]:.3e}; speed: r={r:.3f} spearman {spearmanr(x,y)[0]:.3f} slope {b:.3e} perm p={(cnt+1)/20001:.5f}; halves {np.corrcoef(x[h],y[h])[0,1]:.2f}/{np.corrcoef(x[~h],y[~h])[0,1]:.2f} on {np.corrcoef(x[las],y[las])[0,1]:.2f} off {np.corrcoef(x[~las],y[~las])[0,1]:.2f}")
    print(f"   after speed: scatter(dof-corr) {sc:.3e}, effect {e2[0]:.3e} +- {e2[1]*np.sqrt((len(y)-2)/dof):.2e}; sd of dfmean {P.dfmean.std():.4f} Hz; laser on-off of dfmean {eff(P.dfmean.values,las)[0]/eff(P.dfmean.values,las)[1]:.2f} sigma; lag1 resid {np.corrcoef(y[:-1],y[1:])[0,1]:.2f}")
    print('   pair means on/off',P.groupby('laser').dgamma.mean().to_dict(),' order +-/-+ n/a; dir of first coast:',g.groupby('pair').dir.first().value_counts().to_dict())
# combined
P=pd.concat(allP); las=(P.laser=='on').values; 
Pn=P.night.values
y=np.concatenate([demean(P.dgamma[Pn==n],las[Pn==n]) for n in ['1127','1128']]); x=np.concatenate([demean(P.dfmean[Pn==n],las[Pn==n]) for n in ['1127','1128']])
print('\ncombined (night-wise laser-demeaned): r speed',np.corrcoef(x,y)[0,1],'slope',x@y/(x@x))
