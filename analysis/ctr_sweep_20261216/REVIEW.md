# Independent review: ctr_sweep 2026-12-16 lock-in analysis

Reviewer agent, 2026-12-16. Read-only; nothing in the analysis folder or the code was changed. Labels: (M) measured
here, (D) derived, (A) assumed. Review scripts (a.py ... h.py) are in `/private/tmp/claude-501/s/949455760216/scratchpad/` (temporary); every number below was
recomputed from `fe/*.h5` and the schedule CSV with `ctr_lockin.demod` plus independent code. Channel: LES_PIT unless
stated; d_ref = +0.05 s, LES - OUT_DQ = -0.19 s as in g1.py.

## Verdict

- **G1 "PASS" is not supported (blocker).** The peak height at ~34.1 Hz in |sig/V1| equals the undriven free-line
  level at the same frequency. The same fit passes the ">= 5x baseline" mark in 14 of 22 null legs where the drive is
  NOT at the analysed frequency. A driven part of <~ 0.5 count at V_dc 1200 is neither established nor excluded.
- **G2 phase differences (-133 +- 26, -96 +- 25 deg) are not measurements (blocker).** They are phases of an
  unstable fit to free-line content. The model-independent between-block phase is unmeasured in this data.
- **No statement about V_r (between or outside) follows from this run (blocker for the STATUS line "hints V_r
  between").** The amplitude ratio is a ratio of free-line levels.
- The per-segment demodulation itself is correct (no bug found).

## 1. Demodulation: correct (M)

- Recomputed 8 segments (block 0 up, 33.95-34.30 Hz) with an independent Hann-weighted sin/cos least-squares fit:
  |tf| and phase agree with lockin_PIT.csv to all printed digits (e.g. 34.05 Hz: 0.02599, -54.1 deg). ref_amp
  40.11-40.14 counts in all 244 segments. V_dc means 1200.02 and 4000.00. No NaN; both channels 1024 Hz, same t0.
- Sign of the delay correction (line 175) is right: feeding V1_OUT_DQ relabelled 0.3 s late as the "signal" with
  d_sig - d_ref = 0.3 gives |tf| = 1.0000 and phase 0.0006 deg at every f; without the correction the phase slopes.
- Window: 12 s Hann after 3 s settle; -6 dB full width ~0.17 Hz, so a free line within ~0.1 Hz of the drive
  frequency is not rejected. Boxcar vs Hann changes near-peak amplitudes by up to 40 % and phases by up to 150 deg
  (34.00 Hz), which is itself a sign the content is not a steady tone at f.
- Phases of adjacent near-peak segments (0.05 Hz apart): -100, +77, -54, -1, +84, -67, -41, +13 deg. A driven
  resonance gives a smooth curve.

## 2. G1: the peak is the free line (blocker)

Free line during the run, strongest 33.3-34.7 Hz peak per 12 s window (M): median 34.07 / 34.05 / 34.00 / 34.00 Hz
for the four legs (16-84 %: about 33.9-34.2), amplitude ~1.0-1.25 counts. This agrees with the side camera (34.07 Hz).
It sits on the claimed driven peak. The README tests against "the 33.6 Hz free line"; that is the wrong comparison.

**The baseline comparison is not at the same frequency.** `fits[key]['free']` is the median of free_amp over all 61
frequencies of the leg (32-35 Hz), i.e. the off-line floor, 0.108 counts. At the peak frequency the same no-drive
baseline (same 12 s Hann windows, 47 windows) is (M):

| f (Hz) | baseline median | baseline rms | baseline max | during-run null rms (drive > 0.3 Hz away) |
|---|---|---|---|---|
| 33.0 | 0.094 | 0.100 | 0.18 | 0.093 |
| 33.9 | 0.27 | 0.71 | 1.68 | 0.75 |
| 34.0 | 0.54 | 0.76 | 1.50 | 0.75 |
| 34.1 | 0.49 | 0.59 | 1.25 | 0.62 |
| 34.2 | 0.18 | 0.42 | 1.11 | 0.41 |
| 34.3 | 0.11 | 0.25 | 0.72 | 0.19 |

Driven segment amplitudes at 33.9-34.3 Hz are 0.04-1.74 counts (largest raw values 1.82 at 33.70, 1.74 at 33.90,
1.35 at 34.00). So peak/baseline at the same frequency is ~1, not 4-8. Also the README's "peak |tf|" is the fitted
H_pk, which scales with Q, and Q is at the 500 bound.

Tests for a driven component (M):
- **Null distribution per frequency** (same demod, same windows, all segments whose drive is > 0.3 Hz away, n ~196):
  driven segments in 33.6-34.5 Hz have mean percentile 0.58 +- 0.03 in their null (0.50 = no effect); 12 of 76 exceed
  the null 95th percentile (3.8 expected). Excess power driven minus null: +0.05 +- 0.07 counts^2 (33.6-34.5),
  +0.17 +- 0.10 (33.9-34.3). Off the line (32.0-33.3, 34.6-35.0): percentile 0.49 +- 0.03, excess 0.000 +- 0.001.
  The exceedance count (12 vs 3.8) would be ~1e-3 if segments were independent, but the excess power is <= 2 sigma,
  and the null is not stationary (the line wanders and bursts over minutes,
  so consecutive segments are correlated; the errors above treat them as independent and are too small). Split by
  block: 1200: +0.26 +- 0.14 counts^2, 4000: -0.08 +- 0.08 (33.8-34.4). Not a detection. Unexplained residue: block 0
  up at 34.25-34.45 Hz reads 0.50-0.68 counts in 4 of 5 consecutive steps where the null median is ~0.1; in three of
  them the line itself sat at 34.28-34.29 Hz (it did not follow the drive), so this looks like the line wandering high
  for ~1 min, but I cannot exclude a driven part. The 12 exceedances by leg: 1200 up 5 (33.70, 34.25, 34.30,
  34.35, 34.45), 1200 down 3 (33.90, 34.10, 34.25), 4000 down 3 (34.00, 34.30, 34.50), 4000 up 1 (34.20); 8 of 12
  are at 34.2-34.5 Hz, on the upper flank of the line, and 4 are that one stretch of 1200 up. The side camera reports
  the same sign pattern near the line (tab excess +2.3 +- 1.5 um^2 at V_dc 1200, -0.8 +- 1.0 at 4000), also not a
  detection.
- **Phase stability inside the window** (3 sub-windows of 4 s, R = |sum tf|/sum|tf|): driven 33.7-34.5 Hz median 0.59,
  12 % above 0.9; null median 0.53, 12 % above 0.9. No difference. A steady driven response gives R ~ 1.
- **Line follows drive?** |f_drive - line f| < 0.03 Hz in 13 % of near-line driven segments vs 8 % for the null
  pairing (7 of 52 vs ~4): not significant.
- **Null fit:** the lock-in and `fit_all` run with each leg's schedule against the signal taken N segments later
  (N = 10 ... 50 in steps of 4, so the drive in the signal window is at a different frequency; only the "down" legs
  are used, where that drive is > 0.3 Hz from f for every near-line f; 22 null legs). Result: "peak/baseline free"
  >= 5 in 14 of 22 (values up to 9.9, 17, 33), f0 between 33.60 and 34.45 Hz in those, Q at the 500 bound in nearly
  all, formal f0 errors ~0.02 Hz. With that rate (0.64 per leg) the G1 pass mark "3 of 4 legs >= 5x" is met by chance
  about half the time with no drive at f (D). So the pass marks do not discriminate. The real legs (4.1, 7.7, 6.5,
  7.9) are inside the null range. (The real f0 values are more tightly grouped, 34.09-34.31, than the null ones; not a
  pre-set test, and they move under rotation, section 3.)
- YAW shows the same picture (mean percentile 0.57 +- 0.03 near the line, 0.50 off it).

f0 and Q:
- f0 "34.09-34.31" is where the fit lands on the free-line band; it moves by 0.1-1.3 Hz under changes that should not
  move it (section 3). The formal errors (0.015-0.036 Hz) are meaningless. What is measured is the free-line band,
  ~33.9-34.2 Hz (M), consistent with the side camera.
- Q is not constrained (at the bound in 2-4 legs, also in the null fit). chi2_red is 0.02-0.08, so the weights are
  5-7x too loose and the covariance (soft_l1 Jacobian, bounded parameters, scaled by chi2) carries no information.
- Upper limit on a driven response (D, rough): from the excess-power numbers, band-averaged driven amplitude over
  33.8-34.4 Hz < ~0.7 counts (V_dc 1200) and < ~0.3 counts (V_dc 4000) at ~95 %, i.e. < ~0.02 and < ~0.01 per V1 count.
  These are rms over 13 frequencies; a narrow high-Q peak could be ~3x larger in a single 0.05 Hz step.
  Off the line the per-segment |sig| is 0.06-0.08 counts, equal to the off-bin noise: no driven response there either.
  This agrees with the side camera seeing no driven response.

## 3. G2: why timing "swings" the result, and the model-independent estimate

Both statements are right about different things (M):
- Per segment, changing delta is a pure rotation: tf(delta') vs tf(-0.19)*exp(2 pi i f (delta'+0.19)) differ by a
  median 9 % in amplitude and 2.7 deg in phase for delta' = -0.5 or +0.1 (from the windows moving 0.3 s). So no bug,
  and window content is not the cause. (At +3.7 s the windows move by a third of their length and the values differ
  by ~100 %.)
