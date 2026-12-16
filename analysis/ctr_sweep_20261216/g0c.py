import sys, numpy as np
sys.path.insert(0, '/Users/mollywatts/Desktop/VSCode/decay_sail_wt_ctr/lab_utils/charge_control')
import ctr_lockin as c
D = '/Users/mollywatts/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-16/ctr_sweep/'
F = D + 'fe/Y1_RDS-%s_1481509556_1481513857.h5'
S = {k: c.read_h5(F % v) for k, v in {'ref': 'OUTS_V1_OUT_DQ', 'SUM': 'LES_SUM_IN1_DQ', 'PIT': 'LES_PIT_IN1_DQ', 'YAW': 'LES_YAW_IN1_DQ'}.items()}
def half(s, a, b, k=0.5):
    x, t0, fs = s
    i0, i1 = int((a - t0) * fs), int((b - t0) * fs); n = int(k * fs)
    y = np.convolve(x[i0:i1], np.ones(n) / n, 'same'); y[:n] = y[n]; y[-n:] = y[-n - 1]
    lo, hi = np.median(y[:int(2 * fs)]), np.median(y[-int(2 * fs):])
    noise = np.std(x[i0:i1][:int(3 * fs)] - lo)
    j = np.argmax((y - lo) / (hi - lo) > 0.5)
    return t0 + (i0 + j) / fs, abs(hi - lo) / (noise / np.sqrt(n))
res = {}
for name, (a, b) in {'gap': (1481511709 - 5, 1481511719 + 8), 'off': (1481513557 - 8, 1481513557 + 10)}.items():
    tr, _ = half(S['ref'], a, b)
    for k in ('SUM', 'PIT', 'YAW'):
        t, snr = half(S[k], a, b)
        print(f'{name} {k}: half-level {t - tr:+.2f} s after ref (step/noise-of-0.5s-mean {snr:.1f}); ref ramp at {tr:.2f}')
