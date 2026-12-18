# Scatter budget of the pair Δγ (W3, 2026-12-18)

Status: done. Worker output (M/D, not reviewed). Observations only; no interpretation is approved.
Units: γ and its scatter in µHz (1e-6 /s); slopes in µHz per Hz of pair Δf_mean.

## What was done
- **γ per coast** (measured, tracker). 0.47 Hz nights (11-27, 11-28, 12-04, 12-06): constant-γ phase fit, window field-off +20 s to coast end −5 s (method of `bounce_repeat_20261218/s1_gamma.py`; reproduces its 11-27 γ to r = 0.999998). 1 Hz night (12-17/18, runs b + c, pair numbers c = +14): turn-period fit of ln f on the **last pass down through 0.935–0.975 Hz**, window field-off +5 s to end −2 s (logic copied from `night_gov1hz_20261217/notes.py` `BANDS['gB975']`; not re-run against notes.py output, see skipped). c-O20 excluded as instructed. c-O17 (flagged "early rate dip" in notes.py) is kept; excluding it too changes nothing (sd 2.25 → 2.26, `extras.txt` b).
- **Pair** Δγ = γ(−1) − γ(+1); pairs need both directions and one laser state. 52 pairs on each 0.47 Hz night, 26 on 12-17/18 (13 on, 13 off).
- **FE-clock windows** from the `OUTS_V2_SWSTAT` edge 48128 → 44032 (V3, V4 agree within 0.125 s; 104/104, 104/104, 104/104, 104/104, 27/27, 28/28 coasts matched to the logged field-off within 0.1–1.5 s). No fixed host-to-FE offset used.
- **Covariates per coast** (`coasts_<night>.csv`, `coasts_all.csv`): speed (f at window start `f0`, `f_start` of the fit, `f_mean` whole window, mean of last 3 turns before field-off, start error vs target 0.5 / 1.0 Hz [target assumed from the brake command `--spin-to 0.5`; 1.0 Hz assumed]); spin-up duration (field-off minus spin start, includes brake/reversal), spin-up type, field-on duration (SWSTAT rising to falling edge), stop reason (on target / duration / governor short), governor "up"/"brake" numbers parsed from `stop_reason` (12-17/18 only; meaning of the number not checked), gap since previous coast, previous coast γ and direction; LES PIT/YAW/SUM mean and sd over the first 10 s after the edge and over the γ window; LES 30–37 Hz band rms (Welch, 8192 pt at 1024 Hz) over the window; tracker r_px mean/sd, ncc mean, fraction ncc < 0.7; PD mean/sd over the window (from the PD_IN1 h5, all nights); temperature (12-04 only: `coast_temps` ext_T0, int_T, rh); clock time (h since first coast); phase-fit rms (a fit-quality diagnostic, not a cause candidate).
- **Time from field-off to window start** is fixed by design (20 s / 5 s), so it cannot vary; not testable.
- **Pair tests** (`tests_pair.csv`, 293 tests): residual after removing laser-state means **and** the pair speed term (night slope on Δf_mean) vs (d) the within-pair difference (−dir minus +dir) and (m) the pair mean of each covariate; Pearson, Spearman, permutation p (10 000 shuffles of the residual within laser state, seed fixed), family-wise p = max-|r| over all covariates of that night and kind. Plus the previous pair's residual (lag-1). All tests are in the CSV, nulls included.