- The swing comes from the **refit jumping between minima**. Applying the pure rotation to the -0.19 s data (same
  windows, same weights) and refitting reproduces it: up/down -169/+178 (README -166/-179) at -0.5 s, -117/-5
  (README -111/-6) at +0.1 s. The fitted f0 per leg moves: 34.31 -> 34.17 (1200 up), 34.09 -> 34.26 (1200 down),
  34.17 -> 32.90 (4000 up, |H_pk| drops 10x), 34.16 -> 34.14 -> 34.32 (4000 down). The task's formula
  (2 pi * df0 * d_delta, < 10 deg) assumes fixed f0; here f0 jumps by more than the linewidth.
- Also the premise df0 <= 0.07 Hz is not what the fits give at -0.19 s: df0 = -0.139 Hz (up), +0.073 Hz (down).
- Jackknife at fixed delta = -0.19 s (drop one frequency point from all legs): down goes -96 -> -12 (drop 34.10) or
  -127 (drop 34.20); up goes -133 -> -171 (drop 34.20); f0 of 4000 up jumps 34.17 -> 34.54. The +-25 deg errors
  understate this by a factor of several.
- The README explanation ("each leg has a different f0 and the fit does not constrain the phase slope") is half
  right; the real cause is that there is no stable resonance curve in the data to fit. The null fit (section 2) gives
  "phase differences" with similar formal errors and no drive at f: e.g. +40 +- 22 / -137 +- 58 (N = 10) and
  +118 +- 25 / -11 +- 15 (N = 14).

