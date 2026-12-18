# Reviewer R3 report (blind) - LES lines vs pair damping noise, 12-04/05 night

## 0. Prior exposure (blindness statement)
I did not open any forbidden file. But my session context contained two commit subjects (git log excerpt injected
automatically), which state earlier conclusions:
- "33.5 Hz bounce vs pair dgamma (12-04, r -0.63), 12.8 Hz search in LES (not seen)"
- "drag peaks at f = 12.8 Hz / n" (for a different night, 12-17)
So I knew beforehand that the earlier analysis reported a line near 33.5 Hz correlating with pair dgamma at r = -0.63
(sign convention and amplitude metric unknown to me). The line search below was done over all of 1-100 Hz with a rule
fixed before looking at gamma; I did not single out 33.5 Hz.

## 1. Per-coast gamma (script step1_gamma.py; outputs coast_gamma.csv, pairs_gamma.csv)
Choices, fixed before any LES work:
- Source: tracker/blob_live_gps1480449967.csv, angle_deg unwrapped, host_time. 2,652,759 frames, median dt 20.0 ms, no frame gaps.
- Window: field_off_host + 20 s to coast_end_host - 5 s (395 s, ~19750 frames, ~183 turns per coast).
- ncc cut: ncc >= 0.7 (drops nothing: night-wide min ncc is 0.799). 37 % of frames have source = "blanked"; kept (angle still filled).
- Primary fit: nonlinear least squares of the unwrapped phase to theta0 + (w0/gamma)(1 - exp(-gamma t)) (constant gamma, 3 parameters).
- Cross-check: per-turn frequency from 360-degree crossing times, straight-line fit of ln f vs t ("gamma_rev").

Results (measured, this review):
- gamma: mean 2.651e-4 1/s, coast-to-coast std 3.9e-6 1/s (104 coasts); f goes 0.493 -> 0.444 Hz in the window, mean 0.468 Hz.
  Phase-fit vs per-turn fit: r = 0.992, std of difference 5.1e-7 1/s. Tracker sign agrees with `dir` in 104/104.
- gamma is not constant inside a coast: first-half fit 2.605e-4, second-half 2.704e-4 (so gamma depends on window; all coasts use the same window).
- Pair dgamma = gamma(dir -1) - gamma(dir +1), 52 pairs (26 laser on, 26 off; laser state from laser.csv "set" rows):
  mean on +1.29e-6, mean off -4.62e-6 1/s; **laser effect (on - off) = +5.91e-6 +- 1.32e-6 1/s** (Welch standard error, 4.5 sigma).
  Per-turn method: +5.98e-6 +- 1.36e-6.
- **Pair scatter (pooled std about laser-state means) = 4.77e-6 1/s** (on 5.00e-6, off 4.52e-6) = 1.8 % of gamma
  = 2.2e-6 Hz/s at mean f = 0.468 Hz. Lag-1 autocorrelation of the pair residuals: -0.02.

## 2. LES spectra and lines (scripts step2a_edges.py [superseded by inline SWSTAT version], step2b_spectra.py, step2c_lines.py)
Clock / windows:
- Field-off in the FE clock taken from the V2/V3/V4_SWSTAT edge 48128 -> 44032 (105 edges; the 104 followed by > 300 s quiet match the 104 coasts in order).
  FE - host - (-315945999) rises smoothly 6.2 s -> 64.7 s over the night (rms 0.04 s about a straight line), so the SWSTAT edge tracks field_off_host.
  (The last V*_OUT pulse precedes the SWSTAT edge by 0.06-14 s, so the last pulse is NOT a good field-off marker.)
- LES window = SWSTAT off + 20 s to + 415 s (395 s, 404480 samples), same as the gamma window. Leak check: max |V2,V3,V4 OUT| inside all
  104 windows = 0.0 counts; V1 OUT is 0 all night. No NaN in LES.
