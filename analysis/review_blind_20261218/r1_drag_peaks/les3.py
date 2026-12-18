import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
from les1 import les
import scipy.signal as ss, scipy.ndimage as nd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fs=1024; n_end=int((1481622630-1481619300)*fs)
Z=np.load(OUT+'/les_phase_PIT.npz'); tph,ph=Z['t'],Z['ph']   # 32 Hz, rotor turns, t from file start
frot=np.gradient(ph,tph)
fig,ax=plt.subplots(3,2,figsize=(15,12))
rows=[]
for i,c in enumerate(['PIT','YAW','SUM']):
    x=les(c)[0][:n_end]
    # (a) fixed lines: median-over-time spectrogram, 64 s segments
    f,ts,S=ss.spectrogram(x-x.mean(),fs=fs,nperseg=fs*64,noverlap=fs*32,window='hann')
    med=np.median(S,axis=1); mean=S.mean(axis=1)
    bg=nd.median_filter(med,size=257)   # ±2 Hz running median
    ratio=med/bg
    m=(f>2)&(f<500)
    pk,_=ss.find_peaks(np.where(m,ratio,0),height=4,distance=8)
    print(f'--- {c}: fixed-line candidates (median PSD over {S.shape[1]} segs of 64 s, df={f[1]:.4f} Hz) ratio to ±2 Hz running median >4:')
    for j in pk[np.argsort(-ratio[pk])][:25]:
        # persistence: fraction of segments in which this bin is > 3x bg
        print('   f=%.3f Hz ratio %.1f  amp_rms %.3g cts  persist %.2f'%(f[j],ratio[j],np.sqrt(med[j]*1.5*f[1]),np.mean(S[j]>3*bg[j])))
        rows.append(dict(ch=c,f=f[j],ratio=ratio[j],amp_rms=np.sqrt(med[j]*1.5*f[1])))
    for lo,hi in [(12.4,13.3)]:
        k=(f>lo)&(f<hi); print('   band %.1f-%.1f: max med/bg ratio %.2f at %.3f Hz ; 95th pct of ratio 2-100 Hz: %.2f; bg ASD there %.3g cts/rtHz'%(lo,hi,ratio[k].max(),f[k][np.argmax(ratio[k])],np.percentile(ratio[(f>2)&(f<100)],95),np.sqrt(bg[k].mean())))
    a=ax[i,0]; k=(f>1)&(f<60); a.semilogy(f[k],np.sqrt(med[k]),lw=.5,label='median over time'); a.semilogy(f[k],np.sqrt(mean[k]),lw=.4,alpha=.5,label='mean'); a.axvspan(12.7,12.95,color='r',alpha=.15); a.set_title(f'{c} ASD, free coast, 64 s segs'); a.legend(fontsize=7); a.set_xlabel('Hz (FE clock)')
    # (b) rotation harmonic amplitudes vs time
    xd=x; t1024=np.arange(len(x))/fs; phi=np.interp(t1024,tph,ph,left=np.nan,right=np.nan)
    W=8*fs; nb=len(x)//W; tb=(np.arange(nb)+0.5)*8.0; fb=np.interp(tb,tph,frot)
    a=ax[i,1]
    for n in range(8,27):
        z=(x-x.mean())*np.exp(-2j*np.pi*n*phi); A=2*np.abs(np.nanmean(z[:nb*W].reshape(nb,W),axis=1))
        good=np.isfinite(A)&(fb<0.975)
        nu=n*fb
        a.semilogy(nu[good],A[good],lw=.5,label=str(n) if n%3==0 else None)
        for F0 in [12.755,12.895]:
            near=good&(np.abs(nu-F0)<0.08); far=good&(np.abs(nu-F0)>0.3)&(np.abs(nu-F0)<1.0)
            if near.sum()>2 and far.sum()>5: rows.append(dict(ch=c,n=n,F0=F0,A_near=np.median(A[near]),A_far=np.median(A[far]),enh=np.median(A[near])/np.median(A[far]),max_near=A[near].max()))
    a.axvline(12.755,color='r',lw=.5); a.axvline(12.895,color='r',lw=.5,ls='--'); a.set_xlim(8,18); a.set_title(f'{c}: amplitude of rotation harmonic n vs n*f_rot (8 s bins)'); a.legend(fontsize=6,ncol=3); a.set_xlabel('n*f (Hz, FE clock)')
plt.tight_layout(); plt.savefig(OUT+'/les_lines_and_harmonics.png',dpi=110)
D=pd.DataFrame(rows); D.to_csv(OUT+'/les_lines_harmonics.csv',index=False)
E=D.dropna(subset=['n']); print(E.pivot_table(index=['n'],columns=['ch','F0'],values='enh').round(2).to_string())
