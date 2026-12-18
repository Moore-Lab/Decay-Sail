import sys; sys.path.insert(0,'.')
from common import *
import h5py
from scipy.signal import welch
e=pd.read_csv(OUT+"/edges.csv"); FS=1024
res={}; dc=[]
fh={c:h5py.File(fe(f'LES_{c}_IN1_DQ'),'r') for c in ['PIT','YAW','SUM']}
P16={c:[] for c in fh}; P64={c:[] for c in fh}
for _,r in e.iterrows():
    i0=int(round((r.sw_off_fe+20-GPS0)*FS)); i1=i0+395*FS
    row={'name':r['name']}
    for c in fh:
        x=fh[c]['data'][i0:i1].astype(float)
        row[c+'_mean']=x.mean(); row[c+'_std']=x.std(); row[c+'_nan']=int(np.isnan(x).sum())
        f16,p=welch(x,FS,'hann',16384,8192,detrend='linear'); P16[c].append(p[f16<=130])
        f64,p=welch(x,FS,'hann',65536,32768,detrend='linear'); P64[c].append(p[f64<=130])
    dc.append(row)
pd.DataFrame(dc).to_csv(OUT+"/coast_les_dc.csv",index=False)
np.savez(OUT+"/spectra.npz",f16=f16[f16<=130],f64=f64[f64<=130],**{c+'16':np.array(P16[c]) for c in fh},**{c+'64':np.array(P64[c]) for c in fh})
print(pd.DataFrame(dc).describe().T.to_string())