## Headline observations
1. **The speed term reproduces the brief** (measured). Pair Δγ about laser-state means: sd 4.77–5.69 on the 0.47 Hz nights; slope on Δf_mean −369 to −457 µHz/Hz; r(Δγ resid, Δf_mean) −0.83 to −0.88; after speed 2.43–2.71 µHz (in-sample, 3 fitted parameters). That is 66–78 % of the variance about the state means (the brief quotes 55–68 % of raw variance; the difference is probably the baseline, not checked).
2. **At 1 Hz the speed term is absent but the scatter is not smaller** (measured). 12-17/18: sd about state means 2.25 µHz (n = 26), r with Δf_mean +0.05, slope +24 µHz/Hz, sd with speed 2.29. So the speed-driven part of the scatter went away at 1 Hz, and the remaining ~2.3 µHz is about the same as the 0.47 Hz post-speed floor (2.4–2.7). Note the 1 Hz γ is measured at a fixed frequency band, which by construction removes the speed dependence.
3. **No covariate is replicated across nights at family-wise significance.** Out of 293 tests, 19 have nominal p < 0.05 (≈ 15 expected by chance, tests not independent) and 3 survive the family-wise correction, all on 12-04 and all the same covariate family (LES 30–37 Hz band rms, below).
4. **LES 30–37 Hz band rms, difference within pair** is the one clear candidate (measured), but it is a one-night result:
   - 12-04: r = −0.59 (PIT), −0.56 (YAW), −0.57 (SUM), n = 52, Spearman −0.56/−0.53/−0.54, p_perm and p_fwe at the 1e-4 floor (10 000 shuffles). Larger band rms on the −dir coast goes with lower Δγ.
   - 12-17/18 (band rms is also large and variable there): r = −0.28 (PIT), −0.30 (YAW), −0.33 (SUM), n = 26, p_perm 0.12–0.19 (same sign, not significant).
   - 11-27 and 11-28: the band rms is at the noise floor (0.0153 ± 0.0001 on SUM, versus 0.099 ± 0.029 on 12-04 and 0.15 ± 0.018 on 12-17/18), so the covariate has essentially no signal there. r = −0.10…+0.05 (11-27) and −0.03…−0.31 (11-28; SUM −0.31, p 0.02, p_fwe 0.50, at the noise floor). 12-06 has no LES.
   - So "same sign in 4 of 4 nights with LES" holds for SUM and YAW (PIT: 3 of 4), but only two of those nights have a real band signal.
   - Size (derived): adding the band rms (z-scored within night) to the speed term in-sample takes 12-04 from 2.71 to 2.25 µHz (SUM), a 31 % cut in variance; 12-17/18 from 2.29 to 2.21 (not significant). Trained only on the other band-bearing night (slope from 12-17/18 applied to 12-04, speed slope from the other 0.47 Hz nights) 12-04 goes 2.75 → 2.42 µHz (SUM), 23 % of the variance. The reverse (12-04 slope on 12-17/18) does nothing (2.25 → 2.27). Training on all other nights (including 11-27/28 where the covariate is noise) gives 12-04: 2.75 → 2.54 for SUM, but 11-27 gets worse (2.70 → 3.01) and 11-28 is about unchanged (2.47 → 2.35); the slope does not transfer cleanly.
5. **Everything else is a null or weak at the family-wise level.** Largest nominal values (not corrected): previous-coast γ difference (see caveat), LES first-10 s / window sd of the pair mean on 12-17/18 (r −0.41…−0.46, p 0.014–0.034, p_fwe ≥ 0.27), spin-up duration and field-on duration (pair mean) on 11-27 (r +0.35, p 0.011, p_fwe 0.22; other nights −0.18…+0.23). Start-speed error, stop reason, tracker r_px/ncc, PD, temperature (12-04), clock time and the previous pair's residual all have |r| ≲ 0.3 with no consistent sign.
6. **Per-coast noise looks white** (derived, `extras.txt` a). γ per coast about a per-direction time trend + f_mean + laser-state offset: sd 1.6–2.0 µHz (1.65 at 1 Hz). Partner correlation within a pair −0.11 to +0.24 (p ≥ 0.09), lag-1 autocorrelation −0.09 to +0.12. Pair difference sd 2.3–2.6 ≈ √2 × per-coast sd. No sign of slow drift or pair-level common mode left after these terms.
7. **Settling** (measured, `settling.png`, `settling.csv`). On the 0.47 Hz nights the mean local γ rises with time since field-off, 263 → 281 µHz (11-27, +dir), similar on all nights and both directions. This is confounded with the falling speed and was not separated. The across-coast sd of window γ is flat in time (4–7 µHz per 60 s window, for all windows and both directions, except one outlier window, 12-04 +dir at 360–420 s, 24.6); the part not explained by the expected fit error (median ≈ 1.3 µHz after the first window, 2.5 in the first) is equally flat, so the coast-to-coast spread does not shrink or grow in the first minutes. The first window (field-off +25 to +60 s) has a larger expected fit error only because it has fewer turns. 1 Hz night: windows outside 120–270 s sit on the drag peaks (sd 8–59 µHz), so they say nothing about settling; inside 120–300 s sd is 2.2–6.4 µHz.
8. **Direction** (measured, `direction.csv`). About a per-direction linear time trend + f_mean, the per-coast sd of γ(+dir) and γ(−dir) is the same within the statistical resolution on all nights (0.47 Hz: 2.1–2.7 µHz each; Levene p 0.19–0.76). Per-direction slopes of γ on f_mean differ by up to ~100 µHz/Hz (e.g. 11-27: −468 for +dir, −365 for −dir) but were not tested for significance. Start speed `f0` by direction: no difference at 0.47 Hz (mean 0.492–0.499 Hz, sd 0.006–0.009 for both; t-test p 0.06–0.75). 12-17/18: **+dir 1.0009 ± 0.0010 Hz, −dir 0.9949 ± 0.0043 Hz** (first-turn speed at window start; t-test p < 1e-4, Levene p = 3e-4), spin-up duration +dir 96 ± 70 s versus −dir 133 ± 117 s. Despite that, the 1 Hz per-coast γ sd is 2.2 (+) versus 1.8 (−) µHz (Levene on trend + speed residuals p = 0.55), and Δγ does not depend on Δf_mean at 1 Hz (point 2).