Spectra: Welch, Hann, 50 % overlap, linear detrend; 16 s segments (0.0625 Hz bins, ~48 averages) for amplitudes, 64 s segments (0.0156 Hz) for line frequency.
Line search rule: PSD / running median (4 Hz) > 4 in the median coast and > 3 in >= 80 % of coasts, 1-100 Hz. Plots: les_median_spectra.png, les_zoom.png.
Found (same in PIT, YAW, SUM unless noted):
- Rotation harmonics k*f_rot at 0.94 (k=2, strongest), 1.4, 1.9, 2.3, 2.8 ... visible to ~12 Hz: excluded as instructed.
- **Carrier near 33.56 Hz** (per-coast peak 33.50-33.80 Hz), 160x background in PSD.
- **Sidebands of that carrier at +-2 f_rot (32.62, 34.50 Hz)**, ~20x background; weaker at +-1 f_rot (33.1, 34.0), +-3, +-4 f_rot. Smeared because f_rot drifts.
- Weak line near 67.1 Hz (2 x carrier), visible in median spectrum, below the search threshold.
- 59.94 Hz in SUM only (13x), faint in YAW.
- Nothing else narrow between 3 and 100 Hz passes the rule (looser rule ratio>2.5 on 64 s spectra adds only 7 f_rot and 11 f_rot).

**Metrics, defined before looking at gamma:**
- fc (carrier frequency): per coast and channel, find max of 16 s PSD in 33.2-34.0 Hz; fc = centroid of (PSD - bg) of the 64 s spectrum within +-0.25 Hz of that max.
  bg = median PSD over 30.0-30.8 and 36.3-37.0 Hz (16 s or 64 s spectrum respectively).
- Amplitude A = sqrt( sum (PSD16 - bg) df ) over the band, in counts rms (negative sums -> 0):
  C0 carrier: fc16 +- 0.22 Hz (fc16 = the 16 s peak bin); SBm2 / SBp2: fc16 -+ [0.72, 1.15] Hz; SBm1 / SBp1: fc16 -+ [0.28, 0.68] Hz; CL cluster: 31.0-36.2 Hz;
  H2: 2*fc16 +- 0.4 Hz with bg from 65.5-66.3 and 68.0-68.8; M60: 59.80-60.05 Hz with bg from 59.2-59.6 and 60.3-60.7 (f60 = centroid on 64 s spectrum).
- Tests planned: 8 amplitudes x 3 channels = 24 amplitude tests, + fc (3 channels) + f60 (SUM) = 4 frequency tests, + controls
  (pair difference of mean speed f_mean, start speed, LES DC means PIT/YAW/SUM, and broadband 40-100 Hz rms). Within-pair difference always (dir -1) - (dir +1).
- Statistic: Pearson and Spearman r of d(metric) vs dgamma residual (laser-state mean removed; d(metric) also has its laser-state mean removed);
  p by 20000 permutations within laser state; block check = permuting blocks of 4 consecutive pairs and circular shifts; splits by night half and laser state.

Per-coast line metrics (coast_lines.csv; ranges over 104 coasts, counts rms):
| metric | PIT | YAW | SUM |
|---|---|---|---|
| carrier fc [Hz] | 33.528-33.764 (mean 33.614, sd 0.047) | same (r = 0.993 with PIT) | same |
| C0 carrier | 1.21-6.97 (mean 4.43) | 0.91-5.32 (3.35) | 0.023-0.134 (0.085) |
| SBm2 / SBp2 (+-2 f_rot) | 0.42-2.49 (1.55) | 0.30-1.93 (1.19) | 0.007-0.045 (0.027) |
| SBm1 / SBp1 (+-1 f_rot) | 0.19-1.08 (0.52 / 0.68) | 0.15-0.84 | 0.004-0.021 |
| H2 (67.2 Hz) | 0-0.14 (0.067) | 0-0.11 | 0-0.0035 |
| M60 (59.9 Hz) | 0-0.053 (marginal) | 0-0.060 | 0.0063-0.0077 (stable, cv 4 %) |
- C0 is the same quantity in all three channels (PIT-YAW r = 0.999, PIT-SUM r = 0.9997), so "24 tests" is really ~4-5 independent quantities.
- C0 falls about 3x over the night (6.2 -> 1.8 counts); fc rises ~0.15 Hz. No difference by laser state (4.426 vs 4.426) and little by direction (4.35 vs 4.50).
- Within a coast the carrier band rms is flat on average (80 s sub-windows: 4.53, 4.56, 4.55, 4.42, 4.32 counts), but individual coasts vary (last/first 0.51-1.67, 5-95 %).

