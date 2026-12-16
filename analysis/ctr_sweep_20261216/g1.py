import sys, copy, numpy as np
sys.path.insert(0, '/Users/mollywatts/Desktop/VSCode/decay_sail_wt_ctr/lab_utils/charge_control')
import ctr_lockin as c
D = '/Users/mollywatts/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-16/ctr_sweep/'
F = D + 'fe/Y1_RDS-%s_1481509556_1481513857.h5'
OUT = '/Users/mollywatts/Desktop/VSCode/decay_sail/analysis/ctr_sweep_20261216/'
sched = c.read_schedule(D + 'ctr_probe_sweep_20261216_155622_schedule.csv')
ref = c.read_h5(F % 'OUTS_V1_OUT_DQ')
base = (1481509856.0, 1481513557.0)
d_ref, d_sig = 0.05, 0.05 - 0.19
for ch in ('PIT', 'YAW', 'SUM'):
    sig = c.read_h5(F % f'LES_{ch}_IN1_DQ')
    out = c.analyse(sched, sig, ref, 3.0, d_ref, d_sig, base)
    fits = c.fit_all(out)
    lines, res = c.summarise(fits)
    print(f'== {ch}'); print('\n'.join(lines + c.coherence_lines(out)))
    c.write_csv(out, OUT + f'lockin_{ch}.csv'); c.plot(out, fits, OUT + f'lockin_{ch}.png')
    for key, ft in fits.items():
        print(key, 'Q at bound' if not (5.5 < np.exp(ft['p'][1]) < 480) else 'Q ok', 'f0 %.3f' % ft['p'][0], 'baseline free/ref %.3g' % ft['free'])
    s2 = copy.deepcopy(sched)
    for r in s2: r['freq'] *= 2
    o2 = c.analyse(s2, sig, ref, 3.0, d_ref, d_sig, base)
    for key in sorted({(o['block'], o['direction']) for o in o2}):
        g = [o for o in o2 if (o['block'], o['direction']) == key]
        pk = max(g, key=lambda o: o['sig_amp'])
        print(f'  2f {key}: max sig_amp {pk["sig_amp"]:.3g} counts at 2f={pk["freq"]:.2f}; median baseline free_amp {np.nanmedian([o["free_amp"] for o in g]):.3g}; median off-bin {np.median([o["sig_noise"] for o in g]):.3g}')
