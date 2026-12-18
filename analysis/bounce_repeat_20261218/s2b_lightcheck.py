import sys; sys.path.insert(0,'.')
from common import *
from scipy.ndimage import median_filter
import json
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,ax=plt.subplots(3,2,figsize=(14,10))
res={}
for k,n in enumerate(['1127','1128']):
    S=np.load(od(n)+"/spectra.npz"); f=S['f16']; df=f[1]
    for j,c in enumerate(['PIT','YAW','SUM']):
        P=S[c+'16']; m=(f>=30)&(f<=37)
        bgm=(((f>=30)&(f<=30.8))|((f>=36.3)&(f<=37)))
        bg=np.median(P[:,bgm],1)
        mm=(f>=33.2)&(f<=34.0)
        pk=P[:,mm].max(1); ratio=pk/bg
        # detection: amplitude A = sqrt(sum(P-bg)df) in fc16+-0.22
        A=[];
        for i in range(len(P)):
            fc=f[mm][np.argmax(P[i,mm])]; b=(f>=fc-.22)&(f<=fc+.22); A.append(max(((P[i,b]-bg[i]).sum()*df),0)**.5)
        A=np.array(A)
        # detection limit: amplitude from background noise: sqrt(bg*0.44 Hz) (1 sigma-ish, bg-level PSD integrated over band)
        lim=np.sqrt(bg*0.44)
        # control: same statistic at other 0.8 Hz windows with no known line (e.g. 40-50 Hz, windows of 0.8 Hz): max-of-window / median
        ctrl=[]
        for lo in np.arange(38,58,0.8):
            mc=(f>=lo)&(f<lo+0.8); ctrl.append(np.median(P[:,mc].max(1)/np.median(P[:,(f>=lo-3.2)&(f<lo+4)],1)))
        res[f'{n}_{c}']=dict(median_peak_over_bg=float(np.median(ratio)),min=float(ratio.min()),max=float(ratio.max()),
            median_ctrl_peak_over_bg=float(np.median(ctrl)),A_median=float(np.median(A)),A_max=float(A.max()),bg_asd_median=float(np.sqrt(np.median(bg))),
            lim_rms_median=float(np.median(lim)),ncoast_ratio_gt3=int((ratio>3).sum()))
        a=ax[j,k]
        for q,col in [(5,'gray'),(50,'C0'),(95,'gray')]: a.semilogy(f[m],np.sqrt(np.percentile(P[:,m],q,0)),color=col,lw=.8)
        a.axvline(33.6,color='r',lw=.3); a.set_title(f'{n} LES_{c}: ASD 5/50/95% over 104 coasts'); a.set_xlabel('Hz'); a.set_ylabel('counts/rtHz')
plt.tight_layout(); plt.savefig(OUT+"/lightcheck_30_37Hz.png",dpi=100)
print(pd.DataFrame(res).T.to_string()); json.dump(res,open(OUT+"/lightcheck.json",'w'),indent=1)
