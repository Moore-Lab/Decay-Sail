# Nights at drive level 3200: 12-04/05 imaging beam on, 12-06/07 imaging beam off (laser effect, scatter, beam test)

Labels: M measured, D derived, A assumed. **Not reviewed; interpretations not approved.**

Run (M; worker2 drive session): `coast_series.py` (branch `alt-order` bdda0a7, pushed 12-05) with the 11-28 command
(`--spin-fast --coast 420 --pairs 52 --order alt --laser-pattern off,on,on,off --laser-on 1000 --laser-off 0 --laser-settle 30
--ncc-min 0.62`) plus `--level 3200 --c-assumed-by-motion 0.030,0.0`. Imaging beam **on** (~3 µW before the window, Molly 12-03).
First after the 12-01 knock and the 12-04 V1 steps. Field-off first 16:22:23 local (FE GPS 1480473350), last coast ended 05:43:19
(FE GPS 1480521044), series ended 05:48:28.

Data: Dropbox `spinup/2026-12-04/laser/nd2_alt_420_L3200_cbm/` (rclone check --one-way 0 differences; Basler AVI deleted locally
after the check). Readout tables: `readout/nd2_alt_420_L3200_cbm_full.csv` (104 rows) and `_interim_0113.csv` (69 coasts) in
the same folder (worker2 `~/wt_charge_out/`).

## Run health (M, drive session)
- 104/104 coasts on target, 52 pairs, laser off 52 / on 52 by coast, 0 readback mismatches; watchdog trips 0, monitor flags 0.
- Spin-ups: reversals median 43.4 s (30.1-82.9), same direction median 20.3 s (15.6-46.7); none > 120 s; > 60 s: O08, O28, O36,
  O56, O58, O68, O84 (spread over the night).
- Orbit centre 0.08-0.10 px from the post-knock baseline at the start, 0.13 px at the end (dy +0.04 px); A1 0.57-0.60 px.
- End state: laser 0, V1-V4 offset 0 / SW2R 768, rotor swinging ±92° after the final brake.

## Readout (M/D; `analysis/coast_length_20261130/readout_fixed_f.py` 6b7cc6a, run on worker2 by the drive session)
Δγ = γ(−) − γ(+) per pair; laser effect = mean Δγ on − off.

| method | pairs off/on | Δγ off (sd) | Δγ on (sd) | laser effect (µHz) | pair scatter (µHz) |
|---|---|---|---|---|---|
| **B** (linear, moved to 0.485 Hz) | 26/26 | −4.23 (2.49) | +1.73 (2.72) | **+5.96 ± 0.72** | **2.61** |
| A (quadratic at 0.485 Hz) | 23/20 | −3.87 (3.29) | +1.64 (3.71) | +5.51 ± 1.08 | 3.49 |
| B, pairs 1-26 (~16:20-23:00) | 13/13 | −4.20 (2.51) | +2.01 (3.28) | +6.21 ± 1.14 | 2.92 |
| B, pairs 27-52 | 13/13 | −4.26 (2.58) | +1.46 (2.12) | +5.72 ± 0.93 | 2.36 |

- Method A has no value for 9 coasts whose spin-up stopped below 0.485 Hz (O03, O06, O09, O12, O22, O63, O68, O86, O97).
- Night slope dγ/df −344 µHz/Hz; jackknife median 1.48 µHz; coast mean f 0.4495-0.4828 Hz.
- Pair-mean γ off 259.49, on 259.45 µHz (no laser heating seen). **γ rose from ~257.7 (pairs 1-26) to ~261.2 µHz (27-52),
  +3.5 µHz (~1.3 %), in both laser states; cause not checked (temperature, charge drift, spin-up times untested).**
- Interim at 69 coasts (01:14): B +5.73 ± 0.96, scatter 2.81.

