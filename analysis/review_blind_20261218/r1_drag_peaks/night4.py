import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
import pickle
C=pickle.load(open(OUT+'/night_curves.pkl','rb'))
c=[c for c in C if c['series']=='c' and c['name']=='O17'][0]
q=c['c8']; print('c O17 8-turn windows:'); print(q.assign(g4=q.g*1e4)[['trel','f','g4']].round(4).iloc[::2].to_string())
print(c['stop'])
# f-lock vs t-lock
P=pd.read_csv(OUT+'/night_peaks_per_coast.csv'); f20={(c['series'],c['name']):np.interp(20,c['c8s'].trel,c['c8s'].f) for c in C}
P['f20']=[f20[(s,n)] for s,n in zip(P.series,P.name)]
for lo,hi,lab in [(0.905,0.918,'0.912'),(0.918,0.93,'0.923'),(0.975,0.99,'0.983')]:
    p=P[(P.f>lo)&(P.f<hi)&(P.snr>6 if lab!='0.923' else P.snr>4)]
    p=p.loc[p.groupby(['series','name']).snr.idxmax()]
    a=np.polyfit(p.f20,p.f,1,cov=True); b=np.polyfit(p.f20,p.trel,1,cov=True)
    print(f'feature {lab}: n={len(p)} coasts; peak f mean {p.f.mean():.5f} std {p.f.std()*1e3:.2f} mHz; trel mean {p.trel.mean():.1f} std {p.trel.std():.1f} s; f20 std {p.f20.std()*1e3:.2f} mHz')
    print(f'    d(f_peak)/d(f20) = {a[0][0]:.3f} ± {np.sqrt(a[1][0,0]):.3f}  (0 = locked to f, 1 = locked to time since field-off); d(trel)/d(f20) = {b[0][0]:.0f} ± {np.sqrt(b[1][0,0]):.0f} s/Hz (f-locked expectation 1/(gamma f) ~ {1/(2.2e-4*0.95):.0f})')
    for dr in (1,-1): print('    dir %+d: f_peak mean %.5f ± %.5f (n=%d)'%(dr,p[p.dir==dr].f.mean(),p[p.dir==dr].f.std()/np.sqrt((p.dir==dr).sum()),(p.dir==dr).sum()))
# robustness of scatter: drop c pair 9
Pr=pd.read_csv(OUT+'/night_pairs.csv'); Pr=Pr[~Pr.flag]
for w in ['FULL','CLEAN-A','CLEAN-B']:
    for drop in [False,True]:
        p=Pr[Pr.window==w]; 
        if drop: p=p[~((p.series=='c')&(p.pair==9))]
        on=p[p.laser=='on'].dg; off=p[p.laser=='off'].dg; res=np.r_[on-on.mean(),off-off.mean()]; s=np.sqrt((res**2).sum()/(len(res)-2))
        mad=1.4826*np.median(np.abs(res-np.median(res)))
        print(f'{w:8s} drop c9={drop}: n={len(p)} scatter {s*1e7:.1f}e-7 /s (MAD-based {mad*1e7:.1f}) laser eff {1e7*(on.mean()-off.mean()):.1f} ± {1e7*s*np.sqrt(1/len(on)+1/len(off)):.1f} e-7; median-based eff {1e7*(on.median()-off.median()):.1f}')
p=Pr[Pr.window=='CLEAN-A']; print(p.assign(dg7=p.dg*1e7)[['series','pair','laser','dg7']].round(1).to_string())
