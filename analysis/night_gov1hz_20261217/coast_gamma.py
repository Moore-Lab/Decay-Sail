"""Per-coast gamma, 12-17/18 governor nights (b + c): fits from 0/60/120/180 s after field-off+5. usage: coast_gamma.py LASER_DIR OUT_CSV"""
import csv,sys,numpy as np
sys.path.insert(0,'analysis/tilt_tuning_20261123')
from tilt_readout import read_window, turns, FPS
D=sys.argv[1]
trk=D+'night_gov1hz/tracker/blob_live_gps1481603720.csv'
st={}
out=[]
for run,off in (('b',0),('c',14)):
    L={x['event'].split()[1]:x['state'] for x in csv.DictReader(open(D+f'night_gov1hz_{run}/laser.csv')) if x['event'].startswith('coast_start')}
    for r in csv.DictReader(open(D+f'night_gov1hz_{run}/series.csv')):
        if not r.get('coast_end_host'): continue
        t0=float(r['field_off_host'])+5; R=read_window(trk,t0,float(r['coast_end_host'])-2)
        k,h,a,rr,n=R.T; t=k/FPS; t=t+np.median(h-t)-t0
        tr,_=turns(t,np.degrees(np.unwrap(np.radians(a))),int(r['dir']),n>=0.5)
        T,F=tr[:,0],tr[:,1]
        g=[-1e6*np.polyfit(T[T>=s],np.log(F[T>=s]),1)[0] for s in (0,60,120,180)]
        res=np.log(F)-np.polyval(np.polyfit(T[T>=120],np.log(F[T>=120]),1),T)
        out.append([run,r['name'],int(r['pair'])+off,int(r['dir']),L.get(r['name'],''),F.mean()]+g+[1e3*res[T<60].std(),1e3*res[T>=120].std()])
with open(sys.argv[2],'w') as f:
    w=csv.writer(f); w.writerow('run name pair dir state fm g0 g60 g120 g180 rs_early rs_late'.split()); w.writerows(out)
