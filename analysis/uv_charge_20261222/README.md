# UV LED and the rotor charge, new rotor, 2026-12-22

Figure `uv_charge_20261222.png` (gitignored; `python3 analysis/uv_charge_20261222/uv_fig.py`). Data: Dropbox
`spinup/2026-12-22/charge_newrotor/uv` and `uv2` (raw FE h5). Runs and LED settings: `apparatus_log.md` 2026-12-22.
Labels: M measured, D derived, A assumed. **Interpretation not approved; not reviewed.**

Indicator (D): V1 driven at 33.34 Hz, amp 400, V_dc stepped 1000/4000. Force ∝ (V_dc − V*), so the ratio
rho = A(4000)/A(1000) moves if the charge (V*) moves; a gain change scales both levels and leaves rho alone.
Lock-in from the raw data, windows ≤ 10 s, first 4 s of each level dropped, AC ring-up and AC-off windows dropped.

| | YAW rho | PIT rho |
|---|---|---|
| Run 1, before UV | 2.79 ± 0.02 | 2.74 ± 0.04 |
| Run 1, after UV | 3.23 ± 0.06 | 3.01 ± 0.13 |
| Run 2, before sham | 3.32 ± 0.07 | 3.05 ± 0.07 |
| Run 2, after sham, before UV | 3.38 ± 0.05 | 3.27 ± 0.10 |
| Run 2, after UV | 3.36 ± 0.06 | 3.08 ± 0.13 |

(mean ± standard error of n = 4 pairs each, M/D)

Observations:
- Run 1: rho rose by 0.44 (YAW) across the UV.
- Run 2: no change across the UV (YAW −0.02 ± 0.08). The sham interval, where nothing was switched, moved PIT by
  +0.22 ± 0.12.
- The run 2 baseline (3.32) is already above the run 1 end value (3.23).
- The earlier filament run, where the filament did not work, also rose (2.69 → 3.17, worker2 summary).

So rho drifts upward by ~0.4 over tens of minutes with no working source. The run 1 rise cannot be told apart from
that drift. A second reading, that UV moved the charge to an equilibrium in run 1 and found nothing left to move in run 2,
is not excluded (A). The LED was also flashed before run 1 for an unknown time (event log).

The amplitude at both levels fell across each UV period (YAW, M: run 1 −24 % at 1000 and −6 % at 4000; run 2 −7 % and
−9 %). In run 2, where the ratio held, that is a common change, not a charge signature. The sham was not compared
the same way. Cause not established. LED times are typed (±~5 s).
