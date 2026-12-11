# Can LES give the rotor angle in the front end? (gate G2 of the ≥ 1 Hz plan, 2026-12-11)

Plan: `y1rds_model_change_commutation.md`, revision 2026-12-11. Data: night run 12-04/05 (beam on, level 3200,
`alt-order` bdda0a7), Dropbox `spinup/2026-12-04/laser/nd2_alt_420_L3200_cbm/` (`fe/` LES PIT/YAW/SUM and OUTS V1–V4
OUT_DQ at 1024 Hz; `tracker/blob_live_gps1480449967.csv` at 50 fps). Mac only, no hardware.
Labels: M measured, D derived (from M by these scripts), A assumed. **Interpretations not approved.**

## Result (short; observed, interpretations not approved)

- **Drive off (coasting): LES follows the angle.** R² 0.91–0.97 on all 19 coasts sampled through the night (D).
  A Kalman filter that knows the trap, run on LES alone, tracks the angle to **1.4–2.1° rms** once locked. That
  holds with a map fitted on another coast of the same direction, up to **13 h** earlier (D). Errors are taken
  modulo 180°. That is harmless for the 45°-periodic push map, but not for the 360°-periodic trap or the governor's
  barrier logic, which would need the branch from the camera.
- **Drive on (spin-up): the drive-off map does not describe LES.**
  - Its R² is negative in every 4 s window, including near target (~0.5 Hz) with the field still on (D).
  - The total LES variance is unchanged with the field on (sd 223–247 on vs 227–244 off).
  - A map fitted on the field-on data itself does well in some quiet stretches (last 10 s before field-off: O52 0.98)
    and poorly while pumping (whole spin-up 0.05–0.27).
  - Refitting the clock offset inside the field-on window (±1 s) does not recover it (best 0.14–0.37). So it is not a
    timing misalignment within ±1 s.
  - What fits the observations: the LES-to-angle relation itself changes while the field pushes, and changes with the
    push pattern. A field-dependent rotor position is one possibility (A). Not separated: a mode excited by the
    pushes; lines of the residual that are harmonics of the changing rotation rate.
  - Not yet done: regressing LES on the commanded voltages with correct timing (the `brake_*.csv` write times are on
    the tracker's clock; the OUT_DQ regression above is vulnerable to the 3–4 s DQ timestamp disagreement in STATUS).
- **Consequence (interpretation, not approved):** LES is not a ready in-loop angle sensor during spin-up. It might
  become one if its dependence on the commanded voltages can be modelled (open, uncertain). The camera angle through a
  fast path (route A: worker2 → DAC → ADC) does not depend on this.

## Numbers

| test | result (D) |
|---|---|
| Clock: FE − host offset vs time, 19 coasts | rate −1.228 ms/s (PIT), −1.227 (YAW); known FE drift +1.233 ms/s fast. Per-coast residual rms 84 ms; split by direction (+ ≈ +70 ms, − ≈ −90 ms), unexplained |
| PIT vs YAW | correlation 0.98; residuals correlated 0.79. LES is effectively one signal |
| Map (8 harmonics of θ, PIT+YAW), own coast | R² 0.946–0.983 |
| Kalman filter (θ, ω; trap α(θ) − cω fitted from the tracker; σ_a 0.5 rad/s²; 128 Hz) restarted every 30 s, 40 s runs | O01→O52 (+, 6.5 h) lock 11/11, 2.1° (worst 2.8°); O01→O104 (+, 13 h) 9/11, 1.7°; O02→O03 (−) 11/11, 1.4°; O97→O104 (+, 40 min) 6/11, 5.1° (unexplained); across directions (O01→O03, O02→O01) 5–6/11, 5–6° |
| Same, constant-speed filter (no trap) | loses lock even on simulated noise-free LES: the speed varies 120–205°/s within a turn |
| Field-on spin-ups (before O04, O03, O52, O51), drive-off map | R² −0.4 to −1.1; residual sd 263–349 vs 45–56 drive-off; V2–V4 (linear + square) explain 0.6–1.8 % |
| Field-on, map fitted on the field-on data itself | whole spin-up R² 0.05–0.27; last 10 s 0.31 / 0.60 / 0.98 (O04 / O03 / O52); first 10 s after field-off 0.98 |
| Field-on, clock offset refit inside the window (±1 s) | self-map R² 0.048→0.139 (O04, +940 ms), 0.268→0.373 (O03), 0.169→0.265 (O52), 0.128→0.243 (O51); best shifts sit near the scan edge. Coast map, sliding 4 s windows: R² −0.1 to −3.1 throughout, also at 0.47–0.50 Hz near field-off, except O03's last window (+0.33) |
| Residual spectrum | field on: lines 0.75, 1.75, 2.5, 3.25, 4.0, 4.75 Hz (O04), 1.0, 1.75, 2.75, 3.5 … (O03); rms 200–220. Field off: rms 31–34, lines incl. 33.5 Hz (the T0 candidate) |

## Not checked

- Speeds above 0.5 Hz (no data). At 1 Hz the 2f and 4f angle lines (2, 4 Hz) would sit among the field-on comb lines.
- Modelling the disturbance as a driven mode in the filter. If it is a mode the pushes drive, a filter with that
  mode might separate it: research, uncertain.
- Start-up from the camera angle (each run here started at the tracker's angle and speed).
- Beam-off nights have no usable LES.

## Scripts

`les_common.py` (loaders), `fit_offset.py` (clock offset scan, centred on the drifting FE clock), `night_stability.py`
(→ `night_stability.txt/.json`), `ekf.py` (constant-speed filter, fails), `ekf2.py` (trap-aware filter),
`multistart.py` (acquisition vs tracking), `drive_on.py`, `drive_on_self.py`, `drive_on_align.py`; `invert.py` (per-sample inversion,
abandoned: LES is one signal, so the inversion is ambiguous). `*.npz` outputs are scratch.
