import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d=load(FREE); t=d.host_time.values; T0=t[0]
tt,ph=unwrap_good(t,d.angle_deg.values,d.ncc.values,0.5); ph=ph-ph[0]
sgn=np.sign(ph[-1]); ph*=sgn
def windows_turns(N,step):
    rows=[]
    k=0.0
    while k+N<=ph[-1]:
        i0,i1=np.searchsorted(ph,[k,k+N])
        rows.append(quadfit(tt[i0:i1],ph[i0:i1])); k+=step
    a=np.array(rows); return pd.DataFrame(dict(t=a[:,0]-T0,f=a[:,1],fdot=a[:,2],ef=a[:,3],efdot=a[:,4],rms=a[:,5]))
def windows_time(W,step):
    rows=[]; s=tt[0]
    while s+W<=tt[-1]:
        i0=np.searchsorted(tt,s); 
        # integer number of turns closest to W
        n=np.floor(ph[np.searchsorted(tt,s+W)-1]-ph[i0]); i1=np.searchsorted(ph,ph[i0]+n)
        rows.append(quadfit(tt[i0:i1],ph[i0:i1])); s+=step
    a=np.array(rows); return pd.DataFrame(dict(t=a[:,0]-T0,f=a[:,1],fdot=a[:,2],ef=a[:,3],efdot=a[:,4],rms=a[:,5]))
res={}
for name,df in [('N5',windows_turns(5,5)),('N10',windows_turns(10,10)),('N20',windows_turns(20,20)),('T60',windows_time(60,60)),('T60s',windows_time(60,10)),('T20s',windows_time(20,5)),('T30',windows_time(30,30))]:
    df['g']=-df.fdot/df.f; df['eg']=df.efdot/df.f
    df.to_csv(f'{OUT}/free_gamma_{name}.csv',index=False); res[name]=df
    # empirical scatter: residual about a cubic in f
    p=np.polyfit(df.f,df.g,3); r=df.g-np.polyval(p,df.f)
    mad=1.4826*np.median(np.abs(r-np.median(r)))
    print(name,len(df),'median g %.3e'%df.g.median(),'formal eg med %.2e'%df.eg.median(),'resid std %.2e mad-std %.2e'%(r.std(),mad),'rms resid turns %.2e'%df.rms.median())
fig,ax=plt.subplots(3,1,figsize=(11,11))
for a,(k,c) in zip(ax,[('N10','C0'),('T30','C1'),('T60','C3')]):
    df=res[k]; a.errorbar(df.f,df.g*1e4,df.eg*1e4,fmt='.',ms=3,lw=.5,color=c,label=k+' independent windows (formal err)')
    if k=='T60': a.plot(res['T60s'].f,res['T60s'].g*1e4,'-',lw=.8,color='k',label='60 s window, 10 s step')
    if k=='T30': a.plot(res['T20s'].f,res['T20s'].g*1e4,'-',lw=.5,color='gray',label='20 s window, 5 s step')
    a.set_ylabel('gamma (1e-4 /s)'); a.legend(fontsize=8); a.grid(alpha=.3); a.invert_xaxis()
ax[0].set_ylim(-5,10); ax[1].set_ylim(0,5);
ax[-1].set_xlabel('rotor f (Hz)   [time runs left to right]'); ax[0].set_title('Free coast 12-17: gamma = -fdot/f from quadratic phase fits (tracker)')
plt.tight_layout(); plt.savefig(OUT+'/free_gamma_vs_f.png',dpi=130)
df=res['T60']; print(df.assign(g4=df.g*1e4,eg4=df.eg*1e4)[['t','f','g4','eg4']].round(4).to_string())
