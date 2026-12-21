# Governor at 1.40 Hz, 2026-12-20: direction asymmetry of the push

Data: Dropbox `spinup/2026-12-20/gov140_check/` (run a), `gov140_check_b/` (run b, 2026-12-21; worker2 `CHECK_RESULT.md`, `gov_dir_compare.txt`) and
`spinup/2026-12-20/spin2hz/govern_1797794124.csv`. Readout: `python3 accel.py; python3 lead_fit.py` (figure `lead_fit.png`).
M/D, not reviewed. Interpretations: not approved.

## Run a (worker2, M)
dir +1 run-up reached 1.406 Hz (lead 0.03,0.03, level 1600, PBAND 0.12, WCAP 950); dir −1 run-ups stalled at 1.12 and 1.18 Hz; the
dir +1 governor brake (1.39 -> 0.45 Hz, ~90 s) and the reversal worked. Coast O01 1.405 -> 1.324 Hz in 300 s (γ 204 µHz).
Earlier governed nights, by direction (worker2, M): equal at 0.48 Hz; dir −1 ~3× slower to target at 1.0 Hz; stall at 1.4 Hz.

## Push vs speed (`accel.py`, figure left)
df/dt at full level from a quadratic fit of the unwrapped angle in 4-s windows (M):

| f (Hz) | 0.65 | 0.75 | 0.85 | 0.95 | 1.05 | 1.15 | 1.25 |
|---|---|---|---|---|---|---|---|
| dir +1 (mHz/s) | 34.4 | 24.4 | 23.4 | 14.3 | 11.8 | 8.3 | 11.1 |
| dir −1 (mHz/s) | 13.0 | 15.6 | 7.6 | 10.0 | 1.9 | 0.1 | −0.5 |

- The dir +1 governor brake decelerates at the same rate as the dir +1 run-up accelerates, at every speed (M).
- dir +1 push also falls ~3× from 0.65 to 1.2 Hz (M); cause not known (timing, drive electronics or push map: not separated).

## Timing error for dir −1 (`lead_fit.py`, figure right)
D, assuming dir +1 is correctly timed: push(−)/push(+) = cos(8 · 360° · f · Δt) fits with |Δt| = 26 ms (ratio 0 at ~1.2 Hz).
So the NEG lead should be 0.03 − 0.026 ≈ +0.004 s, or 0.03 + 0.026 ≈ 0.056 s (the cosine cannot tell the sign). The first matches
the 0.0 s that `brake_offsets --c-assumed-by-motion 0.030,0.0` uses for negative motion; run b (`--gov-lead 0.03,0.0`) tests it.
Why the delay would depend on direction is not known.

## Run b, 2026-12-21 08:21-08:48 (`--gov-lead 0.03,0.0`, otherwise as run a; worker2 `CHECK_RESULT.md`, `gov_dfdt.txt`)
- M (worker2, checked here with `accel.py`): dir +1 reached 1.40 Hz (within 1 % at 83 s); dir −1 never did: O02 plateau 1.00-1.05 Hz,
  O03 1.01-1.03 Hz; the series stopped itself at O03 (governor short twice). Brake +1 1.32 -> 0.45 Hz in 150 s, reversals on target,
  no trips. Coasts: O01 +1 1.404 -> 1.323 Hz, γ 207 µHz (run a 204); O02 −1 1.044 -> 0.948 Hz, γ 240 µHz.
- df/dt at full level, `accel.py` (mHz/s, M):

  | f (Hz) | 0.65 | 0.75 | 0.85 | 0.95 | 1.05 | 1.15 | 1.25 |
  |---|---|---|---|---|---|---|---|
  | dir +1, lead 0.03 | 34.9 | 21.6 | 20.2 | 14.1 | 14.0 | 12.0 | 9.4 |
  | dir −1, lead 0.0 (O02) | 19.2 | 13.4 | 7.0 | 1.6 | 0.8 | – | – |
  | dir −1, lead 0.03 (run a, above) | 13.0 | 15.6 | 7.6 | 10.0 | 1.9 | 0.1 | −0.5 |

- D: lowering the NEG lead from 0.03 to 0.0 moved the −1 stall down (1.12-1.18 -> 1.00-1.05 Hz), so if timing is the cause the
  lead should go the other way (> 0.03). But the single-delay cosine model above does not fit both runs: with the optimum at 0.056 s,
  lead 0.0 would zero the push near 0.56 Hz, and run b still pushes 19 mHz/s at 0.65 Hz. So the lead is not the whole story; which
  NEG lead would reach 1.40 Hz cannot be predicted from these two runs. One run per lead.
