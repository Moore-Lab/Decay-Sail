# Reviewer R1 (blind) — is the coast damping rate smooth in rotor frequency? (12-17/18)

Status: DONE (tasks 1-5). All code written from scratch in this folder.

## Pre-registered feature-free fit ranges for task 4 (written BEFORE any night-coast fit was run)
Chosen from task 1 (free-coast tracker) only. Free-coast tracker covers 0.968 -> 0.441 Hz.
Feature group nearest the night-coast span: 0.900-0.933 Hz (components at 0.9248, 0.9229, 0.9111, 0.9082 Hz).
- CLEAN-A (primary): 0.935 <= f <= 0.965 Hz  (measured feature-free in the free coast).
- CLEAN-B: 0.935 <= f <= 0.975 Hz (extends above tracker coverage; untested by task 1, stays below the
  n=13 members of the fitted series, 12.77/13 = 0.982 and 12.91/13 = 0.993 Hz).
- FEATURE band (control, expected to be worse): 0.900 <= f <= 0.933 Hz.
- FULL: whole coast, field_off + 20 s to coast_end - 2 s.

## 0. Blindness disclosure
Seen before starting (in the context given to me, not sought): two commit subjects and the coordinator's request, which
say the earlier analysis found "drag peaks at f = 12.8 Hz / n", a "33.5 Hz bounce vs pair dgamma (12-04, r -0.63)" and
"12.8 Hz search in LES (not seen)". I read none of the forbidden folders/files. The feature search below is a
threshold search with no prior on position; the harmonic rule was tested with the integer offset left free.
`rate_1min.txt` was listed by `ls` but not opened.

## 1. Free coast, tracker (measured)
Source: `2026-12-17/coast_1hz/tracker/blob_live_gps1481599212.csv`, 161384 frames, 3227.7 s, 0.968 -> 0.441 Hz,
2163.65 turns. No frame has ncc < 0.80, so no frame was rejected; 7 frame gaps > 30 ms (max 37 ms).
Method: unwrap angle; in windows of an integer number of turns fit phase = c0 + f t + (fdot/2) t^2 + sin/cos of 1x and
2x the angle (absorbs angle-dependent tracker bias); gamma = -fdot/f. Scales: 6, 8, 16 turns (steps 1-2 turns) and
20/30/60 s. Formal fit errors are far too small (correlated residuals); uncertainties are the empirical MAD scatter
about a quadratic-in-f baseline: 1.2e-5 /s (6 turns), 9.1e-6 (8 turns), 6.1e-6 (16 turns), 1.3e-5 (60 s, inflated by features).
Baseline: gamma = 2.18e-4 /s at 0.95 Hz rising smoothly to 2.7e-4 /s at 0.44 Hz.

gamma(f) is NOT smooth: seven groups of peaks between 0.93 and 0.63 Hz, none below 0.63 Hz (to 0.441 Hz; largest
excess there 0.24e-4, 3.9 s, integrated 2.6 s). Plots: `free_gamma_fine.png`, `free_gamma_vs_f.png`.

| group | main peak f (Hz) | centroid f | components (Hz) | peak excess (1e-4/s, 8 turns) | / baseline | integrated extra loss -dln f | significance (int.) |
|---|---|---|---|---|---|---|---|
| 0 | 0.9111 | 0.9150 | 0.9248, 0.9229, 0.9111, 0.9082 | 5.4 | 2.5x | 0.0065 | 21 s |
| 1 | 0.8507 | 0.8561 | 0.8705, 0.8602, 0.8507, 0.8468, 0.8450 | 7.8 | 3.6x | 0.0128 | 36 s |
| 2 | 0.8071 | 0.8044 | 0.8071, 0.7985 | 1.6 | 0.75x | 0.0043 | 14 s |
| 3 | 0.7511 | 0.7552 | 0.7594, 0.7511, 0.7478 | 3.1 | 1.4x | 0.0069 | 20 s |
| 4 | 0.7103 | 0.7124 | 0.7168, 0.7103, 0.7064 | 3.7 | 1.6x | 0.0064 | 18 s |
| 5 | 0.6721 | 0.6747 | 0.6800, 0.6784, 0.6721, 0.6697 | 1.8 | 0.8x | 0.0035 | 9 s |
| 6 | 0.6389 | 0.6401 | 0.6389 | 0.46 | 0.2x | 0.0011 | 3.5 s (marginal) |