Model-independent estimate (M): phase of sum_f tf_4000(f) * conj(tf_1200(f)) at equal f, same direction; delta
cancels exactly. Error from bootstrap over f; coherence = |sum| / sqrt(sum|a|^2 sum|b|^2); p from random phases.

| band (Hz) | 4000 vs 1200, up | 4000 vs 1200, down | both dirs | control: down vs up, 1200 | control: down vs up, 4000 |
|---|---|---|---|---|---|
| 33.9-34.3 (n 9) | -105 +- 49, coh 0.27, p 0.50 | -7 +- 22, coh 0.55, p 0.06 | -19 +- 26, p 0.13 | -18 +- 27, p 0.15 | -53 +- 24, p 0.10 |
| 33.8-34.4 (n 13) | -115 +- 57, coh 0.24, p 0.55 | -1 +- 32, coh 0.43, p 0.23 | -14 +- 43, p 0.32 | -19 +- 29, p 0.17 | -54 +- 27, p 0.12 |
| 33.6-34.5 (n 19) | -122 +- 31, coh 0.37, p 0.16 | 0 +- 34, coh 0.42, p 0.22 | -29 +- 49, p 0.43 | -17 +- 29, p 0.15 | -51 +- 25, p 0.11 |

- Between blocks: up and down disagree by ~110 deg; the cross pairs (4000 up vs 1200 down, 4000 down vs 1200 up)
  give +47 and +26 deg with coherence ~0.2; p >= 0.06 in the three bands above. In the narrowest band tried
  (33.95-34.25, n 7) the down pair reads -8 +- 13 deg, coherence 0.77, p 0.02, while the up pair reads -108 +- 71,
  p 0.77.
- Controls (same V_dc, down vs up, expected 0): individually p 0.10-0.17, phases -18 and -53; pooled over both
  blocks -31 +- 21 deg with p = 0.02-0.03 in every near-line band. A pure free line predicts random phase here, so this
  is weak evidence (one statistic, ~40 pair/band combinations looked at) for some part that keeps its phase against
  the drive, 30 deg off the expected 0. Not enough to call a driven response; worth a dedicated test.
- **Best estimate: the between-block phase difference is not measured.** No coherent driven response is established
  in either block. If a number is wanted: -19 +- 26 deg (33.9-34.3 Hz, both directions), but with p = 0.13
  against random phases and up/down inconsistent, it must not be read as "no flip".
