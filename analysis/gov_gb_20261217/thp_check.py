# Clock-free check (worker2 host clock only): block's predicted angle THP (M rows, caget every 0.25 s) minus the
# tracker angle interpolated at the same host time. With outputs off: THP - theta ~ omega * (LEAD - unseen delay).
import sys, glob, numpy as np
d = sys.argv[1]; L = open(glob.glob(f'{d}/govern_*.csv')[0]).read().splitlines()
M = np.array([[float(x) for x in l.split(',')[1:4]] for l in L if l.startswith('M,')])        # host_t, THP, FMEAN
hdr = [l for l in L if l.startswith('host_t')][0].split(',')
R = [l.split(',') for l in L if l[:1].isdigit()]
ft = np.array([float(r[hdr.index('frame_t')]) for r in R]); an = np.array([float(r[hdr.index('angle')]) for r in R])
nc = np.array([float(r[hdr.index('ncc')]) for r in R]); k = nc >= 0.8; ft, an = ft[k], np.unwrap(np.radians(an[k]))
m = (M[:, 2] > 0.4) & (M[:, 0] > ft[0]) & (M[:, 0] < ft[-1])
th = np.degrees(np.interp(M[m, 0], ft, an)); w = np.degrees(np.gradient(an) / np.gradient(ft)); wm = np.interp(M[m, 0], ft, w)
dd = (M[m, 1] - th + 180) % 360 - 180
print(f'{m.sum()} samples: THP - tracker angle median {np.median(dd):+.2f} deg (IQR {np.percentile(dd,25):+.1f}..{np.percentile(dd,75):+.1f}); '
      f'as time: {np.median(dd / wm) * 1e3:+.0f} ms (omega median {np.median(wm):.0f} deg/s)')
