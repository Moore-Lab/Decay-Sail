# Governor vs no governor at 0.48 Hz: 12-18 governed night, 12-19 day block, 12-19/20 interleaved night

All M/D, not reviewed. Interpretations: not approved.

Data (Dropbox `spinup/`): `2026-12-18/laser/night_gov048` (governed, 35 coasts, stopped 03:52 on a watchdog trip),
`2026-12-19/laser/day_nogov` (no governor, 86 coasts), `2026-12-19/laser/night_govpat` (`--gov-pattern`, period 8: governor
on×4/off×4 pairs, laser off,on,on,off, alternating order; 80 coasts, every laser × governor × order cell 5 pairs; wdog 1.0, no trips).
Readout: `python3 coasts.py KEY` (KEY 1218, 1219d, 1220n; the `scatter_budget_20261218/s1_tracker.py` per-coast γ, 0.47 Hz phase
fit from field-off + 20 s to coast end − 5 s; reproduces the earlier scratch run exactly for 1218), then `python3 pairs.py`.

Δγ = γ(−) − γ(+) per pair (µHz); laser effect = on − off; scatter = residual sd (dof-corrected); speed term on
df = f_mean(−) − f_mean(+).

| Run | Pairs | Pair df sd (mHz) | Laser effect, no correction | sd | Laser effect, speed term | sd | speed slope (µHz/Hz) |
|---|---|---|---|---|---|---|---|
| 12-18 governed night | 17 | 0.43 | +3.74 ± 1.28 | 2.63 | +1.95 ± 1.31 | 2.26 | −3910 ± 1550 |
| 12-19 day, no governor | 43 | 10.6 | +6.96 ± 1.53 | 5.01 | +5.44 ± 0.85 | 2.74 | −398 ± 40 |
| 12-19/20 governor on | 20 | 0.57 | **+6.51 ± 1.26** | 2.82 | +4.09 ± 1.73 | 2.63 | −2970 ± 1540 |
| 12-19/20 governor off | 20 | 11.2 | +7.38 ± 2.47 | 5.52 | **+5.73 ± 1.26** | 2.77 | −427 ± 58 |

Joint fit, 12-19/20 (40 pairs; laser, governor, laser×governor, order, speed term on governor-off pairs only): laser (gov off)
+5.72 ± 1.29, **laser×governor +0.79 ± 1.81**, order +0.10 ± 0.90, sd 2.84. Without the speed term: laser×governor −0.86 ± 2.80, sd 4.43.

Reference nights (speed-corrected, 52 pairs, earlier pipeline): 12-04 +5.84 ± 0.75 (sd 2.71), 12-06 +5.39 ± 0.70 (2.52),
11-27 +4.69 ± 0.74 (2.64), 11-28 +6.36 ± 0.68 (2.43).

Observations
- No laser×governor difference on the interleaved night: +0.8 ± 1.8 (M).
- Uncorrected, governed pairs have about half the scatter of ungoverned ones (2.6-2.8 vs 5.0-5.5), and about the same as the
  best speed-corrected ungoverned nights (M).
- Order term ≈ 0 in every fit (M). worker2's quick fit split by order (+2.6 vs +7.6) is not reproduced.
- worker2's quick fit for the governed pairs on 12-19/20 gave +4.28 ± 1.30; this readout gives +6.51 ± 1.26. Not traced
  (different per-coast fit; not compared).
- On both governed nights the speed slope on df_mean is 7-10× the ungoverned one (−3910 ± 1550, −2970 ± 1540 vs −398/−427 µHz/Hz).
  **Traced (`speed_term.py`, `speed_term.png`, M/D):** f_mean is the mean rate over the ~395 s fit window, so a coast that decays
  faster has a lower f_mean: d f_mean/dγ = −f·T/2 = −0.094 mHz per µHz (D). On governed pairs the start speeds agree to 0.36-0.39 mHz,
  so most of df_mean comes from Δγ itself: df_mean − df_start vs Δγ has r = −0.94 / −0.92 and follows the expected −0.094 line
  (figure row 1). The f_mean "speed term" then partly fits Δγ against itself and absorbs part of the laser effect.
  With the speed term on the start speed instead (df_start = f_start(−) − f_start(+), phase-fit rate at the window start):

  | Run | No term | Term on f_mean | Term on f_start (slope µHz/Hz) |
  |---|---|---|---|
  | 12-18 governed | +3.74 ± 1.28 | +1.95 ± 1.31 | +3.91 ± 1.33 (+1305 ± 1903) |
  | 12-19/20 governor on | +6.51 ± 1.26 | +4.09 ± 1.73 | +6.47 ± 1.26 (+1766 ± 1676) |
  | 12-19/20 governor off | +7.38 ± 2.47 | +5.73 ± 1.26 | +5.94 ± 1.30 (−418 ± 59) |
  | 12-19 day, no governor | +6.96 ± 1.53 | +5.44 ± 0.85 | +5.69 ± 0.87 (−386 ± 41) |

  Governed: no significant start-speed slope; the uncorrected number stands. Ungoverned: the slope is the same on either speed and
  the f_start version reads 0.2-0.25 µHz higher (the same effect, diluted by the 11 mHz start spread). D, not applied: the earlier
  nights' speed-corrected numbers (method B, d_f_mean) carry the same small bias.
- Earlier nights refitted with the start-speed term (`earlier_nights_speed.py` -> `earlier_nights_speed.csv`, from the
  `scatter_budget_20261218` pair tables; the f_mean column reproduces the numbers above) (M):

  | Night | Pairs | No term | Term on f_mean (old) | Term on start speed | sd old / new |
  |---|---|---|---|---|---|
  | 11-27 | 52 | +5.99 ± 1.58 | +4.69 ± 0.74 | +4.97 ± 0.77 | 2.64 / 2.75 |
  | 11-28 | 52 | +7.16 ± 1.36 | +6.36 ± 0.68 | +6.64 ± 0.69 | 2.43 / 2.49 |
  | 12-04 | 52 | +5.92 ± 1.32 | +5.84 ± 0.75 | +6.06 ± 0.77 | 2.71 / 2.78 |
  | 12-06 | 52 | +5.56 ± 1.39 | +5.39 ± 0.70 | +5.55 ± 0.72 | 2.52 / 2.61 |
  | 12-17/18 (1 Hz, governed) | 26 | +2.68 ± 0.88 | +2.66 ± 0.90 | +2.66 ± 0.90 | 2.29 / 2.29 |

  At 0.48 Hz the start-speed version reads +0.16 to +0.28 µHz higher and its scatter is 0.06-0.11 higher (part of the old
  scatter reduction was the f_mean term fitting Δγ against itself) (M/D). Speed slopes −358 to −445 µHz/Hz on start speed.
- 12-18 night: no time-clustered pair residuals (−3.3 to +4.5 µHz over 23:09-03:44); Molly recalls a disturbance outside the
  lab that night, time not yet known.

Files: `speed_term.py` + `speed_term.png` (speed-term check), `earlier_nights_speed.py/.csv`, `coasts_s1_{1218,1219d,1220n}.csv`, `pairs_{1218,1219d,1220n}.csv`. `cache/` is gitignored.
