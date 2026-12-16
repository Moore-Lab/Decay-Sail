import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import sys
sys.path.insert(0, '/Users/mollywatts/Desktop/VSCode/decay_sail_wt_ctr/lab_utils/charge_control')
import ctr_lockin as c
D = '/Users/mollywatts/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-16/ctr_sweep/'
F = D + 'fe/Y1_RDS-%s_1481509556_1481513857.h5'
ref = c.read_h5(F % 'OUTS_V1_OUT_DQ'); sm = c.read_h5(F % 'LES_SUM_IN1_DQ')
sched = c.read_schedule(D + 'ctr_probe_sweep_20261216_155622_schedule.csv')
fig, ax = plt.subplots(2, 3, figsize=(13, 6))
def norm(s, a, b, k=0.25):
    x, t0, fs = s; i0, i1 = int((a - t0) * fs), int((b - t0) * fs); n = int(k * fs)
    y = np.convolve(x[i0:i1], np.ones(n) / n, 'same'); lo, hi = np.median(y[:2 * int(fs)]), np.median(y[-2 * int(fs):])
    return t0 + np.arange(i0, i1) / fs, (y - lo) / (hi - lo)
for j, (name, e, w) in enumerate([('AC on 1481509879', 1481509879, 8), ('silent gap start/end', 1481511709, 14), ('AC off 1481513549', 1481513549, 8)]):
    x, t0, fs = ref
    for kk, (a, b) in enumerate([(e - 6, e + w)]):
        i0, i1 = int((a - t0) * fs), int((b - t0) * fs); t = t0 + np.arange(i0, i1) / fs
        ax[0, j].plot(t - e, x[i0:i1] - np.mean(x[i0:i1]), lw=.5); ax[0, j].set_title(name + ' : V1_OUT_DQ (mean removed)', fontsize=8)
        ax[0, j].axvline(0, color='k', ls=':')
for j, e in enumerate([1481511710.5, 1481513555.6]):
    t, y = norm(ref, e - 8, e + 10); ax[1, j].plot(t - e, y, label='V1_OUT_DQ')
    t, y = norm(sm, e - 8, e + 10); ax[1, j].plot(t - e, y, label='LES_SUM'); ax[1, j].legend(fontsize=8)
    ax[1, j].set_title(['V_dc ramp 1200->4000', 'output_off ramp 4000->0'][j] + ' (normalised, 0.25 s mean)', fontsize=8); ax[1, j].set_xlabel('s from ref half-level')
ax[1, 2].axis('off')
fig.tight_layout(); fig.savefig('edge_alignment.png', dpi=110)