Component FWHM 0.001-0.006 Hz (4-35 s in time; partly set by the 8-turn window, ~9-12 s). Total extra loss in the seven
groups: dln f = 0.042 of the 0.797 total (5 %). Full tables: `free_peaks_components.csv`, `free_features_groups.csv`, `feature_list.csv`.
Each group has the same shape: a smaller peak on the high-f side, a larger peak ~1 % lower in f that ends abruptly, then a
brief undershoot/ripple.

Rule test (f = F/n). Fitting 1/f_k = (n0+k)/F with n0 free: centroids give F = 12.75 +- 0.07 Hz, n0 = 13.89 +- 0.09;
main peaks F = 12.75 +- 0.18, n0 = 13.94 +- 0.24. So the offset comes out integer (14) without being imposed.
With n = 14..20: centroids F = 12.829 Hz, rms residual 1.3 mHz. Alternatives: equal spacing in f, rms 8.4 mHz;
geometric, 4.3 mHz. Degeneracy: 2F/(2n), 3F/(3n) fit equally (a scan of F over 3-40 Hz ranks 38.2, 25.6, 12.8 alike).
Finer: the components split into two harmonic series (host clock):
- series A (larger peaks): n f = 12.771 +- 0.004 Hz, n = 14..20, rms residual 0.60 mHz;
- series B (high-f precursors): n f = 12.911 +- 0.003 Hz, n = 14..19, rms 0.46 mHz (free offset: first n = 14.00 +- 0.05);
- trailing ripples at n f = 12.714 +- 0.004 (5 members) - may be ringing after series A rather than a third series; not resolved.
"12.8/n" therefore describes the group centroids (to ~1-3 mHz) but not the peak positions: the peaks sit at 12.77/n and 12.91/n.

## 2. Second sensor (measured)
LES PIT, YAW and SUM (`coast_1hz/fe/*.h5`, FE GPS 1481619300-1481622630), 2f line demodulated against a spline of its own
spectrogram ridge (no tracker input), 0.2 Hz low-pass, phase/2, same 16-turn fits. All seven groups appear in all three
channels with the same heights: correlation of gamma-excess with the tracker 0.996 / 0.995 / 0.997, rms difference
6e-6 /s (= noise). No feature is camera-only; not a tracker/frame artefact (`free_gamma_les_vs_tracker.png`).
LES starts 100 s earlier than the tracker and shows one more peak at 0.9816 Hz (FE clock; +1.7e-4 /s, dln f 0.0021,
~10 s), 50-70 s after the drive ended - confirmed by the night coasts (section 4).
LES peak frequencies are lower than tracker ones by 1.2-1.7e-3 fractional, consistent with the FE clock-rate offset
+1.229e-3 s/s stated in `fe/fetch_log.txt`. All frequencies in this report are host clock unless marked FE.

## 3. LES fixed lines and rotation harmonics, free coast (measured)
Median-over-time PSD, 103 segments of 64 s (df 0.0156 Hz), ratio to a +-2 Hz running median (`les_lines_and_harmonics.png`):
- Fixed lines found: 33.672 Hz (ratio 150; 1.0 / 0.8 cts rms PIT/YAW), 33.812 Hz (ratio 56), 32.641 Hz (ratio 6);
  SUM also 59.94 Hz and harmonics. Nothing else above ratio 4 between 2 and 500 Hz.
