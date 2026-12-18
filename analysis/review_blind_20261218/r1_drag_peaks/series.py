import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
P=pd.read_csv(OUT+'/free_peaks_components.csv')
A={14:0.91111,15:0.85071,16:0.79847,17:0.75110,18:0.71034,19:0.67215,20:0.63885}
B={14:0.92291,15:0.86022,16:0.80707,17:0.75938,18:0.71676,19:0.67999}
Cc={14:0.90819,15:0.84677,17:0.74782,18:0.70639,19:0.66972}
rows=[]
for lab,S in [('A',A),('B',B),('C(trailing)',Cc)]:
    n=np.array(list(S)); f=np.array(list(S.values())); F=np.mean(n*f); sd=np.std(n*f,ddof=1); r=f-F/n
    # free fit 1/f=(n0+k)/F
    k=n-n[0]; c,cov=np.polyfit(k,1/f,1,cov=True); n0=c[1]/c[0]; J=np.array([-c[1]/c[0]**2,1/c[0]]); en0=np.sqrt(J@cov@J)
    print(f'series {lab}: F=mean(n f)={F:.4f} ± {sd/np.sqrt(len(n)):.4f} Hz (sd of n f {sd:.4f}); resid f-F/n mHz {np.round(r*1e3,2)} rms {np.sqrt(np.mean(r**2))*1e3:.2f}; free-offset fit: F={1/c[0]:.3f}, first n={n0:.2f}±{en0:.2f} (assigned {n[0]})')
    for ni,fi in S.items():
        q=P.iloc[(P.f-fi).abs().idxmin()]; rows.append(dict(source='free coast tracker, 8-turn fits',series=lab,n=ni,f_peak_Hz=fi,n_times_f=ni*fi,fwhm_f_Hz=q.fwhm_f,fwhm_t_s=q.fwhm_t,height_per_s=q.height,height_over_baseline=q.height/2.2e-4,snr_peak=q.snr))
for lab,n,f,sd,nc,h in [('A',14,0.91246,0.42e-3,50,4.1e-4),('B',14,0.92281,1.33e-3,24,0.73e-4),('A',13,0.98270,0.47e-3,51,1.9e-4),('B',13,0.99405,0.5e-3,8,0.75e-4)]:
    rows.append(dict(source=f'night coasts b+c, 16-turn fits, mean of {nc} coasts (std {sd*1e3:.2f} mHz)',series=lab,n=n,f_peak_Hz=f,n_times_f=n*f,height_per_s=h,height_over_baseline=h/2.1e-4))
    print('night',lab,n,f,'n*f=%.3f'%(n*f))
pd.DataFrame(rows).to_csv(OUT+'/feature_list.csv',index=False)
