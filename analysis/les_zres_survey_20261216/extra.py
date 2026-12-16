import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.signal import find_peaks
from lines import occupancy
print('2nd harmonic window 66.0-68.2 and others')
for run in ['1203', '1204']:
    for ch in ['LES_PIT', 'LES_YAW', 'LES_SUM']:
        f, t, P, R, rot, rest = occupancy(run, ch)
        for sn, m in (('rest', rest), ('rot', rot)):
            k = (f >= 66.0) & (f < 68.2); rm = R[m][:, k].max(1)
            print(run, ch, sn, '67Hz: occ %.2f median peak f %.2f ratio %.1f' % ((rm > 5).mean(), np.median(f[k][R[m][:, k].argmax(1)]), np.median(rm)))
for run, ch, sn in [('1204', 'LES_PIT', 'rot'), ('1204', 'LES_PIT', 'rest'), ('1203', 'LES_PIT', 'rest'), ('1203', 'LES_PIT', 'rot')]:
    f, t, P, R, rot, rest = occupancy(run, ch); m = rot if sn == 'rot' else rest
    p = np.median(P[m], 0); k = f < 12; pk, _ = find_peaks(np.sqrt(p[k]), prominence=0.15 * np.sqrt(p[k]).max() * 0.1)
    print(run, ch, sn, 'low-f ASD peaks Hz:', ' '.join('%.2f' % x for x in f[k][pk][:14]))
