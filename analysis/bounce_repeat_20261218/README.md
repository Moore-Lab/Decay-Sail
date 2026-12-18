# Does the 33.5 Hz LES line track pair dgamma on 11-27 and 11-28? (W2 repeat of the 12-04 test)

**Result: the test could not be run. No ~33-34 Hz LES line is present on either night. (measured)** Per the brief, I stopped after
the light check (task 1). Task 2 (gamma, speed, laser effect) was computed because it needs no line; tasks 3-5 (line metrics,
line correlations, budget with line) were NOT run, since there is nothing to measure. Not reviewed.

## 1. LES light check (30-37 Hz) - measured
Windows: field-off edge from `OUTS_V2/3/4_SWSTAT` (48128 -> 44032), +20 s to +415 s (395 s, 404480 samples), same as R3. Welch, Hann, 16 s segments (0.0625 Hz bins, ~48 averages).
Drive leak check: max |V1..V4 OUT| inside all 104 windows = 0.0 counts on both nights. 105 SWSTAT edges per channel; 104 matched to the logged `fe_gps_field_off` (offsets 0.1-1.5 s, no duplicates);
FE-host offset linear in time, rms 0.035 s both nights. LES has no NaN. LES_SUM is 2.22 counts (11-27) and 2.25 (11-28) mean.

Per channel, 104 coasts per night (`lightcheck.json`, `lightcheck_30_37Hz.png`, `stack_limit.csv`):
| night | ch | background ASD [counts/rtHz] | median over coasts of (max PSD in 33.2-34.0 Hz)/(bg PSD) | same ratio in no-line control windows 38-58 Hz | coasts with ratio > 3 | stacked 5-sigma line limit [counts rms] |
|---|---|---|---|---|---|---|
| 11-27 | PIT | 0.197 | 1.24 | 1.24 | 0/104 | 0.017 |
| 11-27 | YAW | 0.201 | 1.22 | 1.24 | 0/104 | 0.017 |
| 11-27 | SUM | 0.0057 | 1.25 | 1.24 | 0/104 | 0.00045 |
| 11-28 | PIT | 0.198 | 1.23 | 1.25 | 0/104 | 0.017 |
| 11-28 | YAW | 0.197 | 1.26 | 1.24 | 0/104 | 0.016 |
| 11-28 | SUM | 0.0057 | 1.23 | 1.24 | 0/104 | 0.00046 |

- The 33.2-34.0 Hz peak-over-background is the same as in line-free windows (it is just the max of ~13 noise bins). Maximum single coast: 1.83.
- Stacked (mean over 104 coasts of PSD/bg): max in 33-34.2 Hz is 1.01-1.04 against a bin-to-bin sd of 0.014-0.016 outside it, i.e. at most ~2-3 sigma, no line. The 5-sigma limit uses ENBW 1.5 bins (derived, approximate).
- For comparison, the 12-04 line (R3 REPORT, measured there): carrier C0 in PIT 1.2-7.0 counts rms (mean 4.4), SUM 0.023-0.134 (mean 0.085), 160x background in PSD. Here the limit is ~70x below the weakest 12-04 PIT coast and ~50x below the weakest SUM coast. A line of 12-04 strength would be unmissable.
- The only narrow line in the 30-37 Hz band is at 32.0 Hz in LES_SUM (peak ASD ~7.4e-3 vs 5.7e-3 background, both nights, same in all coasts; not in PIT/YAW). It is not at 33.6 Hz and is not rotor-related by position; I did not investigate it.
- Not checked: 12-04 LES_SUM level (brief: not checked), and whether the line exists elsewhere in frequency on these nights (1-100 Hz search not run; the brief asked only for 30-37 Hz). The 12-17/18 comparison (SUM 9-26 counts) vs 1.5-3.2 here is consistent with a much weaker or absent beam signal; I report it as an observation, not a cause.

## 2. Per-coast gamma, pair dgamma, laser effect, speed term - measured (R3 window and fit)
Method as R3 `step1_gamma.py`: tracker `blob_live_*.csv`, window field_off_host +20 s to coast_end_host -5 s (395 s, 19750 frames), phase fit theta0 + (w0/gamma)(1-exp(-gamma t)); ncc >= 0.7 (night-wide min 0.794/0.799, nothing dropped);
cross-check per-turn fit (gamma vs gamma_rev r = 0.998). Tracker sign agrees with `dir` in 104/104 on both nights. 52 pairs per night (26 on, 26 off), dgamma = gamma(dir -1) - gamma(dir +1).
11-27: all pairs ordered (+1, -1); 11-28: 26 pairs +- and 26 pairs -+. (11-27 `series.csv` has no pair column; pairs taken from `laser.csv` set rows.) Files: `1127/`, `1128/` (`coast_gamma.csv`, `pairs.csv`, `edges.csv`).

