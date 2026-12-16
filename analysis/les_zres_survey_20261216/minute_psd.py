# per-minute PSD (3 x 30 s Hann, 50% overlap) 1-250 Hz, all runs and channels
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sys, h5py, numpy as np
from scipy.signal import welch
from common import *
fs = 1024; N = 60 * fs
for run in RUNS:
    for ch in CH:
        f = h5py.File(path(run, ch)); x = f['data'][:]; g0 = f.attrs['gps_start']
        nm = len(x) // N
        P = []
        for i in range(nm):
            fr, p = welch(x[i*N:(i+1)*N].astype(float), fs, nperseg=30*fs, noverlap=15*fs, detrend='linear')
            m = (fr >= 1) & (fr <= 250); P.append(p[m].astype(np.float32))
        np.savez(S + 'psd_%s_%s.npz' % (run, ch), f=fr[m], P=np.array(P), t=g0 + 60 * np.arange(nm) + 30, fs=fs)
        print(run, ch, nm, flush=True)
