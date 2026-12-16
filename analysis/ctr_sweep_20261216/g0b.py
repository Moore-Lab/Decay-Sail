import sys, numpy as np
sys.path.insert(0, '/Users/mollywatts/Desktop/VSCode/decay_sail_wt_ctr/lab_utils/charge_control')
import ctr_lockin as c
D = '/Users/mollywatts/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-16/ctr_sweep/'
F = D + 'fe/Y1_RDS-%s_1481509556_1481513857.h5'
chs = {'ref': 'OUTS_V1_OUT_DQ', 'PIT': 'LES_PIT_IN1_DQ', 'YAW': 'LES_YAW_IN1_DQ', 'SUM': 'LES_SUM_IN1_DQ'}
S = {k: c.read_h5(F % v) for k, v in chs.items()}
for name, (a, b) in {'on': (1481509856 - 15, 1481509856 + 25), 'gap': (1481511709 - 6, 1481511719 + 10), 'off': (1481513557 - 15, 1481513557 + 25)}.items():
    print(name)
    for k, (x, t0, fs) in S.items():
        ts = np.arange(a, b, 1.0)
        m = [np.mean(x[int((t - t0) * fs):int((t + 1 - t0) * fs)]) for t in ts]
        print(' ', k, ' '.join(f'{v:.0f}' if k == 'ref' else f'{v:.2f}' for v in m))