## 3. Correlations with pair dgamma residual (step3_corr.py, step4.py, step4b.py; corr_table.csv, pairs_all.csv, corr_scatter.png)
All: 52 pairs, d(metric) = (dir -1) - (dir +1), laser-state means removed from both sides.

**3a. The control is the strongest relation: pair difference of mean rotor speed.**
- d f_mean vs dgamma residual: Pearson r = -0.826, Spearman -0.79, slope -3.69e-4 +- 0.36e-4 (1/s)/Hz; permutation p = 5e-5 (20000, the floor);
  block-of-4 p = 5e-5; halves -0.80 / -0.85; laser on -0.83 / off -0.82. (d f_start: r = -0.81.)
- sd of the pair speed difference is 0.0107 Hz (2.3 % of f): coasts do not start at the same speed (f_start 0.473-0.507 Hz).
- Independent consistency: inside single coasts gamma rises as the rotor slows (first-half vs second-half fits) with slope -4.0e-4 (1/s)/Hz;
  per-coast detrended (104 coasts) slope -3.6e-4. Three estimates agree to ~10 %. So with a fixed time window, gamma depends on the speed at which it was measured.

**3b. Line amplitudes, raw (no speed adjustment).**
- Carrier C0 (PIT): r = -0.30, Spearman -0.27, slope -1.78e-6 +- 0.80e-6 (1/s)/count, single-test permutation p = 0.03.
  Halves: -0.51 (first) / -0.03 (second). Laser on -0.42 / off -0.23.
- Largest of the 24 line-amplitude tests: SBm2 (PIT) r = -0.34, p = 0.013. **Family-wise permutation p over the 24 tests = 0.14.**
  Taken alone, the raw line correlation is not significant after multiple comparisons, and it is absent in the second half of the night.
- Line frequency: d fc r = +0.24 (p = 0.09); f60 (YAW) +0.26 (p = 0.06), f60 (SUM, the only channel where the line is clean) +0.01.
- Other controls: LES DC levels |r| <= 0.11; broadband 40-100 Hz rms: PIT -0.39 (p = 0.006; but -0.03 first half, -0.76 second half, and r = +0.36 with speed
  difference; partial r after speed = -0.19, p = 0.2), YAW -0.19, SUM -0.16.

**3c. Line amplitudes after regressing out the pair speed difference (partial correlation).** This step was added after seeing 3a (the plan listed
speed only as a control), so it is post hoc with respect to the plan written in section 2; the metrics themselves were not changed.
- Carrier C0 (PIT): **partial r = -0.61**, Spearman -0.60, slope **-2.04e-6 +- 0.38e-6 (1/s) per count rms**; YAW -0.60, SUM -0.60;
  +-2 f_rot sidebands -0.52 to -0.57; cluster total -0.58; +-1 f_rot sidebands -0.19 to +0.28; H2 -0.22 to -0.36; M60 |r| <= 0.13.
- Family-wise permutation over the 24 tests: observed max |r| 0.614, null 95th/99th percentile 0.39/0.45, p = 5e-5 (floor). Block-of-4 p = 5e-5.
  Circular shifts of the pair order (51 shifts): max |r| 0.27, none reaches 0.61. Leave-one-pair-out r stays in -0.58...-0.66.
- Splits: first half -0.73, second half -0.45; laser on -0.66, off -0.61; order "+-" -0.70, "-+" -0.56. Same sign everywhere.
- d C0 is uncorrelated with the speed difference (r = -0.05), which is why the speed term hides it in the raw data (speed carries 68 % of the variance).
- Line frequency: partial r(d fc) = +0.41 (p = 0.002), but d fc and d C0 are correlated (r = -0.59), and after C0 the fc partial is +0.07. Frequency adds nothing beyond amplitude.
- With the per-turn gamma instead of the phase-fit gamma: speed r = -0.85, C0 raw -0.29, partial -0.64.
- Sign: the coast with the larger 33.6 Hz amplitude has the smaller gamma.
- Sub-window check (carrier band rms in five 80 s sub-windows, PIT): partial r = -0.23, -0.40, -0.57, -0.47, -0.23. Whole-window amplitude does better than any sub-window.

