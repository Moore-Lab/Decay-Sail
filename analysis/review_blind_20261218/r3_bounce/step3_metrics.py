import sys; sys.path.insert(0,'.')
from common import *
S=np.load(OUT+"/spectra.npz"); f=S['f16']; df=f[1]; F=S['f64']; dF=F[1]
g=pd.read_csv(OUT+"/coast_gamma.csv"); dc=pd.read_csv(OUT+"/coast_les_dc.csv")
def band(P,f,lo,hi,bg,d): m=(f>=lo-1e-9)&(f<=hi+1e-9); return max(((P[m]-bg).sum()*d),0)**.5
def med(P,f,rs): m=np.zeros(len(f),bool); [m.__ior__((f>=a)&(f<=b)) for a,b in rs]; return np.median(P[m])
rows=[]
for i in range(104):
    r={'name':g.name[i]}
    for c in ['PIT','YAW','SUM']:
        P=S[c+'16'][i]; Q=S[c+'64'][i]
        bg=med(P,f,[(30,30.8),(36.3,37)]); bgQ=med(Q,F,[(30,30.8),(36.3,37)])
        m=(f>=33.2)&(f<=34.0); fc16=f[m][np.argmax(P[m])]
        mq=(F>=fc16-.25)&(F<=fc16+.25); w=np.clip(Q[mq]-bgQ,0,None); r[c+'_fc']=(w*F[mq]).sum()/w.sum()
        r[c+'_C0']=band(P,f,fc16-.22,fc16+.22,bg,df)
        r[c+'_SBm2']=band(P,f,fc16-1.15,fc16-.72,bg,df); r[c+'_SBp2']=band(P,f,fc16+.72,fc16+1.15,bg,df)
        r[c+'_SBm1']=band(P,f,fc16-.68,fc16-.28,bg,df); r[c+'_SBp1']=band(P,f,fc16+.28,fc16+.68,bg,df)
        r[c+'_CL']=band(P,f,31,36.2,bg,df)
        r[c+'_H2']=band(P,f,2*fc16-.4,2*fc16+.4,med(P,f,[(65.5,66.3),(68,68.8)]),df)
        b6=med(P,f,[(59.2,59.6),(60.3,60.7)]); r[c+'_M60']=band(P,f,59.8,60.05,b6,df)
        mq=(F>=59.8)&(F<=60.05); w=np.clip(Q[mq]-med(Q,F,[(59.2,59.6),(60.3,60.7)]),0,None); r[c+'_f60']=(w*F[mq]).sum()/w.sum()
        mm=(f>=40)&(f<=100)&~((f>59.5)&(f<60.5))&~((f>66.5)&(f<68)); r[c+'_BB']=(P[mm].sum()*df)**.5
        r[c+'_DC']=dc[c+'_mean'][i]
    rows.append(r)
M=pd.DataFrame(rows); M.to_csv(OUT+"/coast_lines.csv",index=False)
pd.set_option('display.width',250)
d=M.drop(columns='name').describe().T[['mean','std','min','max']]; d['cv']=d['std']/d['mean']; print(d.to_string())
print('corr C0 PIT-YAW',np.corrcoef(M.PIT_C0,M.YAW_C0)[0,1],'PIT-SUM',np.corrcoef(M.PIT_C0,M.SUM_C0)[0,1],' fc PIT-YAW',np.corrcoef(M.PIT_fc,M.YAW_fc)[0,1])
print('C0 by dir', M.groupby(g['dir']).PIT_C0.agg(['mean','std']).to_string()); print('fc by dir', M.groupby(g['dir']).PIT_fc.agg(['mean','std']).to_string())
print('C0 by laser', M.groupby(g['laser']).PIT_C0.agg(['mean','std']).to_string())
print('C0 PIT every 4th',M.PIT_C0.values[::4].round(2)); print('fc every 4th',M.PIT_fc.values[::4].round(3))
