import sys, csv, glob, numpy as np, h5py
from scipy.optimize import curve_fit
d=sys.argv[1]; tag=sys.argv[2]
f=h5py.File(glob.glob(f'{d}/*_fe/Y1_RDS-LES_PIT_IN1_DQ_*.h5')[0]); X=f['data'][:]; fs=f.attrs['sample_rate']; g0=f.attrs['gps_start']
t=g0+np.arange(len(X))/fs
sched=list(csv.DictReader(l for l in open(glob.glob(f'{d}/ctr_probe_sweep_*{tag}_schedule.csv')[0]) if not l.startswith('#')))
drv=sorted({float(s['freq']) for s in sched})
def lor(fr,A,f0,g,B): return A*(g/2)**2/((fr-f0)**2+(g/2)**2)+B
def spec(s):
    a=float(s['fe_gps_start']); m=(t>a+3)&(t<a+float(s['duration']))
    x=X[m]-X[m].mean(); n=8*len(x); return np.fft.rfftfreq(n,1/fs), np.abs(np.fft.rfft(x*np.hanning(len(x)),n))**2
fr,_=spec(sched[0]); keep=(fr>32.8)&(fr<34.4)
for q in drv: keep&=np.abs(fr-q)>0.06
# split chronologically into 4 quarters; fit each V_dc per quarter
n=len(sched); res={}
for qi in range(4):
    part=sched[qi*n//4:(qi+1)*n//4]
    for v in (1200,4000):
        acc=sum(spec(s)[1] for s in part if int(s['vdc'])==v)
        c,_=curve_fit(lor,fr[keep],acc[keep],p0=[acc[keep].max(),33.56,0.15,np.median(acc[keep])],maxfev=20000)
        res.setdefault(v,[]).append(c[1])
for v in res: print(v, np.round(res[v],3))
dd=np.array(res[4000])-np.array(res[1200]); print('4000-1200 per quarter',np.round(dd,3),'mean %.3f ± %.3f Hz'%(dd.mean(),dd.std(ddof=1)/2))