Compared with earlier nights at the same readout (method B, `../scatter_deepdive_20261203/HANDOFF.md` table): 11-28 +6.24 ± 0.62,
scatter 2.24; 11-27 +4.92 ± 0.73, scatter 2.60. Tonight is within the errors of both. Several things changed at once (level 3200,
spin-up rule, imaging beam on, post-knock rotor), so this run does not separate the beam's effect; that needs a beam-off night at
these settings.

## Beam-off night 12-06/07 (same command, imaging beam off)

Run (M; worker2 drive session, Molly's go): identical command and branch, `--outdir ~/spinup/2026-12-06/laser/nd2_alt_420_L3200_cbm_beamoff`.
Imaging beam off by Molly before the start (LES_SUM INMON 2.3-2.4 vs ~11.9 on 12-04/05). No V1/CTR tests or bench work between the two
nights. Launched 20:14:30 12-06, series ended 09:33:31 12-07, final brake to 09:38:38. Side cam `loop_20261206_beamoff` (269 clips,
15 s every 180 s, from 20:14:02). Readout tables: worker2 `~/wt_charge_out/nd2_alt_420_L3200_cbm_beamoff_full.csv` (and interims
`_2303`, `_0658`); data not yet uploaded at the time of writing.

Run health (M): 104/104 on target, 0 trips, 0 monitor flags; reversals median 43.4 s (27.3-69.8), same direction 20.1 s (15.6-38.1),
> 60 s: O26, O30, O88, O92; orbit centre (−0.59, +0.12) at O01 to (−0.61, +0.18) px at O104 (baseline (−0.54, 0.00)); end state
laser 0, V1-V4 offset 0 / SW2R 768, rotor swinging ±80°.

| method B, γ at 0.485 Hz (M/D) | **12-06/07 beam off** | 12-04/05 beam on | off − on (D) |
|---|---|---|---|
| laser effect, on − off (µHz) | **+5.31 ± 0.69** | +5.96 ± 0.72 | −0.65 ± 1.00 |
| Δγ laser off (sd; sem) | −4.38 (2.54; 0.50) | −4.23 (2.49; 0.49) | −0.15 ± 0.70 |
| Δγ laser on (sd; sem) | +0.93 (2.47; 0.48) | +1.73 (2.72; 0.53) | −0.80 ± 0.72 |
| pair scatter (µHz) | 2.50 | 2.61 | |
| B halves 1-26 / 27-52: effect | +4.83 ± 1.13 / +5.79 ± 0.77 | +6.21 ± 1.14 / +5.72 ± 0.93 | |
| B halves: pair scatter | 2.88 / 1.96 | 2.92 / 2.36 | |
| pair-mean γ, first → second half (µHz) | 258.5 → 263.4 | 257.7 → 261.2 | |
| night slope dγ/df (µHz/Hz) | −413 | −344 | |
| method A: effect (pairs off/on) | +3.20 ± 1.10 (21/25) | +5.51 ± 1.08 (23/20) | |

- No beam effect seen (D): the beam would add equally in both laser states, so it shows in Δγ (± offset), not in the laser effect;
  beam off − on: Δγ off −0.15 ± 0.70, laser effect −0.65 ± 1.00 µHz, scatter 2.50 vs 2.61. Sensitivity ~1.4 µHz at 2σ from one
  night each; the night-to-night spread of the ± offset at fixed settings is not measured. Whether this meets the 12-03 pass
  criterion (`../scatter_deepdive_20261203/HANDOFF.md`, Lab plan) is Molly's call.
- **γ rose through the night on both nights** (+4.9 and +3.5 µHz, ~1.5 %), equally in both laser states. Cause not checked
  (temperature first; also spin-up times, charge). Unexplained.
- Method A sits 2.1 µHz below B on the beam-off night (first half A +1.23 ± 1.73, pooled sd 4.26), agreeing on 12-04/05. Not
  investigated; A uses fewer pairs and is noisier on both nights.

## Not done
Daytime vs night split by clock time (the halves above are by pair number); γ drift vs temperature and spin-up times; per-coast
33.5 Hz LES amplitude vs γ residual; curve readout (`readout_curve.py`) for the HANDOFF's G1 column; figures.
