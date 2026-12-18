# Looking for the ~12.8 Hz mode behind the drag peaks (12-17 free coast from 1 Hz)

Labels: M measured, D derived, A assumed. **Not reviewed; interpretations not approved.**

Data (M): Dropbox `spinup/2026-12-17/coast_1hz/fe/` (LES PIT/YAW/SUM, PD at 1024 Hz, FE 1481619300-1481622800, fetched 12-18 by
the worker2 session) and the tracker csv in `coast_1hz/tracker/`. FE-host offset −315944593 s (live pair near 23:30; drift
1.23e-3 s/s, so ±3 s over the window; irrelevant at 8 s resolution). Script: `mode128.py OUT_PNG`.

## Result (D)
- LES PIT/YAW/SUM spectrograms (8 s windows) over 0.97 → 0.44 Hz show only the rotation-harmonic comb k·f. **No line stays
  at 12.8 Hz**, and no harmonic grows as it passes 12.80 or 12.93 Hz: harmonic amplitude at 12.70-13.0 Hz is 0.9-1.0× its value
  at 11-12.3 and 13.4-15 Hz in all three LES channels; binned at 0.1 Hz there is at most a ~1.3× bump at 12.95-13.0 Hz (notes figure).
  The PD monitors laser power only; it does not see the rotor.
- So the motion behind the drag peaks is not clearly seen by LES (x/y position, total light).
- The 12-04 side-camera search (`../t0_fz_20261204/`) also found no 12.8 Hz motion (vertical, at rest).

## Open (A)
An internal rotor mode would have to move in a way LES and the side camera miss (e.g. tilt toward the camera). Alternative: an
external disturbance at ~12.8 Hz (vibration or field) acting on the rotor's k-th harmonic; that would give a slow beat torque near
k·f = 12.8 Hz that can speed up as well as slow down. The free-coast local γ does dip below baseline just before several peaks
(e.g. 0.908 Hz). Neither is tested.
