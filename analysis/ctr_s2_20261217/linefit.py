import sys, csv, numpy as np, h5py
from scipy.signal import welch
from scipy.optimize import curve_fit
d=sys.argv[1]; tag=sys.argv[2]; chan=sys.argv[3] if len(sys.argv)>3 else 'LES_PIT_IN1_DQ'
import glob
fn=glob.glob(f'{d}/*_fe/Y1_RDS-{chan}_*.h5')[0]
f=h5py.File(fn); X=f['data'][:]; fs=f.attrs['sample_rate']; g0=f.attrs['gps_start']
t=g0+np.arange(len(X))/fs
sched=list(csv.DictReader(l for l in open(glob.glob(f'{d}/ctr_probe_sweep_*{tag}_schedule.csv')[0]) if not l.startswith('#')))
def lor(fr,A,f0,g,B): return A*(g/2)**2/((fr-f0)**2+(g/2)**2)+B
def fit(fr,p,lo=32.8,hi=34.4):
    b=(fr>lo)&(fr<hi); k=np.argmax(p[b])
    p0=[p[b][k],fr[b][k],0.1,np.median(p[b])]
    c,cv=curve_fit(lor,fr[b],p[b],p0=p0,maxfev=20000); e=np.sqrt(np.diag(cv))
    return c,e
s0=float(sched[0]['fe_gps_start']); s1=float(sched[-1]['fe_gps_start'])+float(sched[-1]['duration'])
for nm,m in [('pre',(t>g0+2)&(t<s0-22)),('post',(t>s1+5))]:
    fr,p=welch(X[m],fs,nperseg=int(fs*32),noverlap=int(fs*16))
    c,e=fit(fr,p); print(f'{nm:5s} T={m.sum()/fs:.0f}s f0 {c[1]:.3f}±{e[1]:.3f} Hz  FWHM {abs(c[2]):.3f}±{e[2]:.3f} Hz  Q~{c[1]/abs(c[2]):.0f}')
# per V_dc: average periodograms of each segment after 3 s, 12 s each, zero-pad 8x; mask drive bins
for v in sorted({int(s['vdc']) for s in sched}):
    acc=None
    for s in sched:
        if int(s['vdc'])!=v: continue
        a=float(s['fe_gps_start']); m=(t>a+3)&(t<a+float(s['duration']))
        x=X[m]-X[m].mean(); w=np.hanning(len(x)); n=8*len(x)
        P=np.abs(np.fft.rfft(x*w,n))**2; fr=np.fft.rfftfreq(n,1/fs)
        acc=P if acc is None else acc+P
    # remove drive band if drive frequencies overlap the line: skip via mask ±0.06 Hz around each schedule freq
    drv=sorted({float(s['freq']) for s in sched})
    keep=np.ones_like(fr,bool)
    for q in drv: keep&=np.abs(fr-q)>0.06
    b=keep&(fr>32.8)&(fr<34.4)
    c,cv=curve_fit(lor,fr[b],acc[b],p0=[acc[b].max(),fr[b][np.argmax(acc[b])],0.1,np.median(acc[b])],maxfev=20000); e=np.sqrt(np.diag(cv))
    print(f'V_dc {v}: f0 {c[1]:.3f}±{e[1]:.3f} Hz  FWHM {abs(c[2]):.3f}±{e[2]:.3f}  (drive bins masked: {drv[0]}..{drv[-1]})')
