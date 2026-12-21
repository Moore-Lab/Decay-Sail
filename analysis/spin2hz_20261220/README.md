# Spin-up toward 2 Hz and free coast from 1.88 Hz, 2026-12-20 (laser off)

Data: Dropbox `spinup/2026-12-20/spin2hz/` (worker2 driver `spin2hz_go.sh`; run log, govern csv, tracker
`tracker/blob_live_gps1481829256.csv`, video). worker2's own write-up: `SPIN2HZ_RESULT.md` in that folder.
Readout: `python3 coast.py` (this folder; writes `coast_*.csv`, `coast_spin2hz.png`). All M/D, not reviewed.
Interpretations: not approved.

## Run (M, from the run log and govern csv)
- Spin-up to 0.5 Hz (night recipe, level 3200) on target 14:15:23; governor (level 1600, PBAND 0.15, FTARGET 2.0,
  WCAP 790 deg/s) from 14:15:26: 0.51 -> 1.05 (30 s) -> 1.30 (60 s) -> 1.69 (120 s) -> 1.88 Hz (340 s).
- 14:21:08 the block's speed cap tripped (one OMEGA sample 791.4 > 790 deg/s at a mean rate of 677 deg/s); outputs off as
  designed. Free coast 14:21:09-16:08:04, 1.883 -> 0.397 Hz, 6262 turns, 0 dropped, ncc median 0.937.

## Damping vs speed (`coast_bands.csv`, figure top)
γ = −d ln f/dt; linear fit of ln f per band; "median local" = median of the 15-turn local γ (less sensitive to peaks).

| f (Hz) | 0.40-0.45 | 0.45-0.50 | 0.50-0.55 | 0.55-0.60 | 0.60-0.70 | 0.9-1.0 | 1.1-1.2 | 1.3-1.4 | 1.5-1.6 | 1.7-1.8 |
|---|---|---|---|---|---|---|---|---|---|---|
| γ band fit (µHz) | 298.0 ± 4.0 | 268.8 ± 3.3 | 251.1 ± 1.7 | 242.7 ± 1.4 | 237.3 ± 3.3 | 233 ± 9 | 212.2 ± 1.6 | 210.1 ± 0.9 | 211 ± 17 | 213 ± 19 |
| median local | 297 | 268 | 251 | 242 | 235 | 222 | 211 | 209 | 212 | 211 |

- Between the peaks the damping falls from ~298 µHz at 0.42 Hz to ~210 µHz at 1.1-1.8 Hz and is flat from 1.1 Hz up (M).
- Over 0.43-0.97 Hz the 12-17 free coast from 1 Hz overlays this one (figure, orange): same baseline, same peaks (M).

## Drag peaks (`coast_strong_peaks.csv`, `coast_peaks.csv`, `coast_peaks_control.csv`)
- Strong peaks (15-turn local γ > 1.6× the median within ±0.05 Hz) at n·f = 12.78-12.81 Hz for n = 10, 12, 13, 14, 15, 17, 18
  (f = 1.278, 1.065, 0.983, 0.914, 0.854, 0.753, 0.711 Hz), and n = 8 at n·f = 12.72, n = 7 at 12.85 (noisier above 1.4 Hz) (M).
  Height 1.7-3.6× the nearby median. n = 10 and n = 12 are new (above the 12-17 coast's range).
- Second members of doublets at 1.078 (12·f = 12.93) and 1.619 (8·f = 12.95), as on 12-17 (12.91-12.93) (M).
- Two strong peaks that are **not** at 12.77/n: **1.704 Hz** (2.98×) and **1.491 Hz** (3.54×). 1.704 = 12.78 × 2/15; 1.491 × 17/2 =
  12.67, so it does not fit a half-integer series cleanly (D). Unexplained.
- Test against controls (5-turn local γ max within ±0.004 Hz of the predicted f over the median 0.01-0.04 Hz away): 0.66-1.4 Hz,
  at 12.77/n median 2.45 vs control (midway, 12.77/(n+½)) ≤ 1.47; below 0.64 Hz (n ≥ 20) 1.11 vs 1.08: no peaks seen below 0.64 Hz,
  as on 12-17 (M). Above 1.4 Hz two of the "controls" land on the 1.70 and 1.49 peaks.
- Not seen: n = 9 (1.419), n = 11 (1.161), n = 16 (0.798) weak (1.4-1.9× in the 5-turn test) (M).

## Within-turn rate modulation (`coast_modulation.csv`, figure bottom)
Harmonics of the tracker angle at 1× and 2× the rotation, after a cubic in time, 30-s windows, as a rate amplitude.
- 1×: 51 deg/s at 0.40 Hz falling to a minimum of ~17 deg/s at 1.1-1.2 Hz, then rising to 29 deg/s at 1.88 Hz (M).
- 2×: rises steadily, 8.5 deg/s at 0.45 Hz to 27 deg/s at 1.88 Hz; as an angle amplitude it stays near 1.1-1.4° (M).
- D (not tested): a fixed angle error (as from viewing the dot's circle off-axis or off-centre) gives a rate amplitude ∝ f; a fixed
  angular torque profile gives ∝ 1/f. The 1× curve looks like the sum of both; the 2× like a fixed ~1.2° angle error. If so, most of the
  modulation above 1.2 Hz is in the angle readout, not in the rotor's speed. That is what tripped WCAP (a single 791 deg/s sample at
  a 677 deg/s mean).

## Noise vs speed at a fixed time window (2026-12-21, `notes_figs.py OUTDIR`; M/D)
- The 15-turn local γ above is 37 s of data at 0.4 Hz but 8 s at 1.88 Hz, so its scatter grows with speed even at a constant
  timing jitter (D). In fixed 30-s blocks, between the peaks (blocks > 0.012 Hz from a known peak), the robust scatter of γ is
  1-10 µHz in every 0.1 Hz band from 0.6 to 1.8 Hz, no trend; 28 µHz at 1.8-1.9 Hz (4 blocks, next to n = 7) (M).
- Turn-period jitter (robust sd about a 31-turn running mean): 0.10-0.15 ms at 0.55-1.35 Hz, 0.16-0.18 ms at 1.4-1.8 Hz,
  0.21 ms at 1.8-1.9 Hz (M). Cause of the ~1.5× rise not separated (fewer frames per turn: 125 at 0.4 Hz, 27 at 1.88 Hz, D).
- Notes page: `../notes_20261221/build_pages.py` (private claude.ai page "Free coast from 1.88 Hz").

## Open
- Identify the 1.49 and 1.70 Hz peaks; check the video at those speeds.
- For a 2 Hz hold: WCAP headroom (~900-950 deg/s) or a cap on a smoothed rate; not decided.