## 4. Regressing out (step4.py)
| regressors | pair scatter [1e-6 1/s] (dof-corrected) | laser effect on-off [1e-6 1/s] |
|---|---|---|
| none | 4.77 | 5.91 +- 1.32 |
| carrier C0 only | 4.59 (-4 %) | 5.95 +- 1.27 |
| SBm2 only (largest raw line) | 4.54 (-5 %) | 6.07 +- 1.26 |
| speed difference only | 2.71 (-43 %) | 5.84 +- 0.75 |
| speed + C0 | 2.16 (-55 %) | 5.87 +- 0.60 |
| speed + SBm2 | 2.27 | 5.99 +- 0.63 |
- The laser effect moves by < 0.2e-6 (0.15 of the original error) under every regression: neither the speed difference nor C0 differs by laser state
  (on-off of d f_mean: -0.07 sigma; of d C0: +0.08 sigma). Its error bar halves (4.5 sigma -> ~9.8 sigma with speed + C0). Coefficients were fitted on the same
  52 pairs (in-sample); no held-out test was done.
- 2.16e-6 1/s = 1.0e-6 Hz/s at mean f.
- Per-coast (unpaired, 104 coasts) correlation with gamma: f_mean r = -0.58 raw, -0.72 after removing a cubic trend in coast index plus dir and laser means;
  C0 r = -0.52 raw (dominated by the common drift over the night: C0 falls 3x, gamma drifts), -0.31 detrended; fc +0.45 raw, +0.21 detrended.

## 5. Checks, skipped items, assumptions
Run: two gamma estimators (r = 0.992); tracker sign vs dir (104/104); drive-leak check (0 counts in all windows, V1 = 0 all night); clock offset
smoothness (rms 0.04 s); NaN check; permutation within laser state, block-of-4 permutation, circular shift, leave-one-out, splits by half / laser / order;
family-wise max-statistic over 24 tests; placebo bands (broadband 40-100 Hz, 60 Hz line, LES DC) which do not show the partial correlation; within-coast vs
between-coast gamma(f) slope agreement.
Not claimed by the brief but run: speed-adjusted (partial) analysis; within-coast time dependence of the line.
Skipped: no check of the tracker against video; "blanked" tracker frames (37 %) were used as-is, not compared with raw-only fits; no per-coast gamma
uncertainty from bootstrap (the two estimators differ by 5e-7 rms, 10 % of the pair scatter); absolute FE-host alignment is only known to ~1 s (SWSTAT at
16 Hz plus unknown EPICS latency), which is negligible for 395 s windows; rotation harmonics below 12 Hz were excluded and never tested; PD channel not used;
LES counts not calibrated to displacement; no out-of-sample validation of the regression; DECISIONS.md / calibration_history.md not consulted because no
calibration constant enters (everything is in tracker seconds/degrees and raw LES counts).
Assumptions: host_time of the tracker is uniform enough (median dt 20.0 ms, max gap 35 ms); constant gamma within the window for the primary fit (false at
the 4 % level, same window for all coasts); laser state per pair from laser.csv "set" rows; pairs treated as exchangeable within laser state for the permutation.
I do not assign a cause to the 33.6 Hz line or to either correlation.

## Must-fix / suggestions (relative to what I could see of the earlier claim, i.e. only the commit subject "33.5 Hz bounce vs pair dgamma, r -0.63")
- Must-fix candidate (cannot confirm without reading the earlier work): r = -0.63 is reproduced only AFTER the pair speed difference is removed
  (mine: -0.61 phase-fit gamma, -0.64 per-turn gamma). With plain fixed-window gamma the same line gives r = -0.30, family-wise p = 0.14. If the earlier
  write-up quotes -0.63 without saying gamma was speed-corrected, or attributes most of the pair scatter to the line, that is wrong: the speed difference
  explains 68 % of the pair variance, the line a further ~12 % of the original variance (36 % of what is left).
- Suggestion: state the scatter budget as 4.77 -> 2.71 (speed) -> 2.16 (speed + line) e-6 1/s, and validate the coefficients on another night.

Verdict: AGREE (conditionally) - a 33.6 Hz LES line amplitude does track pair dgamma at r ~ -0.6, but only once the larger speed-difference term
(r = -0.83) is removed; raw, it is r = -0.30 and not significant family-wise.
