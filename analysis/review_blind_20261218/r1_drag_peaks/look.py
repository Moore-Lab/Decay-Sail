import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
d=load(FREE); t=d.host_time.values; print(len(d), t[-1]-t[0])
dt=np.diff(t); print('dt median',np.median(dt),'p1,p99',np.percentile(dt,[1,99]),'max',dt.max(),'n>30ms',(dt>0.03).sum())
print('ncc pct',np.percentile(d.ncc,[0.1,1,5,25,50,75,99]))
print('r_px pct',np.percentile(d.r_px,[0.1,1,50,99,99.9]))
for thr in [0.3,0.5,0.6,0.7]: print(thr,(d.ncc<thr).sum())
tt,ph=unwrap_good(t,d.angle_deg.values,d.ncc.values,0.5)
print('turns',ph[-1]-ph[0], 'mean f',(ph[-1]-ph[0])/(tt[-1]-tt[0]))
dp=np.diff(ph); print('step turns pct',np.percentile(dp,[0,0.1,50,99.9,100]))
# rough f
for a in range(0,len(tt)-5000,15000):
    print(round(tt[a]-t[0]), (ph[a+2500]-ph[a])/(tt[a+2500]-tt[a]))