- 12.4-13.3 Hz: NULL. Largest ratio 1.47 (PIT), 1.62 (YAW), 1.28 (SUM) against a 95th percentile of 1.30-1.32 for
  2-100 Hz, i.e. noise. Background there 0.32 cts/rtHz (PIT), so a steady line above ~0.06 cts rms would have shown.
- Rotation harmonics n = 14..26 followed in 8 s bins with the LES-derived phase: amplitude within +-0.08 Hz of 12.755 or
  12.895 Hz (FE) relative to 0.3-1 Hz away is 0.81-1.15 (PIT/YAW/SUM, n = 14..20), no consistent rise. NULL.
- Amplitudes of the 33.67 / 33.81 / 32.64 Hz lines wander by >10x over the coast (p5-p95 0.25-8.2 cts for 33.67) but are
  not higher in feature bins (median 1.34 vs 1.98 cts in quiet bins; Spearman with gamma-excess -0.18, -0.01, -0.20).

## 4. Night coasts b + c (measured)
Tracker `laser/night_gov1hz/tracker/blob_live_gps1481603720.csv`; 55 coasts; no frame with ncc < 0.80 inside coasts.
Excluded: c O20 (coasted at 0.28 Hz, "governor short of 1 Hz") and hence pair c10; b O27 has no partner. 26 pairs (13 on, 13 off).
Flag: c O17 is irregular for the first ~130 s (f rises 0.9785 -> 0.9878, local gamma -10 to +8 e-4); kept, see robustness.

Recurrence (`night_gamma_vs_f.png`, `night_peaks_per_coast.csv`): the coasts span ~1.000 -> 0.905 Hz and all show the same structure:

| feature | coasts | peak f (Hz), mean +- std | excess (1e-4/s) | n f |
|---|---|---|---|---|
| 0.994 | 8 (mostly dir +1; others start below it) | 0.99405 +- 0.0005 | 0.75 | 13 x = 12.923 |
| 0.983 | 51 of 54 | 0.98270 +- 0.00047 | 1.9 | 13 x = 12.775 |
| 0.923 | 24 (threshold-limited) | 0.92281 +- 0.0013 | 0.73 | 14 x = 12.919 |
| 0.912 | 50 of 54 (rest end above it) | 0.91246 +- 0.00042 | 4.1 | 14 x = 12.774 |

Median night curve overlays the free-coast curve at 0.905-0.93 Hz. Locked to frequency, not to time since field-off:
start frequency f(20 s) varies by 4.8 mHz rms (dir -1 starts lower: 0.9913 +- 0.0050 vs 0.9979 +- 0.0011), and
d f_peak / d f(20 s) = -0.004 +- 0.013 (0.912) and -0.040 +- 0.019 (0.983), where time-locking would give 1.
Same f for both directions: 0.91238 +- 0.00007 (dir +1) vs 0.91255 +- 0.00010 (dir -1). 0.933-0.975 Hz is flat in all coasts.

Per-coast gamma: linear fit of ln f vs t over independent 8-turn points. Pair dgamma = gamma(dir -1) - gamma(dir +1).
Scatter = pooled std of dgamma about its laser-state mean (24 dof). Units 1e-7; "/s" columns are in 1/s; Hz/s = x mean f.

| window | fit span | mean gamma (1e-4/s) | pair scatter (1e-7 /s) | scatter (1e-7 Hz/s, at f) | laser effect on-off (1e-7 /s) | b only | c only |
|---|---|---|---|---|---|---|---|
| FULL (t = 20 s .. end-2 s) | 384 s | 2.229 | 70.9 | 66.5 (0.94) | +1.6 +- 27.8 | +15.5 +- 16.7 (scatter 30.0) | -5.5 +- 52.4 (94.1) |
| FULL without c pair 9 | | | 43.3 | 40.7 | +23.9 +- 17.3 | | |
| CLEAN-A 0.935-0.965 Hz (prereg.) | 142 s | 2.100 | 25.9 | 24.6 (0.95) | +28.7 +- 10.2 | +17.3 +- 12.5 (22.5) | +40.9 +- 16.3 (29.4) |
| CLEAN-B 0.935-0.975 Hz (prereg.) | 192 s | 2.097 | 22.2 | 21.2 (0.96) | +26.3 +- 8.7 | +19.4 +- 11.3 (20.4) | +35.3 +- 12.7 (22.8) |
| FEATURE 0.900-0.933 Hz (control) | 97 s | 2.83 | 217 | 200 (0.92) | -62 +- 85 | | |
| post hoc 0.915-0.975 (not prereg.) | 279 s | 2.139 | 27.4 | 26.0 | +22.2 +- 10.8 | | |

