import sys; sys.path.insert(0,'.')
from common import *
from scipy.stats import spearmanr, pearsonr
rng=np.random.default_rng(1)
g=pd.read_csv(OUT+"/coast_gamma.csv"); M=pd.read_csv(OUT+"/coast_lines.csv"); A=g.merge(M,on='name')
A['logPIT_C0']=np.log(A.PIT_C0)
cols=[c for c in M.columns if c!='name']+['f_mean','f_start','logPIT_C0']
def pd_(col):
    p=A.pivot(index='pair',columns='dir',values=col); return (p[-1]-p[1])
P=pd.DataFrame({c:pd_(c) for c in cols+['gamma','gamma_rev']})
P['laser']=A.groupby('pair').laser.first(); P['order']=A.groupby('pair').order.first()
las=(P.laser=='on').values
def demean(x): x=np.asarray(x,float).copy(); [x.__setitem__(m,x[m]-x[m].mean()) for m in (las,~las)]; return x
y=demean(P.gamma); P['resid']=y
def perm_p(x,y,n=20000):
    r0=abs(np.corrcoef(x,y)[0,1]); cnt=0
    i_on=np.where(las)[0]; i_off=np.where(~las)[0]
    for _ in range(n):
        yp=y.copy(); yp[i_on]=y[rng.permutation(i_on)]; yp[i_off]=y[rng.permutation(i_off)]
        cnt+=abs(np.corrcoef(x,yp)[0,1])>=r0
    return (cnt+1)/(n+1)
def block_p(x,y,B=4,n=20000):
    r0=abs(np.corrcoef(x,y)[0,1]); nb=len(y)//B; cnt=0
    for _ in range(n):
        o=rng.permutation(nb); idx=np.concatenate([np.arange(b*B,(b+1)*B) for b in o])
        cnt+=abs(np.corrcoef(x,y[idx])[0,1])>=r0
    return (cnt+1)/(n+1)
def shift_p(x,y):
    r0=abs(np.corrcoef(x,y)[0,1]); rs=[abs(np.corrcoef(x,np.roll(y,k))[0,1]) for k in range(1,len(y))]
    return (np.sum(np.array(rs)>=r0)+1)/len(y)
def slope(x,y):
    b=np.dot(x,y)/np.dot(x,x); res=y-b*x; se=np.sqrt(res.var(ddof=3)/np.dot(x,x)); return b,se
rows=[]; half=np.arange(52)<26
for c in cols:
    x=demean(P[c]); 
    if x.std()==0: continue
    r=np.corrcoef(x,y)[0,1]; rs=spearmanr(x,y)[0]; b,se=slope(x,y)
    sub={k:np.corrcoef(x[m]-x[m].mean(),y[m]-y[m].mean())[0,1] for k,m in [('h1',half),('h2',~half),('on',las),('off',~las)]}
    rows.append(dict(metric=c,r=r,spearman=rs,slope=b,slope_se=se,p_perm=perm_p(x,y,5000),r_h1=sub['h1'],r_h2=sub['h2'],r_on=sub['on'],r_off=sub['off'],sd_x=x.std(ddof=2)))
R=pd.DataFrame(rows).sort_values('p_perm'); R.to_csv(OUT+"/corr_table.csv",index=False)
pd.set_option('display.width',250); pd.set_option('display.float_format',lambda v:f'{v:.3g}')
print(R.to_string(index=False))
best=R.metric.iloc[0]; x=demean(P[best]); print('best',best,'perm p (20000)',perm_p(x,y),'block-4 p',block_p(x,y),'circ-shift p',shift_p(x,y))
P.to_csv(OUT+"/pairs_all.csv")
