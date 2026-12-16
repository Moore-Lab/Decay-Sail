import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glob, h5py, numpy as np
from scipy.signal import welch
from scipy.ndimage import median_filter
from common import *
for run in RUNS:
    for v in (2, 3, 4):
        g = glob.glob(D + RUNS[run] + '/fe/Y1_RDS-OUTS_V%d_OUT_DQ_*.h5' % v)
        if not g: print(run, 'V%d' % v, 'no file'); continue
        x = h5py.File(g[0])['data'][:].astype(float); N = 60 * 1024
        best = []; act = 0
        for i in range(len(x) // N):
            s = x[i*N:(i+1)*N]
            if s.std() < 1e-6: continue
            act += 1
            f, p = welch(s, 1024, nperseg=30*1024, noverlap=15*1024)
            r = p / median_filter(p, size=121, mode='nearest'); k = (f >= 33.0) & (f < 34.2)
            best.append(r[k].max())
        print(run, 'V%d' % v, 'minutes with signal', act, 'of', len(x)//N, 'median max ratio 33-34.2 Hz: %.1f' % (np.median(best) if best else 0), 'frac>5: %.2f' % (np.mean(np.array(best) > 5) if best else 0))
