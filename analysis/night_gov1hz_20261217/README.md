# Governor nights 12-17/18: 1 Hz laser pairs (first look)

Labels: M measured, D derived. **Not reviewed; interpretations not approved.**

Data (M): Dropbox `spinup/2026-12-17/laser/night_gov1hz_b` (27 coasts, stopped 04:05 by a false watchdog kill) and
`night_gov1hz_c` (28 coasts, pairs 15-28 of the plan); tracker `night_gov1hz/tracker/blob_live_gps1481603720.csv`.
Command: `coast_series.py` cgov 5d68abf, `--gov-to 1.0 --coast 420 --order alt --laser-pattern off,on,on,off` (c: `on,off,off,on`).

Scripts: `coast_gamma.py LASER_DIR coasts.csv` (per-coast γ = −d ln f/dt over the coast, also with the first 60/120/180 s
skipped). `../coast_length_20261130/readout_fixed_f.py` with `F_E=0.95` (method B per run).

## Results (M/D)
- c-O20: governor short of 1 Hz (0.28 Hz) after a 371 s reversal; excluded (f_mean 0.23 Hz). Pair 10 of c lost.
- c-O17 (−, laser on): γ 192 µHz vs ~225 for the rest. Turn rate dips 0.996 → 0.973 Hz in the first 40 s and recovers to
  0.988; tracker clean (no frame gaps, ncc ≥ 0.79). Excluded below; cause not known.
- 53 coasts at f_mean 0.94-0.96 Hz: γ 223.9 µHz, per-coast sd 3.0 µHz (2.9e-6 Hz/s in torque units, × f).
  12-04 at 0.47 Hz: per-coast sd ~4.2 µHz = 2.0e-6 Hz/s.
- Pair readout (Δγ = γ(−) − γ(+), whole-coast fits, no slope correction; f_mean nearly constant): pairs on/off 12/13,
  Δγ off +0.93, on +2.97, laser effect +2.0 ± 1.6 µHz (expected from 12-06: 5.31 × 0.485/0.95 = 2.7 µHz); with c-O17 kept
  −0.28 ± 2.78. Whole-coast γ depends on start speed (r = −0.47). **Headline (Molly 12-18): fits between the drag peaks,
  0.935-0.975 Hz, each coast's last pass through the band, 13/13 pairs: +2.68 ± 0.88 µHz, pair scatter 2.25 µHz = 2.1e-6 Hz/s**
  (`notes.py`). The last-pass rule keeps c-O17's early dip out; every in-band turn gives +1.86 ± 1.09 (scatter 2.77), dropping c-O17's
  pair +2.52 ± 0.89. Rule chosen after seeing c-O17 (lowest scatter; Molly 12-18). Reviewer: +2.63 ± 0.87 (`../review_blind_20261218/README.md`).
  Whole-coast pair scatter 4.0 µHz = 3.8e-6 Hz/s, vs 1.21e-6 Hz/s on 12-06 (2.50 µHz × 0.485, speed-corrected): 3.2× worse
  in torque units; between the peaks 1.7×.
- Per-coast residual of ln f about a straight line (after 120 s): rms 1.5e-3 (~1.4 mHz), the same rate wander seen on the
  12-17 free coast above ~0.65 Hz. Fits that avoid the drag peaks below cut the pair scatter 2-3×; the remaining 2.2 µHz is not
  explained (D, `../review_blind_20261218/README.md`).
- γ rises when the early part of the coast is skipped (mean 222 → 226 → 233 µHz for 60/120/180 s skips); the n = 14 drag peak
  near the end of each coast would weigh more in a shorter fit (D, not tested; not re-derived).
- Method B with a fitted night slope is unstable here (f spread 0.02 Hz; slope −185 (b) to −953 µHz/Hz (b+c)); not used.

- **Drag peaks at f ≈ 12.77 Hz / n** (M/D, `notes.py` figure 4; re-derived independently, `../review_blind_20261218/README.md`): free coast n = 14-19 clear,
  n = 20 marginal, none below 0.63 Hz (n ≥ 21). Each is a doublet: main series n·f = 12.771 ± 0.004 (blind fit; this pipeline 12.76-12.78
  with 5-turn smoothing, 12.79-12.81 with 15-turn), second series 12.91-12.93 (larger at n = 16). Local γ 1.2-2.9× the nearby median
  (15-turn), up to 4.3× (5-turn). Night coasts: n = 14 at 0.912 Hz, n = 13 at 0.983 Hz, both at the same speed to 0.4-0.6 mHz while
  the start speed varies 4.8 mHz. Between them (0.935-0.975 Hz) γ is 210 µHz. Also in the LES-derived rate (not a tracker artefact).
  Mode not identified (A: a ~12.8 Hz mode driven by the n-th rotation harmonic).
- Notes with figures: `notes_20261218.html` (from `notes.py`, template `template.html`).

## Across speeds (2026-12-21, `speeds_fig.py OUT.png`; D, not reviewed)
- Laser effect × f (10⁻⁶ Hz/s), 0.45-0.47 Hz runs (11-27, 11-28, 12-04, 12-06 start-speed term; 12-18 governed, 12-19 day,
  12-19/20 on/off from `../weekend_gov_20261219/README.md`): weighted mean 2.69 ± 0.14, χ² 6.2/7. 1 Hz: 2.56 ± 0.84. A 1/f effect
  predicts +2.81 ± 0.15 µHz at 0.955 Hz. Against a speed-independent +5.75 ± 0.31 µHz: 3.3σ (headline fit), 2.3σ (whole-coast +2.0 ± 1.6).
- Pair scatter × f: 2.15 at 1 Hz vs 1.18-1.35 at 0.47 Hz.
- All nine runs: laser setpoint 1000 counts (`laser.csv`); ND2 in the Nov-Dec run names, the weekend filter not recorded in the names.
  The PD value logged at each switch does not check the power (read at the switching moment; PD wander unexplained).
- Notes page: `../notes_20261221/build_pages.py` (private claude.ai page "Laser night at 1 Hz").

## Not done
Identify the ~12.8 Hz mode (LES/PD spectra during a crossing); c-O17's early dip; per-direction gamma from the LES; PD-scaled laser effect.
