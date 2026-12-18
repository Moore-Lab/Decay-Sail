import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
import pickle
C=pickle.load(open(OUT+'/night_curves.pkl','rb'))
WIN={'FULL':None,'CLEAN-A':(0.935,0.965),'CLEAN-B':(0.935,0.975),'FEATURE':(0.900,0.933),'POSTHOC 0.915-0.975 (not prereg)':(0.915,0.975)}
def fit(c,win):
    q=c['c8']; T=c['t_end']-c['t_off']
    k=(q.trel>20+4.5)&(q.trel<T-2-4.5)   # 8-turn window (~8.5 s) fully inside [20, T-2]
    if win: k&=(q.f>=win[0])&(q.f<=win[1])
    q=q[k]
    if len(q)<5: return dict(g=np.nan,eg=np.nan,fm=np.nan,n=len(q),span=np.nan)
    A=np.polyfit(q.trel,np.log(q.f),1,cov=True); 
    return dict(g=-A[0][0],eg=np.sqrt(A[1][0,0]),fm=q.f.mean(),n=len(q),span=q.trel.max()-q.trel.min(),t0=q.trel.min())
rows=[]
for c in C:
    for w,win in WIN.items():
        r=fit(c,win); r.update(series=c['series'],name=c['name'],dir=c['dir'],pair=c['pair'],laser=c['laser'],window=w,f20=np.interp(20,c['c8s'].trel,c['c8s'].f)); rows.append(r)
D=pd.DataFrame(rows); D.to_csv(OUT+'/night_per_coast_gamma.csv',index=False)
bad={('c',10)}  # c O20 coasted at 0.28 Hz ("governor short of 1 Hz")
out=[]; allp=[]
for w in WIN:
    d=D[D.window==w]
    P=d.pivot_table(index=['series','pair','laser'],columns='dir',values=['g','fm','span']).dropna()
    P.columns=[f'{a}_{"m" if b<0 else "p"}' for a,b in P.columns]; P=P.reset_index()
    P['dg']=P.g_m-P.g_p; P['window']=w; P['flag']=[(s,p) in bad for s,p in zip(P.series,P.pair)]
    allp.append(P)
    for sel,lab in [(~P.flag,'b+c'),((~P.flag)&(P.series=='b'),'b'),((~P.flag)&(P.series=='c'),'c')]:
        p=P[sel]; on=p[p.laser=='on'].dg; off=p[p.laser=='off'].dg
        res=np.r_[on-on.mean(),off-off.mean()]; s=np.sqrt((res**2).sum()/(len(res)-2)); fm=d[d.g.notna()].fm.mean()
        eff=on.mean()-off.mean(); ee=s*np.sqrt(1/len(on)+1/len(off))
        gs=d[(d.g.notna())&~((d.series=='c')&(d.pair==10))]
        out.append(dict(window=w,set=lab,n_on=len(on),n_off=len(off),mean_g=gs.g.mean(),coast_std=gs.g.std(),std_dirp=gs[gs.dir>0].g.std(),std_dirm=gs[gs.dir<0].g.std(),mean_dg=p.dg.mean(),dg_on=on.mean(),dg_off=off.mean(),laser_eff=eff,err=ee,pair_scatter=s,mean_f=fm,scatter_Hz_s=s*fm,eff_Hz_s=eff*fm,err_Hz_s=ee*fm,span_s=gs.span.mean(),fit_err_med=gs.eg.median()))
O=pd.DataFrame(out); pd.concat(allp).to_csv(OUT+'/night_pairs.csv',index=False); O.to_csv(OUT+'/night_summary.csv',index=False)
pd.set_option('display.width',250)
for col in ['mean_g','coast_std','std_dirp','std_dirm','mean_dg','dg_on','dg_off','laser_eff','err','pair_scatter','scatter_Hz_s','eff_Hz_s','err_Hz_s','fit_err_med']: O[col]=O[col]*1e7
print('all rates in 1e-7 (/s, or Hz/s for *_Hz_s)'); print(O.round(2).to_string())
d=D[D.window=='FULL']; print(d[['series','name','dir','pair','laser','g','eg','fm','span','f20']].assign(g=d.g*1e4,eg=d.eg*1e7).round(4).to_string())
