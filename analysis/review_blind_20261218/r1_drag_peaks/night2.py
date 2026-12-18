import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
import pickle, scipy.signal as ss
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
C=pickle.load(open(OUT+'/night_curves.pkl','rb'))
C=[c for c in C if not (c['series']=='c' and c['name']=='O20')]
fg=np.linspace(0.900,1.000,401)
fig,ax=plt.subplots(3,1,figsize=(13,13))
stack={-1:[],1:[]}; rows=[]
for c in C:
    q=c['c16']; q=q[q.trel>8+8]  # 16-turn window fully after field_off+~8 s
    g=np.interp(fg,q.f.values[::-1],q.g.values[::-1],left=np.nan,right=np.nan); stack[c['dir']].append(g)
    ax[0].plot(q.f,q.g*1e4,lw=.4,color='C0' if c['dir']>0 else 'C3',alpha=.5)
    # per-coast peaks: excess above coast median, in 16-turn curve
    med=np.median(q.g); s=1.4826*np.median(np.abs(q.g-med))
    pk,pr=ss.find_peaks((q.g-med).values,height=4*s,prominence=4*s)
    for j in pk: rows.append(dict(series=c['series'],name=c['name'],dir=c['dir'],f=q.f.values[j],trel=q.trel.values[j],height=q.g.values[j]-med,snr=(q.g.values[j]-med)/s))
P=pd.DataFrame(rows); P.to_csv(OUT+'/night_peaks_per_coast.csv',index=False)
for dr,col in [(1,'C0'),(-1,'C3')]:
    A=np.array(stack[dr]); m=np.nanmedian(A,0); n=np.sum(np.isfinite(A),0); sd=np.nanstd(A,0)/np.sqrt(np.maximum(n,1))
    ok=n>=5; ax[1].plot(fg[ok],m[ok]*1e4,color=col,label=f'dir {dr:+d}: median of {len(A)} coasts'); ax[1].fill_between(fg[ok],(m-sd)[ok]*1e4,(m+sd)[ok]*1e4,color=col,alpha=.2)
    np.savetxt(OUT+f'/night_stack_dir{dr:+d}.csv',np.c_[fg,m,sd,n],header='f,median_gamma,sem,n',delimiter=',')
fr=pd.read_csv(OUT+'/free_gcurve_N16.csv'); k=fr.f>0.9; ax[1].plot(fr.f[k],fr.g[k]*1e4,'k',lw=.8,label='free coast (tracker)')
ax[1].set_ylim(1.5,7); ax[0].set_ylim(0,9)
for a in ax[:2]: a.invert_xaxis(); a.grid(alpha=.3); a.set_ylabel('gamma (1e-4/s)'); a.axvspan(0.935,0.965,color='g',alpha=.08)
ax[1].legend(fontsize=8); ax[0].set_title('night coasts b+c: gamma(f), 16-turn fits (blue dir +1, red dir -1); green = CLEAN-A')
ax[2].hist([P[P.dir==1].f,P[P.dir==-1].f],bins=np.arange(0.895,1.0,0.0025),color=['C0','C3'],label=['dir +1','dir -1'],stacked=True); ax[2].invert_xaxis(); ax[2].set_xlabel('rotor f (Hz)'); ax[2].set_ylabel('per-coast peaks >4 s'); ax[2].legend()
plt.tight_layout(); plt.savefig(OUT+'/night_gamma_vs_f.png',dpi=120)
print('n coasts',len(C)); print('peaks per coast (16-turn, >4 MAD-sigma above coast median):')
print(P.groupby(['dir',pd.cut(P.f,[0.89,0.905,0.918,0.93,0.965,0.975,0.99,1.01])]).agg(n=('f','size'),f_mean=('f','mean'),f_std=('f','std'),trel_mean=('trel','mean'),trel_std=('trel','std'),h=('height','median')).to_string())
