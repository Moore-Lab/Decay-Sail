import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
from free2 import gamma_curve
import pickle
d=load(NIGHT); t=d.host_time.values
print('rows',len(d),'ncc pct',np.percentile(d.ncc,[0.01,0.1,1,50]),'n ncc<0.6',(d.ncc<0.6).sum(),'n<0.5',(d.ncc<0.5).sum(),'max dt',np.diff(t).max(),'n dt>0.05',(np.diff(t)>0.05).sum())
out=[]
for s in 'bc':
    S=pd.read_csv(f'{R}/laser/night_gov1hz_{s}/series.csv'); L=pd.read_csv(f'{R}/laser/night_gov1hz_{s}/laser.csv')
    st=L[L.event=='set'].set_index('pair').state.to_dict()
    for _,r in S.iterrows():
        i0,i1=np.searchsorted(t,[r.field_off_host-2,r.coast_end_host+1]); q=d.iloc[i0:i1]
        g=q.ncc.values>=0.6
        tt=q.host_time.values[g]; ph=np.unwrap(np.deg2rad(q.angle_deg.values[g]))/(2*np.pi)
        sg=np.sign(ph[-1]-ph[0]); ph=(ph-ph[0])*sg
        c8=gamma_curve(tt,ph,8,8); c8s=gamma_curve(tt,ph,8,1); c16=gamma_curve(tt,ph,16,2)
        for c in (c8,c8s,c16): c['trel']=c.t-r.field_off_host
        out.append(dict(series=s,name=r['name'],dir=r['dir'],pair=r['pair'],pos=r['pos'],laser=st.get(r['pair']),spinup=r['spinup_type'],stop=r['stop_reason'],t_off=r.field_off_host,t_end=r.coast_end_host,track_sign=sg,nbad=(~g).sum(),maxgap=np.diff(tt).max(),c8=c8,c8s=c8s,c16=c16))
        print(s,r['name'],r['dir'],'sign',sg,'pair',r['pair'],st.get(r['pair']),'bad',(~g).sum(),'maxgap %.3f'%np.diff(tt).max(),'f: start %.4f t=20s %.4f end %.4f'%(c8s.f.iloc[0],np.interp(20,c8s.trel,c8s.f),c8s.f.iloc[-1]))
pickle.dump(out,open(OUT+'/night_curves.pkl','wb'))
