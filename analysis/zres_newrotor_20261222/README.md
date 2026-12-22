# New (no-sail) rotor: the CTR-driven resonance, 2026-12-22

Is the 33.34 Hz line the CTR drives the vertical (z) mode? Figure `zres_newrotor_20261222.png` (gitignored; regenerate with
`python3 analysis/zres_newrotor_20261222/zres_fig.py`). Data: Dropbox `spinup/2026-12-22/zres_newrotor/` (worker2 lock-in
tables of the interleaved sweep, FE 1482018602-1482019362, and the undriven LES survey). Runs: `apparatus_log.md` 2026-12-22.
Labels: M measured, D derived, A assumed. **Interpretation not approved; not reviewed.**

## Result (PIT; YAW agrees in the worker2 fits)

| | V_dc 1200 | V_dc 4000 |
|---|---|---|
| f0 (Hz) | 33.357 ± 0.006 | 33.332 ± 0.004 |
| Q | 260 ± 25 | 213 ± 10 |
| peak (counts at amp 602) | 2.96 | 6.84 |
| χ² / dof | 72 / 70 | 106 / 70 |

Fit (D): complex driven oscillator plus a constant complex background, least squares on Re and Im, both sweep directions,
weights = undriven lock-in level at each frequency, several starting points (a single start found a false minimum).

- **f0 shift 4000 − 1200: −25 ± 7 mHz** (D). Across fit choices (no weights / median / p95 weights, with or without the
  background) it stays negative, −20 to −37 mHz. Worker2's unweighted fit without background: −20 ± 13 mHz.
- The background is needed at V_dc 4000 (χ²/dof 1.5 with, 2.8 without) and is about 4× larger at 4000 than at 1200 (0.63 vs
  0.16 counts) (M/D): a non-resonant response that scales with V_dc, i.e. a force, not electrical pickup. Its origin (another
  mode, e.g. the 33.4-34.0 Hz one) is not established.

## Why it looks like z (panel d), and what that rests on

A DC pull from the CTR softens a vertical spring: Δf = −f0 C″ Δ(V²) / 4k (parallel plate, CTR disk r 0.58 mm, k = m(2πf0)²
= 0.307 N/m with m 7 mg, M). For 1200 → 4000 counts the design gap 0.37 mm predicts **−25 mHz**, the measured value; the
measurement allows a gap of 0.34-0.41 mm (D).

Assumptions (A): 0.0125 V/count on V1 (measured only on V2-V4; at 0.0134 the prediction is 15 % larger); V* = −300 counts
(model-dependent; −100 to −900 changes the prediction by about ±20 %); parallel-plate C″ with no fringing; the shift comes
from z stiffness only. A tilt mode would also soften, by an amount set by the off-axis pull, which was not modelled.

## Not shown by this figure

- That the motion is vertical: the LES cannot separate z from tilt. The side camera would.
- Why the undriven clump (panel c, 33.4-34.0 Hz) sits 0.1-0.6 Hz above the driven f0 and shows no driven response.
