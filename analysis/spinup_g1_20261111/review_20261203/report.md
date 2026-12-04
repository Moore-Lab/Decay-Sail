# Independent re-derivation: G1 pulse test, 2026-12-03 vs 2026-11-11 (reviewer, 2026-12-03)

Blind to the other 12-03 analysis. Scripts here: `common.py` (loading, FE->host timing), `integ.py` (trap + per-pulse a),
`compare.py` (11-11 reproduction, sensitivity), `checks.py`, `pushmap.py` (extra checks). `run.py` is an abandoned first
attempt (polynomial trap, diverged) and is not used. Outputs: `pulses_*.csv`, `null_*.csv`, `summary_table.csv`, `integ_out.txt`.

## Method (derived)
- Field-on windows from `out_dq.npz` (measured), mapped FE->host by a linear fit (FE clock runs 1.00120x host on both nights;
  write->landing delays span 120-123 ms = one 8 Hz tick). Minimum latency 17 ms and camera frame lag 10 ms are ASSUMED;
  shifting by +-20 ms changes per-pulse a by 0.004 (11-11) / 0.001 (12-03) rad/s^2 rms.
- Trap: non-parametric F(theta) (hat functions every 1.5 deg) + linear damping, fitted in integral form (no differentiation)
  on field-off windows only. Damping is consistent with 0 on both nights (|gamma| < 0.004 /s).
- Per pulse: constant a over the measured field-on window, +-1 s of data each side, trap fixed.
- Null: same fit with fake 0.25 s pulses in field-off windows between the real pulses.

## Per-pulse a (rad/s^2), measured -> derived
| cell | n | 12-03 rms | 12-03 max | 11-11 rms | 11-11 max | ratio 11-11/12-03 (68 %) |
|---|---|---|---|---|---|---|
| A 800 | 9 | 0.040 | 0.096 | 0.338 | 0.662 | 8.6 (6.0-14.8) |
| B 800 | 8 | 0.033 | 0.059 | 0.145 | 0.230 | 4.5 (3.5-6.0) |
| C 800 | 8 | 0.037 | 0.065 | 0.273 | 0.547 | 7.5 (5.2-10.1) |
| A 1600 | 9 | 0.115 | 0.200 | 0.486 | 0.906 | 4.2 (3.3-5.5) |
| B 1600 | 8 | 0.153 | 0.282 | 0.429 | 0.807 | 2.8 (2.1-3.7) |
| C 1600 | 8 | 0.181 | 0.260 | 0.738 | 1.383 | 4.1 (2.9-5.2) |
| all 800 | 25 | 0.037 | 0.096 | 0.268 | 0.662 | 7.4 (5.9-9.2) |
| all 1600 | 25 | 0.151 | 0.282 | 0.564 | 1.383 | 3.7 (3.0-4.4) |

Null rms: 12-03 0.009 (held-out trap 0.013); 11-11 0.031 (held-out 0.095, one outlier). Tonight's 800-count response is
3.7-4.5x the null per cell; 1600 is 13-20x. Ratios are noise-subtracted; bootstrap over pulses within a cell.

## Level scaling (derived)
- 12-03: rms(1600)/rms(800) = 4.2 (68 % 3.5-5.1); time-resolved push map 4.3. Consistent with V^2.
- 11-11: 2.1 (1.7-2.6); push map 2.2. Published 2.04. Not V^2.
- So the night-to-night factor depends on level: about 7 at 800, about 3.6 at 1600. There is no single factor.

## Extra checks (not asked for)
- Time-resolved push map (m = 8 + 16, shifts 0/-15/+15 deg ASSUMED, uses theta(t) during the pulse so the motion-averaging
  of fast pulses is accounted for): Frms 12-03 0.059 (800), 0.256 (1600), null 0.006; 11-11 0.415, 0.918, null 0.018.
  Ratio 7.0 (95 % 5.4-8.9) at 800, 3.6 (95 % 3.1-4.0) at 1600. Per-electrode ratios overlap (A 7.7/3.6, B 4.6/4.3, C 8.0/3.9).
- Work check (energy change / angle swept, independent of the trajectory fit): vs fitted a, corr 0.98 slope 0.97 (12-03),
  corr 0.96 slope 1.04 (11-11).
- Injection: nonlinear-simulated a = 0.040 / 0.150 added to quiet 12-03 windows is recovered as 0.0396 +- 0.0007 / 0.149 +- 0.003.
- Model-free swing-amplitude change per pulse (deg rms): 11-11 0.94 (800), 1.85 (1600); 12-03 0.19, 1.19; free-swing null 0.03.
  Same direction; not a clean ratio (turning-point stiffness and pulse phase differ between nights).

## Reproduction of 11-11
Against the published `joint` column: corr 0.98, slope 0.94, rms difference 0.089 rad/s^2, signs 40/40 where |a| > 0.1.
Against the published trajectory column: corr 0.92, rms difference 0.19, the same as the published spread between its own two
methods (0.19, corr 0.93). My overall rms 0.442 vs published 0.460 / 0.466.

## Caveats
- Angle ranges differ (125-193 deg tonight, 168-267 on 11-11; rest centre moved ~50 deg). The comparison ASSUMES the push
  pattern repeats every 45 deg. In the 170-195 deg overlap tonight's 1600 pulses are also 3-5x smaller (few pulses).
- Only front-end output counts were checked (plateaus 800/1600 on both nights, measured). Voltage at the electrodes was not.
- 11-11 was AC-coupled (<= 15 % on a); 11-11 trap is poorly constrained outside 180-252 deg (my 1.0 deg-knot variant changes
  its 800 rms from 0.27 to 0.44; other variants within 0.08).
- Each night has one 0.375 s pulse (zero write one tick late); its measured length is used.
- 8-9 pulses per cell: per-electrode ratios are not distinguishable from each other.
- No constant from DECISIONS.md is used (counts only). No cause is inferred.

Verdict: all three electrodes weaker than 11-11; see handback.
