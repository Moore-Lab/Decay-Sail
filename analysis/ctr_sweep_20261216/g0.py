import sys, numpy as np
sys.path.insert(0, '/Users/mollywatts/Desktop/VSCode/decay_sail_wt_ctr/lab_utils/charge_control')
import ctr_lockin as c
D = '/Users/mollywatts/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-16/ctr_sweep/'
F = D + 'fe/Y1_RDS-%s_1481509556_1481513857.h5'
sched = c.read_schedule(D + 'ctr_probe_sweep_20261216_155622_schedule.csv')
ref = c.read_h5(F % 'OUTS_V1_OUT_DQ'); sig = c.read_h5(F % 'LES_PIT_IN1_DQ')
print(len(sched), 'segments; edges', c.schedule_edges(sched))
d_ref, d_sig, how = c.find_offsets(sched, sig, ref)
print('ramp offset', c.ramp_offset(sched, sig, ref))
x, t0, fs = ref
for n in (2, 3, 4):
    y = c.read_h5(F % f'OUTS_V{n}_OUT_DQ')[0]; print(f'V{n} min/max', y.min(), y.max())
