# Free coast from 1 Hz, 2026-12-17 22:20-23:14 (+ direction, field off)

Data: Dropbox `spinup/2026-12-17/coast_1hz/tracker/blob_live_gps1481599212.csv` (governor G-c2 held 1.0018 Hz until 22:17:37;
tracker from 22:19:54, 161384 frames, 0 dropped). Readout: `analysis/linear_term_20261207/long_coast.py TRK 1797564000 T_END 1
REPO --fmax 1.0` (60 s windows, γ = −d ln f/dt). 2157 turns, 0.968 → 0.436 Hz in 3220 s.

γ by speed (µHz, mean ± sem of 60 s windows; M):

| f (Hz) | 0.45-0.48 | 0.48-0.51 | 0.51-0.54 | 0.54-0.57 | 0.57-0.66 | 0.66-0.81 | 0.81-0.90 | 0.90-0.96 |
|---|---|---|---|---|---|---|---|---|
| γ | 271.0 ± 1.9 | 259.6 ± 1.8 | 248.2 ± 1.4 | 240.8 ± 1.5 | 234.7-236.5 (±3) | 237-259, sem 13-27 | 219-224 (±2-4) | 216-266 |

- γ falls from 271 µHz at 0.46 Hz to ~235 at 0.6 Hz and ~220 at 0.8-0.95 Hz (M). At 0.48-0.51 Hz (259.6) it matches the 12-04/06
  coast nights (~258-263 at 0.485 Hz).
- 0.66-0.81 Hz: window γ scatter 5-15× larger than elsewhere — rotation through the 0.72 Hz mode (D: mode excited when the rotation
  rate is near it; not tested).
- A whole-coast fit df/dt = −a f − b does not describe it (b comes out ≈ 0 or slightly negative, a ≈ 246-254 µHz): γ is not a+b/f
  over 0.45-0.97 Hz (D).

Is the noisy band the 0.72 Hz mode? (`mode_check.py`, `turn_resid.py`)
- r_px (dot distance from centre) spectrum in 30 s windows: the only strong line follows the rotation rate (0.36-0.40 px
  wherever f_rot is); no separate line near 0.72 Hz grows when f_rot passes 0.72 (band 0.70-0.76 Hz: 0.002-0.006 px away from
  f_rot) (M). No sideways-mode signature seen in r_px; the leakage of the rotation line limits this test (D).
- Per-turn rate minus a smooth (7th-order) fit, rms per 120 s window: 0.25-2.4 mHz above ~0.65 Hz, 0.07-0.15 mHz below
  ~0.62 Hz, with slow (~2-3 min) wander (M). So the extra noise is not confined to 0.66-0.81 Hz: the rate wanders above ~0.65 Hz
  in general. Cause not identified. If real torque, ~1 mHz over ~150 s ≈ 1e-5 Hz/s, ~4× the expected laser effect at 1 Hz
  (≈2.6e-6 Hz/s) (D).
