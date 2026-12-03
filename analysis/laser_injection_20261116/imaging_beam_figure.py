#!/usr/bin/env python3
"""405 nm imaging beam on vs off, from existing data (Mac session, 2026-12-03). Read-only. M/D, not approved.
Panels:
 1. laser-off pair dgamma = gamma(-) - gamma(+) on three interleaved nights at the old tilt (X 0 Y 0): ND4 11-16/17 beam ON,
    ND3 11-17/18 beam off, ND2 11-18/19 beam off (night_pairs*.csv from coasts.py/night_plots.py, gamma at 0.435 Hz).
    Laser-off pairs only, so the laser itself does not enter (ND2 laser effect ~+7 uHz).
 2. mean gamma(+), gamma(-) of the same laser-off pairs per night.
 3. 11-23 tilt repeats at X +27 Y +22, one pair each, 420 s coasts, gamma at 0.465 Hz (tilt_tuning_20261123/HANDOFF.md
    table, steps 16, 19, 20 beam on; 21 beam off by the power switch).
Limits: the nights also differ in ND filter and date; old tilt; ND4 too weak to test whether the beam changes the laser effect.
usage: python3 imaging_beam_figure.py   -> plots/imaging_beam_on_off.png"""
import os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
NIGHTS = [('ND4 11-16/17\nbeam ON', 'night_pairs.csv', True), ('ND3 11-17/18\nbeam off', 'night_pairs_nd3_night.csv', False),
          ('ND2 11-18/19\nbeam off', 'night_pairs_nd2_run.csv', False)]
STEPS = [('16', 273.52, 1.82, 269.82, 0.82, True), ('19', 272.53, 2.44, 272.83, 0.56, True),
         ('20', 279.13, 0.36, 266.32, 1.56, True), ('21', 278.30, 0.89, 267.90, 0.56, False)]   # step, g+, err, g-, err, beam on
C_ON, C_OFF = '#2a8c9a', '#555b66'
sem = lambda v: v.std(ddof=1) / np.sqrt(len(v))
fig, ax = plt.subplots(1, 3, figsize=(14, 4.8), gridspec_kw=dict(width_ratios=[1.2, 1, 1]))
rng = np.random.default_rng(0); S = []
for i, (lab, f, on) in enumerate(NIGHTS):
    d = pd.read_csv(os.path.join(HERE, f)); d = d[d.laser == 'off']; c = C_ON if on else C_OFF
    S.append((lab, d.dg.mean(), sem(d.dg), d.dg.std(ddof=1), len(d), d.gp.mean(), sem(d.gp), d.gm.mean(), sem(d.gm)))
    ax[0].plot(i + rng.uniform(-0.12, 0.12, len(d)), d.dg, 'o', color=c, alpha=0.45, ms=4)
    ax[0].errorbar(i + 0.25, d.dg.mean(), sem(d.dg), fmt='D', color=c, ms=7, capsize=4, lw=1.5)
    ax[0].annotate(f'{d.dg.mean():+.1f} ± {sem(d.dg):.1f}\n({len(d)} pairs)', (i + 0.32, d.dg.mean()), fontsize=8, va='center')
    for j, (m, e, mk) in enumerate(((d.gp.mean(), sem(d.gp), 'o'), (d.gm.mean(), sem(d.gm), 's'))):
        ax[1].errorbar(i + (j - 0.5) * 0.2, m, e, fmt=mk, color=c, ms=7, capsize=4, mfc=c if j == 0 else 'white')
for a in ax[:2]:
    a.set_xticks(range(3)); a.set_xticklabels([n[0] for n in NIGHTS], fontsize=9); a.set_xlim(-0.5, 2.9); a.grid(alpha=0.3)
ax[0].axhline(0, color='0.6', lw=0.8); YL = -22
for i, (lab, f, on) in enumerate(NIGHTS):
    d = pd.read_csv(os.path.join(HERE, f)); d = d[(d.laser == 'off') & (d.dg < YL)]
    for v in d.dg: ax[0].annotate(f'{v:.0f} ↓', (i, YL + 0.3), ha='center', va='bottom', fontsize=8, color='0.3')
ax[0].set_ylim(YL, 3)
ax[0].set_ylabel('Δγ = γ(−) − γ(+), laser-off pairs (µHz)')
ax[0].set_title('± offset: present with the beam off', fontsize=10)
ax[1].set_ylabel('mean γ at 0.435 Hz, laser-off pairs (µHz)')
ax[1].set_title('γ per direction (● +, □ −)', fontsize=10)
for k, (st, gp, ep, gm, em, on) in enumerate(STEPS):
    c = C_ON if on else C_OFF
    ax[2].errorbar(k - 0.1, gp, ep, fmt='o', color=c, ms=7, capsize=4)
    ax[2].errorbar(k + 0.1, gm, em, fmt='s', color=c, mfc='white', ms=7, capsize=4)
    ax[2].plot(k, (gp + gm) / 2, '_', color=c, ms=18, mew=2.5)
ax[2].set_xticks(range(4)); ax[2].set_xticklabels([f'step {s[0]}\n{"beam ON" if s[5] else "beam off"}' for s in STEPS], fontsize=9)
mon = np.mean([(s[1] + s[3]) / 2 for s in STEPS if s[5]]); moff = (STEPS[3][1] + STEPS[3][3]) / 2
ax[2].set_title(f'11-23, current tilt, 1 pair each\nmean (bar): {mon:.1f} on vs {moff:.1f} off', fontsize=10)
ax[2].set_ylabel('γ at 0.465 Hz (µHz)'); ax[2].grid(alpha=0.3); ax[2].set_xlim(-0.5, 3.5)
fig.suptitle('405 nm imaging beam on vs off, existing data (M; different nights also differ in ND filter; one pair per step in panel 3)',
             fontsize=10)
fig.tight_layout(); out = os.path.join(HERE, 'plots', 'imaging_beam_on_off.png'); os.makedirs(os.path.dirname(out), exist_ok=True)
fig.savefig(out, dpi=110); print('->', out)
for s in S:
    print(f'{s[0].replace(chr(10), " "):24s} off-pair dg {s[1]:+.2f} +- {s[2]:.2f} (sd {s[3]:.2f}, n {s[4]}); g+ {s[5]:.1f} +- {s[6]:.1f}, g- {s[7]:.1f} +- {s[8]:.1f}')
print(f'ON - ND3: {S[0][1] - S[1][1]:+.2f} +- {np.hypot(S[0][2], S[1][2]):.2f}; ON - ND2: {S[0][1] - S[2][1]:+.2f} +- {np.hypot(S[0][2], S[2][2]):.2f}; '
      f'ND3 - ND2 (both off): {S[1][1] - S[2][1]:+.2f} +- {np.hypot(S[1][2], S[2][2]):.2f}')
print(f'11-23 mean gamma: on {mon:.2f} (steps 16/19/20), off {moff:.2f}')
