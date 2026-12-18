import sys; sys.path.insert(0,'.')
from common import *
import h5py
s=series()
env=None
for v in ['V1','V2','V3','V4']:
    with h5py.File(fe(f'OUTS_{v}_OUT_DQ'),'r') as f: x=f['data'][:]
    e=np.abs(x).reshape(-1,64).max(1)   # 16 Hz envelope
    print(v,'max',e.max(),'frac nonzero',(e>0).mean())
    if v!='V1': env=e if env is None else np.maximum(env,e)
    else: v1=e
sw={}
for v in ['V2','V3','V4']:
    with h5py.File(fe(f'OUTS_{v}_SWSTAT'),'r') as f: sw[v]=f['data'][:]
    print(v,'swstat values',np.unique(sw[v],return_counts=True))
np.savez(OUT+"/drive_env.npz",env=env,v1=v1,sw2=sw['V2'])
on=env>0
# falling edges followed by >=300 s of zero
idx=np.where(on[:-1]&~on[1:])[0]+1
nxt=np.searchsorted(np.where(on)[0],idx)  # next on sample
onidx=np.where(on)[0]
edges=[]
for i in idx:
    j=np.searchsorted(onidx,i); nx=onidx[j] if j<len(onidx) else len(on)
    if (nx-i)/16>=300: edges.append((GPS0+i/16,(nx-i)/16))
E=pd.DataFrame(edges,columns=['off_fe','quiet_s']); print(len(E)); print(E.quiet_s.describe())
if len(E)==len(s):
    s['off_fe']=E.off_fe.values; s['quiet_s']=E.quiet_s.values
    s['off_minus_host']=s.off_fe-s.field_off_host; s['off_minus_logged']=s.off_fe-s.fe_gps_field_off
    print(s[['off_minus_host','off_minus_logged','quiet_s']].describe().to_string())
    print(s[['name','off_minus_host','off_minus_logged','quiet_s']].iloc[::8].to_string())
    s[['name','off_fe','quiet_s','off_minus_host']].to_csv(OUT+"/edges.csv",index=False)
