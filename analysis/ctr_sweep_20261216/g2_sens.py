import sys, numpy as np
sys.path.insert(0, '/Users/mollywatts/Desktop/VSCode/decay_sail_wt_ctr/lab_utils/charge_control')
import ctr_lockin as c
D = '/Users/mollywatts/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-16/ctr_sweep/'
F = D + 'fe/Y1_RDS-%s_1481509556_1481513857.h5'
sched = c.read_schedule(D + 'ctr_probe_sweep_20261216_155622_schedule.csv')
ref = c.read_h5(F % 'OUTS_V1_OUT_DQ'); sig = c.read_h5(F % 'LES_PIT_IN1_DQ')
base = (1481509856.0, 1481513557.0)
for delta in (-0.5, -0.19, 0.1, 3.7):
    out = c.analyse(sched, sig, ref, 3.0, 0.05, 0.05 + delta, base)
    lines, res = c.summarise(c.fit_all(out))
    print('delta', delta, {d: (round(r['dphi']), round(r['dphi_sd'])) for d, r in res.items()})