## Ranked covariates (pair level, residual after laser-state means and speed)
`d` = within-pair difference (−dir minus +dir), `m` = pair mean. r = Pearson; `*` nominal permutation p < 0.05, `#` family-wise p < 0.05, per night in the order 11-27, 11-28, 12-04, 12-06, 12-17/18 (nights with the covariate available only). Ranked by (nights with p < 0.05 and the majority sign, then |Stouffer z|). Full table with every test: `ranking.csv`, `tests_pair.csv`.

| kind | covariate | nights | mean r | same sign (nights) | p<0.05 same sign | p_fwe<0.05 | Stouffer z | per night r |
|---|---|---|---|---|---|---|---|---|
| d | LES SUM 30–37 Hz rms | 4 | −0.31 | 4 | 2 | 1 | −4.0 | 1127:−0.03 1128:−0.31* 1204:−0.57*# 1217:−0.33 |
| d | prev-coast γ (see caveat) | 5 | −0.21 | 5 | 2 | 0 | −3.4 | −0.17 −0.31* −0.35* −0.03 −0.21 |
| d | LES YAW 30–37 Hz rms | 4 | −0.28 | 4 | 1 | 1 | −3.6 | −0.10 −0.16 −0.56*# −0.30 |
| m | LES SUM sd, first 10 s | 4 | −0.24 | 4 | 1 | 0 | −3.0 | −0.19 −0.24 −0.13 −0.41* |
| d | LES PIT 30–37 Hz rms | 4 | −0.21 | 3 | 1 | 1 | −2.5 | +0.05 −0.03 −0.59*# −0.28 |
| m | LES PIT sd, window | 4 | −0.20 | 4 | 1 | 0 | −2.4 | −0.02 −0.15 −0.16 −0.46* |
| m | prev-coast γ (see caveat) | 5 | −0.15 | 4 | 1 | 0 | −2.3 | −0.38* +0.11 −0.08 −0.22 −0.19 |
| m | LES SUM sd, window | 4 | −0.17 | 3 | 1 | 0 | −2.0 | +0.01 −0.08 −0.18 −0.42* |
| m | field-on duration | 5 | +0.12 | 4 | 1 | 0 | +1.9 | +0.34* −0.18 +0.16 +0.23 +0.04 |
| m | spin-up duration | 5 | +0.10 | 3 | 1 | 0 | +1.7 | +0.35* −0.18 +0.16 +0.23 −0.06 |
| d | tracker r_px mean | 5 | −0.10 | 5 | 1 | 0 | −1.5 | −0.06 −0.30* −0.02 −0.09 −0.02 |
| d | clock time | 5 | +0.09 | 3 | 1 | 0 | +1.4 | +0.34* +0.03 −0.04 +0.10 −0.01 |
| m | gap since previous coast | 5 | +0.03 | 3 | 1 | 0 | +0.7 | +0.30* −0.18 +0.13 +0.06 −0.13 |

Replication by the brief's rule (same sign and nominal p < 0.05 in ≥ 2 nights): LES SUM 30–37 Hz rms (d), prev-coast γ (d). Caveats:
- **prev-coast γ (d) is partly built in.** For the second coast of a pair, the "previous coast" is its partner, so Δprev contains the partner's own γ with a sign that makes r negative. Not independent evidence. The previous pair's residual (no partner coupling) gives r = −0.26, +0.25, −0.01, +0.28, −0.12 (p 0.05–0.96, none significant, no consistent sign).
- **The LES band replication is two nights at best** (12-04 strong; 11-28 nominal on SUM at the noise floor, p_fwe 0.50). 12-17/18 has the same sign, p 0.12.
- The "m" (pair mean) rows with * on 12-17/18 are n = 26 with up to 33 tests; none survive the correction.
- 12-06 has no LES (18 tests instead of 33), so replication counts there are lower.

## Variance budget per night (`budget.csv`; sd in µHz, pair Δγ)
Raw = about the grand mean; state = about the laser-state means (n−2 dof); +speed = also the night's Δf_mean slope (in-sample, n−3); LONO = slope fitted on the other 0.47 Hz nights, state means from the night itself (n−2). +band = also the 30–37 Hz band rms of LES SUM (z-scored within night, Δ between directions). For 12-17/18 LONO is not defined (only one night at that speed); the band model there is in-sample.

