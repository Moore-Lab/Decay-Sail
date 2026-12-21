#!/usr/bin/env python3
"""Laser effect and pair scatter per night, in torque units (µHz × f = 1e-6 Hz/s), so a 1/f effect plots flat.
Numbers copied from committed tables (M/D, not reviewed):
  0.47 Hz ungoverned nights, start-speed term: ../weekend_gov_20261219/earlier_nights_speed.csv (fstart columns)
  12-18 / 12-19 / 12-19/20: ../weekend_gov_20261219/README.md (governed: no term; ungoverned: start-speed term), speed_term.py output
  12-17/18 1 Hz: README headline, between-peaks fit (0.935-0.975 Hz), 13/13 pairs
  f = mean coast speed (pairs csv m_f_mean; weekend pairs.py f_mean; 1 Hz: the 0.935-0.975 Hz fit band)
usage: python3 speeds_fig.py OUT.png"""
import sys
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, ORANGE = '#257de0', '#f47230'
plt.rcParams.update({'font.size': 11, 'axes.edgecolor': INK2, 'axes.labelcolor': INK, 'xtick.color': INK2,
                     'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.8})
#        label,                         f,      effect, err,  sd,   pairs, governed
N = [('11-27 night',                   0.4725, 4.97, 0.77, 2.75, 52, 0),
     ('11-28 night',                   0.4723, 6.64, 0.69, 2.49, 52, 0),
     ('12-04 night',                   0.4680, 6.06, 0.77, 2.78, 52, 0),
     ('12-06 night',                   0.4684, 5.55, 0.72, 2.61, 52, 0),
     ('12-18 night, governor',         0.4529, 3.74, 1.28, 2.63, 17, 1),
     ('12-19 day',                     0.4680, 5.69, 0.87, 2.83, 43, 0),
     ('12-19/20 night, governor on',   0.4536, 6.51, 1.26, 2.82, 20, 1),
     ('12-19/20 night, governor off',  0.4682, 5.94, 1.30, 2.87, 20, 0),
     ('12-17/18 night, 1 Hz, governor', 0.955, 2.68, 0.88, 2.25, 13, 1)]
lab = [n[0] for n in N]; f = np.array([n[1] for n in N]); e = np.array([n[2] for n in N]); de = np.array([n[3] for n in N])
sd = np.array([n[4] for n in N]); y = np.arange(len(N))[::-1]
lo = f < 0.6; w = 1 / (de[lo] * f[lo]) ** 2; mean_lo = np.sum(w * e[lo] * f[lo]) / w.sum(); err_lo = w.sum() ** -0.5
print(f'0.45-0.47 Hz runs, weighted mean effect x f: {mean_lo:.3f} ± {err_lo:.3f} (1e-6 Hz/s); chi2 {np.sum(w*(e[lo]*f[lo]-mean_lo)**2):.1f}/{lo.sum()-1}')
print(f'1 Hz: {e[~lo][0]*f[~lo][0]:.3f} ± {de[~lo][0]*f[~lo][0]:.3f}; 1/f prediction at 0.955 Hz in µHz: {mean_lo/0.955:.2f} ± {err_lo/0.955:.2f}')
fig, ax = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True, gridspec_kw={'width_ratios': [1.4, 1]})
ax[0].axvspan(mean_lo - err_lo, mean_lo + err_lo, color='#dcebfb', zorder=0)
ax[0].axvline(mean_lo, color=BLUE, lw=1, zorder=1)
for i in range(len(N)):
    c = ORANGE if f[i] > 0.6 else BLUE
    ax[0].errorbar(e[i] * f[i], y[i], xerr=de[i] * f[i], fmt='o', color=c, ms=7, mec='white', lw=1.4)
    ax[1].plot(sd[i] * f[i], y[i], 'o', color=c, ms=7, mec='white')
ax[0].set_yticks(y); ax[0].set_yticklabels(lab); ax[0].grid(axis='y', visible=False); ax[1].grid(axis='y', visible=False)
ax[0].set_xlabel('laser effect × f  (10⁻⁶ Hz/s)'); ax[0].set_xlim(0, 4.2)
ax[0].text(mean_lo + 0.05, y[0] + 0.55, f'0.45–0.47 Hz mean {mean_lo:.2f} ± {err_lo:.2f}', color=BLUE, fontsize=9, va='bottom')
ax[0].set_ylim(-0.7, len(N) - 0.1)
ax[1].set_xlabel('pair scatter × f  (10⁻⁶ Hz/s)'); ax[1].set_xlim(0, 2.6)
ax[0].set_title('Laser effect in torque units: flat if it goes as 1/f', fontsize=11, loc='left', color=INK)
ax[1].set_title('Pair scatter in torque units', fontsize=11, loc='left', color=INK)
fig.tight_layout(); fig.savefig(sys.argv[1], dpi=160)
