import sys; sys.path.insert(0,'.')
from common import *
import h5py
n=sys.argv[1]; c=cfg(n); s=series(n); o=od(n)
print(n, s.groupby('pair').size().value_counts().to_dict(), s.groupby('pair').dir.sum().abs().max())
# tracker
t=pd.read_csv(f"{RD(n)}/tracker/blob_live_{c['trk']}.csv",comment='#',usecols=['host_time','angle_deg','ncc','source'])
np.savez(o+"/tracker.npz",t=t.host_time.values,a=t.angle_deg.values,ncc=t.ncc.values,raw=(t.source=='raw').values)
print('tracker frames',len(t),'median dt',np.median(np.diff(t.host_time)),'max dt',np.diff(t.host_time).max(),'ncc min',t.ncc.min())
# edges
sw={};
for v in ['V2','V3','V4']:
    with h5py.File(fe(n,f'OUTS_{v}_SWSTAT'),'r') as f: sw[v]=f['data'][:]; rate=f.attrs['sample_rate']; g0=f.attrs['gps_start']
    print(v,'rate',rate,'gps0',g0,'values',np.unique(sw[v])[:8], len(sw[v]))
E_=[]
x=sw['V2']; print('edges per channel',[(np.where((sw[v][:-1]==48128)&(sw[v][1:]==44032))[0].size) for v in sw])
idx=np.where((x[:-1]==48128)&(x[1:]==44032))[0]+1
off=g0+idx/rate
print('n edges',len(off))
# match to coast
res=[]
for _,r in s.iterrows():
    j=np.argmin(abs(off-r.fe_gps_field_off)); res.append((r['name'],off[j],off[j]-r.fe_gps_field_off,abs(off-r.fe_gps_field_off).argsort()[1]))
E=pd.DataFrame(res,columns=['name','sw_off_fe','minus_logged','_']).drop(columns='_')
E['host']=s.field_off_host.values; E['fe_minus_host']=E.sw_off_fe-E.host
print(E.minus_logged.describe().to_string()); print('dup matches',E.sw_off_fe.duplicated().sum())
# quiet check: gap to next edge
print('FE-host range',E.fe_minus_host.min(),E.fe_minus_host.max())
# smoothness
p=np.polyfit(E.host,E.fe_minus_host,1); print('linear fit rms',np.std(E.fe_minus_host-np.polyval(p,E.host)), 'slope',p[0])
# drive leak check over 20..415 s window: max |V2..V4 OUT|
leak=[]
fh={v:h5py.File(fe(n,f'OUTS_{v}_OUT_DQ'),'r') for v in ['V1','V2','V3','V4']}
rt=fh['V2'].attrs['sample_rate']; gs=fh['V2'].attrs['gps_start']
for _,r in E.iterrows():
    i0=int(round((r.sw_off_fe+20-gs)*rt)); i1=int(round((r.sw_off_fe+415-gs)*rt))
    leak.append([np.abs(fh[v]['data'][i0:i1]).max() for v in fh])
E[['leakV1','leakV2','leakV3','leakV4']]=np.array(leak)
print('leak max',E[['leakV1','leakV2','leakV3','leakV4']].max().to_dict(), 'rate',rt,gs)
E.to_csv(o+"/edges.csv",index=False)