- Off the line (32.0-33.4 Hz) the same statistic gives -115 +- 19 (up, p 0.01) and -9 +- 28 (down), controls -179 and
  -35; with ~30 pair/band combinations tried, one p = 0.01 is expected by chance. A delay scan of the coherent mean
  over 32-33.4 Hz shows no maximum above the incoherent level by more than 2.5x. No coherent off-resonance response.

## 4. Amplitude ratio and V_r

- Raw rms amplitude at the drive frequency, 33.8-34.4 Hz, both directions (M): V_dc 1200: 0.74 counts, V_dc 4000:
  0.49 counts; ratio 1200/4000 = 1.51 (68 %: 1.24-1.93; 33.9-34.3: 1.49; 33.6-34.5: 1.64). The fitted H_pk ratios
  (0.5-1.2 depending on leg and delta) are not usable.
- The same windows not driven at f give 0.54 and 0.57 counts (ratio 0.94). So the ratio is dominated by the free
  line, and the null-subtracted driven power is +0.26 +- 0.14 (1200) and -0.08 +- 0.08 (4000) counts^2: neither is a
  detection, so the driven ratio is undefined.
- (D) No V_r statement is supported. Conditional only: IF the block-0 excess (1.9 sigma) is a real driven response
  and block 1 is below its limit, then |A_1200/A_4000| > 1, i.e. |1200 - V_r| > |4000 - V_r|, so V_r > 2600 counts
  (nearer 4000 than 1200); between vs above 4000 is undecided without the phase. Had the ratio been a driven ratio near 1, it would allow both V_r ~ 2600 (between,
  with a flip) and |V_r| >> 4000 (outside, no flip); only the phase separates them, and the phase is unmeasured. A
  V_dc-independent free line also gives ratio ~1. The STATUS line "amplitudes ~equal between blocks (D: hints V_r
  between 1200 and 4000)" should be removed.
- What the run does give (D, rough): a limit on the coupling, driven amplitude < ~0.02 (1200) / ~0.01 (4000) LES_PIT
  counts per V1 count near the line, with 40 counts AC. A larger AC amplitude or longer dwell is needed; Molly's call.

## 5. Other findings

Should-fix:
- `fit_all`/`summarise`: compare the peak with free_amp at the peak frequency (and its distribution, not the leg
  median), and report raw sig_amp. Add a null fit (schedule against undriven data) to the standard output.
- selftest does not cover this case: its free line (25) is comparable to the driven peak; here the driven part is at
  most a fraction of the line. A selftest with zero drive coupling must return "no detection".
- 3 s settle: ring-up time is Q/(pi f0) = 4.7 s at Q 500, 1.8 s at Q 190; the previous step's transient is inside
  the window at high Q (A: Q unknown).
- `free_amp` baselines are at V_dc = 0 and silently drop the first window (starts before the file with d_sig < 0;
  47 of 48 used). The during-run null (drive > 0.3 Hz away) is the better reference and agrees with it here.
- The proposed interleaved sweep (STATUS "Next") will not help by itself: the limit is the free line (~1 count, phase
  random from window to window) against a driven response < 0.3-0.7 counts. It needs more drive, or many repeats at a
  few fixed frequencies averaged coherently against V1_OUT_DQ (the free line averages down as 1/sqrt(N)).

Minor:
- `DS_DEFAULT = +3.7` and g2_sens.py's "+3.7 s (STATUS value)": f3_20261104/README says OUT_DQ is the later one, so
  LES - OUT_DQ would be -3.7 s, not +3.7 (D; sign conventions of the two analyses not cross-checked on data).
- README Method says weights are "inflated where coherence is low"; with chi2_red 0.02-0.08 the absolute scale is
  off by ~5x, so "+-" values from the covariance should not be quoted.
- README says the free line is at 33.6 Hz; in this run it is at 33.9-34.2 Hz (33.6-33.7 only in bursts).

## Could not check / skipped

- G0 edge timing (the +0.05 s and -0.19 s offsets) was not re-derived; I used the README values. The conclusions above
  do not depend on them (null tests and equal-f cross phases are delay-independent).
- SUM channel and the 2f search were not re-run. YAW only through the null-percentile test.
- Side-camera analysis not reviewed (read its README only).
- The front-end timestamp question (LES vs OUT_DQ) cannot be settled from these files.
- Whether the small block-0 excess near 34.3 Hz is real: needs new data.
- No hardware, no NDS, no ssh; g1.py and g0_plot.py were not run (they overwrite outputs).