- Restricting the fit to feature-free frequencies cuts the pair scatter by 2.7-3.2x (1.7-2.0x against FULL without c9)
  although the fit span is 2-2.7x shorter. Dropping c9 leaves CLEAN-A/B unchanged (26.2 / 22.2).
- Mechanism seen in the data, not assumed: FULL gamma correlates with start frequency (slope -3.45 +- 0.80 e-4 /s per Hz,
  r = -0.52, n = 53); in CLEAN-A/B it does not (-0.64 +- 0.61, -0.25 +- 0.55). A fixed-time window includes a varying
  share of the 0.983 and 0.912 peaks, and the two directions start at different f.
- The FULL mean gamma is 6 % above the clean value: the peaks bias the absolute gamma too.
- Laser effect in the clean windows is +2.6e-6 to +2.9e-6 /s (1.2-1.4 % of gamma), 2.8-3.0 sigma, same sign in b and c;
  the two windows share data and are not independent. Median-based: +22.8 (A), +17.1 (B). I would call it suggestive, not established.
- Formal fit error per coast (CLEAN-A) 3.5e-7, far below the 26e-7 pair scatter: the remaining scatter is not fit noise. Its origin is not identified here.
Tables: `night_per_coast_gamma.csv`, `night_pairs.csv`, `night_summary.csv`.

## 5. Checks, skips, assumptions
Run: (a) control - synthetic smooth exponential coast with tracker-like sampling, angle bias, noise, quantisation: gamma
recovered to 1e-4 relative, no feature above 4.5 s peak / 1.2 s integrated (so 3-5 s single-window "features" in my tables are
noise and are not listed above); (b) control - injected loss dln f = 0.006 at 0.850 Hz recovered as 0.00601 at 0.847 (window lag ~3 mHz);
(c) LES vs tracker; (d) clock-rate ratio LES/tracker vs fetch log; (e) f-lock vs t-lock regression; (f) second gamma
estimator (mean of local gammas) agrees with the ln f regression to 0.12 % mean, rms 1.7e-6; (g) free n0 in the harmonic fit;
(h) with/without c pair 9; (i) feature-band control window (scatter gets worse, as it should).
Skipped: LES for night b O01-O04; brake_*.csv and console logs; the `output_basler` CSV; absolute host-FE time alignment
(not needed: everything is compared in frequency); bootstrap errors on series F values (quoted errors are std/sqrt(n) of n f,
and peak positions carry a window-dependent bias of ~1-3 mHz, i.e. ~0.02-0.04 Hz on F); `docs/DECISIONS.md` not consulted
because no calibration constant enters (only the LES = 2 f rule from CLAUDE.md).
Assumptions: host clock is the time base for tracker frequencies; LES line is 2 f (consistent: LES/2 matches the tracker);
the dot angle tracks rotor angle; n assignment assumes adjacent groups are adjacent integers; laser state from `laser.csv` `set` rows.
No physical cause is proposed.

Verdict: AGREE (with the claim as I know it from the commit subject) that gamma(f) has peaks on a ~12.8 Hz/n comb - strongest
reason: 0.912 and 0.983 Hz recur in ~50 night coasts within 0.4-0.5 mHz while start frequency varies 4.8 mHz, and appear
identically in LES. Refinement to compare: peaks are a doublet, 12.77/n and 12.91/n, not a single 12.8/n.
