import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
from les1 import les
from free2 import gamma_curve, baseline, find_features
import scipy.signal as ss, scipy.interpolate as si
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
def les_phase(x,fs_in=1024,frange=(1.6,2.1),fend=0.8,bw=0.2):
    """rotor phase (turns) from the 2f LES line. returns t (s from start, 32 Hz), phase_turns, amplitude"""
    y=ss.decimate(ss.decimate(x,8,ftype='fir'),4,ftype='fir'); fs=32.; y=y-y.mean(); t=np.arange(len(y))/fs
    f,ts,S=ss.spectrogram(y,fs=fs,nperseg=int(fs*32),noverlap=int(fs*24),window='hann',nfft=int(fs*256))
    # ridge follow, starting in frange, going down
    ridge=[]; m=(f>frange[0])&(f<frange[1]); fc=f[m][np.argmax(S[m,0])]
    for j in range(S.shape[1]):
        m=(f>fc-0.06)&(f<fc+0.03); fc=f[m][np.argmax(S[m,j])]; ridge.append(fc)
    ridge=np.array(ridge)
    fref=si.UnivariateSpline(ts,ridge,k=3,s=len(ts)*0.004**2)(t)
    phref=2*np.pi*np.cumsum(fref)/fs
    z=y*np.exp(-1j*phref)
    b=ss.firwin(int(fs*8)+1,bw,fs=fs); zf=ss.filtfilt(b,[1.],z)
    ph=(phref+np.unwrap(np.angle(zf)))/(4*np.pi)
    return t,ph,2*np.abs(zf),ts,ridge
if __name__=='__main__':
    fig,ax=plt.subplots(3,1,figsize=(13,12),sharex=True)
    trk=pd.read_csv(OUT+'/free_gcurve_N16.csv'); ax[0].plot(trk.f,trk.g*1e4,lw=.8,color='k',label='tracker (host clock)')
    out={}
    for c,col in [('PIT','C0'),('YAW','C1'),('SUM','C2')]:
        x,g0,fs=les(c); n_end=int((1481622630-1481619300)*1024); n0=int((1481619403-9-1481619300)*1024)
        t,ph,amp,ts,ridge=les_phase(x[:n_end])
        k=(t>t[0]+20)&(t<t[-1]-20); t=t[k]; ph=ph[k]; amp=amp[k]
        ph=(ph-ph[0]); 
        if ph[-1]<0: ph=-ph
        df=gamma_curve(t,ph,16,2) if False else None
        # gamma_curve uses harmonics of ph; fine (absorbs any residual 1f,2f phase modulation)
        df=gamma_curve(t,ph,16,2); p,s,m=baseline(df); F=find_features(df,p,s,16,2)
        df.to_csv(f'{OUT}/les_gcurve_{c}_N16.csv',index=False); F.to_csv(f'{OUT}/les_features_{c}_N16.csv',index=False)
        print(f'--- LES {c}: f range {df.f.max():.4f}-{df.f.min():.4f}, baseline scatter s={s:.2e}'); print(F[['f_c','f_pk','fwhm_f','height','ratio','snr_pk','dlnf','snr_int']].round(6).to_string())
        ax[0].plot(df.f,df.g*1e4,lw=.7,color=col,label=f'LES {c} 2f line (FE clock)'); out[c]=(t,ph,amp,df)
        ax[1].plot(np.interp(t[::32],df.t,df.f),amp[::32]/np.median(amp),lw=.6,color=col,label=f'{c} 2f amplitude / median')
    ax[0].legend(fontsize=8); ax[0].set_ylabel('gamma (1e-4/s)'); ax[0].set_title('free coast: gamma(f), 16-turn fits: tracker vs LES 2f line'); ax[0].grid(alpha=.3)
    ax[1].legend(fontsize=8); ax[1].grid(alpha=.3); ax[1].set_ylabel('2f line amplitude (rel.)')
    # difference tracker - LES PIT on common f grid
    d=out['PIT'][3]; fg=np.linspace(0.45,0.95,1500)
    gt=np.interp(fg,trk.f[::-1],trk.g[::-1]); 
    for c,col in [('PIT','C0'),('YAW','C1'),('SUM','C2')]:
        d=out[c][3]; gl=np.interp(fg*(1-1.229e-3),d.f[::-1],d.g[::-1]); ax[2].plot(fg,(gl-gt)*1e4,lw=.6,color=col,label=f'LES {c} - tracker (LES f rescaled by clock rate 1.229e-3)')
        print(c,'gamma diff LES-tracker: mean %.2e std %.2e ; corr of excess %.3f'%((gl-gt).mean(),(gl-gt).std(),np.corrcoef(gl-np.median(gl),gt-np.median(gt))[0,1]))
    ax[2].legend(fontsize=8); ax[2].grid(alpha=.3); ax[2].set_xlabel('rotor f (Hz, host clock)'); ax[2].invert_xaxis(); ax[2].set_ylabel('difference (1e-4/s)')
    plt.tight_layout(); plt.savefig(OUT+'/free_gamma_les_vs_tracker.png',dpi=120)
    # clock-rate check: f at matched absolute time. align via feature: find shift & scale minimising difference of f(t)
    t,ph,amp,d=out['PIT']
    np.savez(OUT+'/les_phase_PIT.npz',t=t,ph=ph,amp=amp)
