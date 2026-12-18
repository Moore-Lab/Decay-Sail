import sys; sys.path.insert(0,'.')
from common import *
from scipy.ndimage import median_filter
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
S=np.load(OUT+"/spectra.npz"); f=S['f16']; df=f[1]
fig,ax=plt.subplots(3,1,figsize=(16,11),sharex=True)
cands={}
for k,c in enumerate(['PIT','YAW','SUM']):
    P=S[c+'16']; bg=median_filter(P,size=(1,65),mode='nearest'); R=P/bg
    med=np.median(R,0); frac=(R>3).mean(0)
    m=(f>=1)&(f<=100)&(med>4)&(frac>=0.8)
    idx=np.where(m)[0]; groups=np.split(idx,np.where(np.diff(idx)>4)[0]+1) if len(idx) else []
    out=[]
    for g in groups:
        j=g[np.argmax(med[g])]; out.append((round(f[j],3),round(f[g[0]],3),round(f[g[-1]],3),round(med[j],1),round(frac[j],2),round(np.sqrt(np.median(P[:,j])*df),4)))
    cands[c]=out
    print(c); print(pd.DataFrame(out,columns=['f_peak','f_lo','f_hi','med_ratio','frac>3','amp_bin_rms']).to_string())
    ax[k].loglog(f[1:],np.sqrt(np.median(P,0))[1:],lw=.7,label='median over 104 coasts'); ax[k].loglog(f[1:],np.sqrt(np.percentile(P,5,0))[1:],lw=.4,color='gray'); ax[k].loglog(f[1:],np.sqrt(np.percentile(P,95,0))[1:],lw=.4,color='gray',label='5-95 %')
    for o in out: ax[k].axvline(o[0],color='r',lw=.4,alpha=.6)
    ax[k].set_ylabel(f'LES_{c} ASD [counts/rtHz]'); ax[k].set_xlim(0.3,130); ax[k].legend(); ax[k].grid(alpha=.3,which='both')
ax[2].set_xlabel('frequency [Hz]'); ax[0].set_title('LES spectra during free coasts (Welch 16 s Hann, 395 s window); red = candidate lines')
plt.tight_layout(); plt.savefig(OUT+"/les_median_spectra.png",dpi=110)
import json; json.dump(cands,open(OUT+"/line_candidates.json",'w'))
