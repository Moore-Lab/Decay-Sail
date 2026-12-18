import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
import h5py, scipy.signal as ss
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
def les(ch,folder=R+'/coast_1hz/fe',tag='1481619300_1481622800'):
    f=h5py.File(f'{folder}/Y1_RDS-LES_{ch}_IN1_DQ_{tag}.h5'); return f['data'][:].astype(float), f.attrs['gps_start'], f.attrs['sample_rate']
if __name__=='__main__':
    X={c:les(c)[0] for c in ['PIT','YAW','SUM']}; g0=1481619300; fs=1024
    for c in X: print(c,'mean %.4g std %.4g min %.4g max %.4g nan %d'%(X[c].mean(),X[c].std(),X[c].min(),X[c].max(),np.isnan(X[c]).sum()))
    # tracker span in FE gps: start log says FE GPS 1481619403 at 22:20:03, tracker first frame host 1797563994.57 (22:19:54.57?) 
    # decimate to 32 Hz for low-f look
    fig,ax=plt.subplots(3,1,figsize=(13,12))
    for a,c in zip(ax,X):
        y=ss.decimate(ss.decimate(X[c],8,ftype='fir'),4,ftype='fir'); f,t,S=ss.spectrogram(y-y.mean(),fs=32,nperseg=32*64,noverlap=32*48,window='hann')
        m=f<4; a.pcolormesh(t,f[m],10*np.log10(S[m]+1e-30),shading='auto',vmin=np.percentile(10*np.log10(S[m]+1e-30),50),vmax=np.percentile(10*np.log10(S[m]),99.9)); a.set_title(c+' spectrogram (64 s segments)'); a.set_ylabel('Hz')
    plt.tight_layout(); plt.savefig(OUT+'/les_specgram_low.png',dpi=110)