| quantity | 12-04 (R3) | 11-27 | 11-28 |
|---|---|---|---|
| mean gamma [1e-4 1/s] / mean f [Hz] | 2.651 / 0.468 | 2.704 / 0.473 | 2.712 / 0.472 |
| coast-to-coast sd of gamma [1e-6 1/s] | 3.9 | 4.2 | 4.1 |
| laser effect on-off [1e-6 1/s] | +5.91 +- 1.32 | +5.99 +- 1.58 | +7.17 +- 1.36 |
| pair scatter, raw (pooled about laser-state means) [1e-6 1/s] | 4.77 | 5.70 | 4.89 |
| speed-difference term: Pearson r (dfmean vs dgamma, laser means removed) | -0.826 | -0.888 | -0.870 |
| permutation p (20000, within laser state) | 5e-5 | 5e-5 | 5e-5 |
| slope [1e-4 (1/s)/Hz] | -3.69 | -4.57 | -3.77 |
| r by night half (1st/2nd) | -0.80/-0.85 | -0.75/-0.94 | -0.91/-0.85 |
| r laser on / off | -0.83/-0.82 | -0.92/-0.85 | -0.88/-0.86 |
| scatter after speed (dof-corrected) [1e-6 1/s] | 2.71 | 2.64 | 2.43 |
| laser effect after speed (regressor laser-demeaned) | 5.84 +- 0.75 | 5.99 (unchanged by construction; error ~0.73) | 7.17 (error ~0.68) |
| laser effect after speed (regressor not laser-demeaned) | 5.84 +- 0.75 (as R3) | 4.69 +- 0.73 | 6.36 +- 0.68 |
| sd of pair speed difference [Hz] | 0.0107 | 0.0111 | 0.0112 |
| laser on-off of dfmean [sigma] | -0.07 | -0.93 | -0.68 |
| speed + line scatter | 2.16 | not run (no line) | not run (no line) |
| partial r of 33.6 Hz line after speed | -0.61 | not run | not run |
Combined 11-27 + 11-28 (night-wise laser-demeaned, 104 pairs): speed r = -0.877, slope -4.16e-4 (1/s)/Hz.

Observations: the speed-difference term reproduces on both new nights (r -0.87 to -0.89, slopes -4.57 and -3.77 vs -3.69e-4 on 12-04; I did not test whether they differ significantly) and removes ~55-60 % of
the pair variance (raw 5.70 -> 2.64; 4.89 -> 2.43 [1e-6 1/s]). The laser effect (+6.0 and +7.2 [1e-6 1/s], 3.8 and 5.3 sigma) is stable against it, except that on 11-27 the pair speed difference is lower in laser-on pairs by 0.9 sigma, so the
choice of regressing with or without laser-demeaning moves the effect from 5.99 to 4.69 (the laser-demeaned variant is what R3's step4 headline used). The residual scatter after speed (2.4-2.6e-6) is similar to the 12-04 value after speed (2.71), i.e. nothing extra was gained or lost.
Lag-1 autocorrelation of laser-demeaned pair dgamma: +0.19 (11-27), +0.08 (11-28). Gamma depends on window speed (first-half vs second-half fits: 2.66/2.76e-4 and 2.67/2.76e-4), as on 12-04.

## 3. What this means for the question (observations only)
- On 11-27 and 11-28 no 33.6 Hz line exists to correlate with dgamma, so the 12-04 line-vs-dgamma relation cannot be confirmed or refuted on these nights.
- The speed-difference relation reproduced; the line-based second step has no counterpart here. The 12-04 scatter reduction beyond speed (2.71 -> 2.16) therefore stays a single-night result.
- Open (unexplained, not investigated): why the 33.6 Hz carrier is present on 12-04 and 12-17/18-type nights but absent on 11-27/28. LES_SUM is ~2 counts here; I make no claim about the cause.

## 4. Checks
Run: drive-leak check (0 counts), SWSTAT edge match to logged field-off (104/104, <1.5 s), clock-offset smoothness, NaN check, tracker sign vs dir (104/104), two gamma estimators (r 0.998), within-laser-state permutation (20000), half/laser splits, no-line control windows, stacked limit.
Skipped: line metrics/correlations (nothing to measure), the 1-100 Hz line search, 12-04 LES_SUM level, per-coast gamma bootstrap, tracker vs video, blanked-frame handling (25 % of frames here, used as-is), block/circular-shift permutations for the speed term, family-wise tests (no line tests).
Assumptions: same window/fit/definitions as R3 (copied, not re-derived); stacked limit uses ENBW 1.5 bins; coast pairs on 11-27 from `laser.csv`.

Scripts (run `python3 sN.py 1127|1128`): `common.py`, `s0_tracker_edges.py`, `s1_gamma.py`, `s2_spectra.py`, `s2b_lightcheck.py`, `s3_stack_and_speed.py` (output `s3_output.txt`). Large intermediates (`tracker.npz`, `spectra.npz`) are in `1127/`, `1128/`; delete or ignore before any commit.
