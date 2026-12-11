# Run index, 2026-11-16 onwards

Terse map from date to data folder and conditions. Folders are under Dropbox `Microspheres/TFINER/data/spinup/`.
Dates are local (EST) start dates, YYMMDD; a night run starting 261206 ends the next morning.

**Fixed unless noted:** rotor spun electrostatically (rev G stator, `brake_offsets.py`; drive level = counts on the one electrode pushing at a time: 800 (~10 V) until 261118, 1600 (~20 V) from 261121, 3200 (~40 V, extrapolated) from 261204; scope-measured 0.0124–0.0128 V/count, `spinup/2026-12-03/scope_check/`) to ~0.5 Hz, then free
coasts; overhead Basler tracker at 50 fps; injected laser 660 nm, `LASER_OFFSET` 1000 = 3.08 mW before the window
(before ND); each coast pair = one + and one − coast at the same laser state; laser state set per pair in blocks of 4 pairs `off,on,on,off` (`--laser-pattern`) on every interleaved night.
Imaging beam = 405 nm LES beam (on/off column). Tilt knobs X 0 Y 0 until 261123.

| Date | Folder | What | ND | Laser | Imaging beam | Coasts | Changes / notes |
|---|---|---|---|---|---|---|---|
| 261116 | `2026-11-16/laser/{off1,on,les_nd1,il_hwtest,night_nd4_il,night_nd4_il2}` (ND4 night coasts in `night_nd4_il2`) | First injection: blocked / ND1 pairs, interleave check, ND4 night | ND1, ND4 | 1000 | on - not well aligned | 24 pairs (ND4) | Interleave code first used |
| 261117 | `2026-11-17/laser/nd3_night`, `side_camera/`, `env/` | ND3 night | ND3 | 1000 | off | 24 pairs | Side camera installed; laser spot on sail 1.34 mm from axis; TSP01B temperature logger started |
| 261118 | `2026-11-18/laser/{nd2_run,pd_trend,glare}` | ND2 night | ND2 | 1000 | off | 40 pairs | |
| 261120 | `2026-11-20/laser/glare_raw` | Glare check: laser light in the overhead camera images (on vs off) | — | — | — | — | Also `2026-11-18/laser/glare` |
| 261121 | `2026-11-21/laser/damping_1300`, `phaseB/` | Laser spin-up and hold, free coast (γ reference); electrostatic spin-up/reversal test | none | 1300 | on | 1 long coast; 7 × 5 min | ND2 out for this run only |
| 261122 | `2026-11-22/fast_5min` | No-laser baseline -- working on faster spinups | — | 0 | on | 40 pairs, 300 s | **Drive level 1600, fast handover** (shorter spin-ups) |
| 261123 | `2026-11-23/laser/nd2_fast`, `tilt/` | ND2 fast run (stopped); tilt tuning steps 1–10, long coast | ND2 | 1000 / 0 | on | 300 s | **Tilt tuning starts**: γ 458 → 318 µHz |
| 261124 | `2026-11-23/tilt/step_11..21`, `2026-11-24/laser/nd2_fast_tuned` | Tilt steps 11–21; ND2 night | ND2 | 1000 | on for steps 11–20; **off from 16:47** (step 21 and the night) | 60 pairs, 300 s | **Knobs set X +27 Y +22** (γ ~272 µHz), kept after |
| 261127 | `2026-11-27/laser/{spot_check,nd2_tuned_420_reaimed}` | Laser re-aim; ND2 night | ND2 | 1000 | off | 52 pairs, 420 s | **Laser re-aimed** onto the sail (was on its bottom edge) |
| 261128 | `2026-11-28/laser/nd2_alt_420`, `alt_order_check/`, `coast_length_test/` | ND2 night, alternating order | ND2 | 1000 | off | 52 pairs, 420 s | **Order + − − +** (`--order alt`) from here |
| 261130 | `2026-11-30/laser/nd2_alt_180` | Short coasts | ND2 | 1000 | off | 112 pairs, 180 s | Temperature probe on the metal base (first noted in this run's log) |
| 261201 | `2026-12-01/laser/{nd2_alt_900,nd2_alt_900_night}`, `side_camera/zmotion` | Long coasts, day and night | ND2 | 1000 | off | 20 + 20 pairs, 900 s | **Knock 17:33:50** reversed the free-coasting rotor; day run stopped after 20 pairs. Drive torque weaker after it (spin-ups 3–5× slower). Side-cam z loop starts |
| 261203 | `2026-12-03/laser/nd2_alt_420_beam_on_pre`, `centring/`, `g1_remeasure/`, `lighting_check/`, `scope_check/` | Short beam-on run; LES beam re-centred; drive checks | ND2 | 1000 | on | 6 pairs, 420 s | Imaging beam re-centred and on; first V1 (centre electrode) writes |
| 261204 | `2026-12-04/{gate_c,v1_steps,ctr_steps}` | Spin-up tests at level 3200; V1 DC steps | — | — | on | — | **Drive level 3200**, direction-dependent lead (`--c-assumed-by-motion`), kept after |
| 261204 | `2026-12-04/laser/nd2_alt_420_L3200_cbm`, `side_camera/zmotion` | ND2 night | ND2 | 1000 | on | 52 pairs, 420 s | |
| 261206 | `2026-12-06/laser/nd2_alt_420_L3200_cbm_beamoff`, `side_camera/zmotion` | ND2 night, same settings | ND2 | 1000 | off | 52 pairs, 420 s | Beam-off repeat of 261204 |
| 261207 | `2026-12-07/long_coast/{hs060,optical075}` | Two long free coasts to rest: electrostatic start 0.54 Hz; laser start 0.67 Hz | hs060 ND2 (laser 0); optical075 none | 0; 1300 for spin-up | on | 2 coasts | ND2 out for optical075; laser plateau at 0.669 Hz |

The imaging beam was switched off at its power switch on 261124 at 16:47 and stayed off until 261203.

## Files in a run folder (e.g. `2026-12-06/laser/nd2_alt_420_L3200_cbm_beamoff/`)

- `series.csv`: one row per coast (O01…): `dir` (+1/−1), host times of spin-up start / field off / coast end, `fe_gps_field_off`,
  `pair`, `order`, `spinup_type`, `spinup_s`. Index to everything else.
- `coast_OXX.txt`, `console_OXX.txt`: per-coast timing and console output.
- `brake_<host>.csv`: electrostatic spin-up / brake log (angle, controller state, counts written to V2, V4, V3); first line `#` = exact command.
- `laser.csv`: laser set events per pair (setpoint, readback, PD). `laser_pd_log.csv`: PD monitor ~1 Hz (`pd_inmon`, counts).
- `tracker/`: overhead Basler. `blob_live_gps<T>.csv` = rotor angle per frame (`angle_deg`, `r_px`, `ncc`), the input to γ;
  `output_basler_gps<T>.csv` = frame times; `.avi` = video.
- `readout/` (some nights): per-coast γ readout `*_full.csv`, per-coast temperatures `coast_temps_*.csv`.
- `run_log.txt`: launch line with the full command and lab state; upload notes.
- Early runs (261116–261118) differ: `series.csv` has no `pair`/`order` columns (pairs = consecutive coasts O01+O02, …),
  per-coast γ in `coast_gammas.csv`, start FE GPS in `fe_gps_start.txt`, no `run_log.txt` or `laser_pd_log.csv`.
  The 261116 ND4-night tracker is `2026-11-16/laser/tracker2/`, not inside `night_nd4_il2/`.
- `fe/` (the 13 ND laser runs 261116–261206 below): front-end channels as h5, one per channel, at stored rate; `fetch_log.txt` has the
  window and the FE/host offset used. V1–V4 `OUT_DQ` (1024 Hz) + `SWSTAT` (16 Hz, output switch: 48128 on, 44032 off) and
  `PD_IN1_DQ` (1024 Hz) on all 13; LES `PIT/YAW/SUM_IN1_DQ` (1024 Hz) on the beam-on runs `night_nd4_il2`, `nd2_alt_420_beam_on_pre`,
  `nd2_alt_420_L3200_cbm`. Runs: `night_nd4_il2`, `nd3_night`, `nd2_run`, `nd2_fast`, `nd2_fast_tuned`, `nd2_tuned_420_reaimed`,
  `nd2_alt_420`, `nd2_alt_180`, `nd2_alt_900`, `nd2_alt_900_night`, `nd2_alt_420_beam_on_pre`, `nd2_alt_420_L3200_cbm`, `..._beamoff`.
  How fetched: `analysis/fe_fetch_20261209/`.

## Side camera

IDS DCC1545M (mono, rolling shutter) looking through the chamber viewport at the rotor edge, backlit; installed 261117.
- 261117 setup and laser-spot videos (full frame): Dropbox `TFINER/videos/side_camera_2026-11-17/` (+ notes `2026-11-17/side_camera/HANDOFF.md`).
- From 261201, z loop: a 15 s clip every 3 min at ~425 fps, 200×100 px window on the plate edge, for rotor height and
  bounce. Each clip `side_gps<T>_z_loop_<n>_aoi388_312_200x100.avi` + `.csv` (frame `host_time`, `gps_frac`).
  `z_loop_log.csv` = one row per clip: host start/end, fps, missed frames, `rotor_hz` (from the tracker), and per wing
  (`w0`, `w1`) the number of passes, mean height (px) and its sd (µm). `z_film.txt` = loop console.
- Loops (folder `<date>/side_camera/zmotion/`): `loop_20261201` (day, 105 clips), `loop_20261201_night` (281),
  `loop_20261203_beam_on_pre` (40), `loop_20261204_gateC`, `_gateC_b`, `_gateC_c` (spin-up tests), `loop_20261204_night` (393),
  `loop_20261206_beamoff` (758; ran on to 261208 10:45, so it also covers the 261207 long coasts, e.g. clip 342 at the
  0.669 Hz plateau onset).
- Analysis: `analysis/zmotion_20261201/README.md`, `analysis/t0_fz_20261204/README.md` (interpretations not approved).

## Other

Temperature (TSP01B, every ~13.5 s: `unix`, `internal_T_C`, `humidity_RH`, `ext_T0_C`, `ext_T1_C`)
`2026-11-17/env/tsp01b_host1794956558.csv`, 261117 18:02 → 261210 20:25, continuous; logger still running. External probe in the air near the table at first, on the metal base by 261130.

## Time stamps

- `host`/`unix` columns: worker2 clock, NTP-synced. Local = EST = UTC − 5 h.
- True GPS = unix − 315964782 (18 leap s). Camera file names `gps<T>` are true GPS.
- FE GPS (`fe_gps*` columns, h5 names and attrs) is the front end's own clock, not true GPS: ~19,090 s ahead on 261207,
  drifting ~+106 s/day. Convert with the host/FE pairs logged in each run (`series.csv`, `laser_pd_log.csv`, `fe/fetch_log.txt`).

