# occupancy of narrow lines: fraction of minutes with PSD > thr x running median, per state
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.ndimage import median_filter
from common import *
def state(run, t):
    rows, off = series(run)
    s = np.array([float(r['spin_start_host']) - off for r in rows]); e = np.array([float(r['coast_end_host']) - off for r in rows])
    rot = np.zeros(len(t), bool)
    for a, b in zip(s, e): rot |= (t + 30 > a - 30) & (t - 30 < b + 30)
    rest = ((t + 30 < s.min() - 60) | (t - 30 > e.max() + 60))
    return rot, rest
def ratio(P):
    return P / median_filter(P, size=(1, 121), mode='nearest')
def occupancy(run, ch, thr=8):
    z = np.load(S + 'psd_%s_%s.npz' % (run, ch)); f, P, t = z['f'], z['P'], z['t']
    R = ratio(P); rot, rest = state(run, t)
    return f, t, P, R, rot, rest
if __name__ == '__main__':
    import sys
    for run in RUNS:
        for ch in CH:
            try: f, t, P, R, rot, rest = occupancy(run, ch)
            except Exception as ex: print(run, ch, ex); continue
            print(run, ch, 'minutes', len(t), 'rot', rot.sum(), 'rest', rest.sum())
            for name, m in (('rest', rest), ('rot', rot)):
                if m.sum() == 0: continue
                occ = (R[m] > 5).mean(0)
                idx = [i for i in np.argsort(-occ)[:400] if occ[i] > 0.3]
                # merge neighbours
                out = []
                for i in sorted(idx):
                    if out and f[i] - out[-1][-1][0] < 0.3: out[-1].append((f[i], occ[i]))
                    else: out.append([(f[i], occ[i])])
                print('  ', name, m.sum(), ' '.join('%.2f(%.2f)' % (np.mean([a for a, _ in g]), max(b for _, b in g)) for g in out)[:900])