| night | n | raw | state | +speed in-sample | +speed LONO | +speed +band(SUM) in-sample | +speed +band(SUM) LONO (all other nights) |
|---|---|---|---|---|---|---|---|
| 11-27 (0.47) | 52 | 6.40 | 5.69 | 2.64 | 2.70 | 2.67 | 3.01 |
| 11-28 (0.47) | 52 | 6.04 | 4.89 | 2.43 | 2.47 | 2.34 | 2.35 |
| 12-04 (0.47) | 52 | 5.59 | 4.77 | 2.71 | 2.75 | 2.25 | 2.54 (band-night-only: 2.42) |
| 12-06 (0.47, no LES) | 52 | 5.71 | 5.02 | 2.52 | 2.54 | n/a | n/a |
| 12-17/18 (1 Hz) | 26 | 2.59 | 2.25 | 2.29 | n/a | 2.21 | n/a (reverse, 12-04 slope: 2.27) |

- Speed slopes LONO vs in-sample agree to ~10 % (−395…−426 vs −369…−457 µHz/Hz): the speed term transfers between 0.47 Hz nights.
- Adding the previous-coast γ difference (model 4/5 in `budget.csv`) lowers 11-27 to 2.46 and 12-04 (with band) to 2.12, but it is partner-coupled (above), so not reported as a finding.
- Raw → state also contains the laser on−off difference of Δγ: after the speed term it is +4.7 ± 0.7 (11-27), +6.4 ± 0.7 (11-28), +5.8 ± 0.8 (12-04), **+5.4 ± 0.7 (12-06, imaging beam off)**, +2.7 ± 0.9 (12-17/18) µHz (OLS errors, incidental; this is not the analysis target). The 12-06 value is as large as the laser-on nights; I did not look into why.

## Settling plot
`settling.png`: rows = mean γ per 60 s window with sem; sd across coasts with the expected fit error (dotted); excess sd. Columns = nights; colour = direction. Windows are 60 s bins of turn time since field-off; the first starts at +25 s (0.47 Hz) or +5 s (1 Hz) because the fit window starts there.

## Checks run
- γ vs the previous worker's 11-27 γ: r = 0.999998, mean difference 9e-5 µHz, sd 8.5e-3 µHz. Sign of the fitted rotation agrees with the logged direction on every coast (0.47 Hz and 1 Hz).
- Pair speed result matches the brief: r −0.83…−0.88, residual 2.4–2.7 µHz.
- Edge detection: V2/V3/V4 give the same edges (max difference 0.125 s); edge count − coast count = 1 on each 0.47 Hz night; on 12-17/18 there are 60/59 edges for 27/28 coasts (governor steps), so coasts were matched to the nearest edge to the logged field-off (within 1.5 s).
- Permutation test calibration: nominal p < 0.05 in 19/293 tests (6.5 %); not an independent check because tests are correlated.
- c-O17 sensitivity at 1 Hz (point 2).
- Bug caught on the way: a first leave-one-night-out run of the band covariate gave 18–26 µHz for 12-04 (unit-less slope was not transferable); fixed by z-scoring within night. A double-counted speed term in the first version of the band-only cross-night test (`s6_extra.py` c, gave 5.6 µHz) was found and fixed before use.

## Checks skipped / limits
- Not re-run against `notes.py`/`coasts.csv` for the 1 Hz γ values (logic copied, not diffed).
- Spin-up covariates for 11-27 lack `spinup_type`/`spinup_s` in `series.csv` (derived duration used instead). Governor "up"/"brake" numbers (12-17/18) are parsed as logged; units not verified.
- Temperatures only for 12-04 (`coast_temps`); 11-27 has only a run-level summary and was not used per coast.
- Only linear, one-covariate-at-a-time tests plus the one band + speed (+ prev-γ) models; no nonlinear or interaction models. Power is low at n = 26 (12-17/18): |r| ≲ 0.4 cannot be excluded there.
- The settling comparison does not separate settling from the γ(f) dependence (f falls through the coast).
- Not looked at: video, brake-log phase details (`brake_*.csv`, `govern_*.csv` beyond the stop reason), tilt log, OUT-channel amplitudes, LASER_OUT, 12-06 LES (absent).
- The LES band covariate may be a symptom rather than a cause; nothing here shows direction of cause.
- Pair counts are small; permutation p floor is 1e-4 (10 000 shuffles).

## Files
Scripts in run order: `s1_tracker.py RUNKEY` (tracker γ and covariates), `s2_fe.py RUNKEY` (SWSTAT edges, LES, PD), `s3_pairs.py` (tables and tests), `s4_rank.py` (ranking, budget), `s5_dir_settle.py`, `s6_extra.py`; `common.py`. RUNKEY ∈ 1127 1128 1204 1206 1217b 1217c. Tables: `coasts_<night>.csv`, `coasts_all.csv`, `pairs_<night>.csv`, `pairs_all.csv`, `tests_pair.csv`, `ranking.csv`, `budget.csv`, `direction.csv`, `settling.csv`, `extras.txt`. Cache (`cache/`, 2.3 MB: per-run intermediate CSVs, per-coast turn arrays `turns_*.npz`, logs). A `__pycache__/` folder was created by Python.
