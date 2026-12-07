# Per-coast scatter deep dive: HANDOFF (2026-12-03)

Question (Molly / PI): what sets the ~2–3 µHz per-coast γ scatter at the tuned tilt, and which run parameters minimise it?
Labels: M measured, D derived, A assumed. Interpretations not approved. Results live in the analysis READMEs linked
below; this file holds state, plan and next commands. **Status: plan proposed 12-03, not yet discussed with Molly.**

## Where we are (verified, with homes)

| night (Dropbox `spinup/<date>/laser/<run>`) | coast | pairs | laser effect (µHz) | pair scatter (µHz) | error × √h | home |
|---|---|---|---|---|---|---|
| 11-24 `nd2_fast_tuned` | 300 s | 60 | +1.77 ± 1.24 (0.465 Hz) | 4.73 at 0.465 Hz; 3.2 at 0.485 Hz | 3.3 | `../laser_injection_20261116/HANDOFF.md`, `../coast_length_20261130/README.md` |
| 11-27 `nd2_tuned_420_reaimed` | 420 s, + − | 52 | +4.92 ± 0.73 (0.465 Hz) | 2.60 | 2.7 | laser HANDOFF |
| **11-28 `nd2_alt_420`** | **420 s, alt** | 52 | +6.24 ± 0.62 (0.485 Hz, method B) | **2.24** | **2.3** | coast_length README |
| 11-30 `nd2_alt_180` | 180 s, alt | 112 | +5.34 ± 0.77 | 4.07 | 2.9 | coast_length README, `notes_11-30_180s.html` |
| 12-01 `nd2_alt_900` (day) | 900 s | ~17 | +0.24 ± 2.05 (curve) | 4.41 | – | coast_length README |
| 12-01/02 `nd2_alt_900_night` | 900 s | 20 | +8.17 ± 1.41 (curve) | 3.15 | 4.8 | coast_length README |
| **12-04/05 `nd2_alt_420_L3200_cbm`** (level 3200, **imaging beam on**, post-knock) | 420 s, alt | 52 | +5.96 ± 0.72 (0.485 Hz, method B) | 2.61 | – | `../night_L3200_20261204/README.md` |
| **12-06/07 `nd2_alt_420_L3200_cbm_beamoff`** (as 12-04/05, **imaging beam off**) | 420 s, alt | 52 | +5.31 ± 0.69 (0.485 Hz, method B) | 2.50 | – | `../night_L3200_20261204/README.md` |

All: ND2, tilt X +27 Y +22, imaging beam off (except 12-04/05), `--spin-fast`. Readouts differ between rows (0.465 vs 0.485 Hz; tilt_readout /
method B / curve); compare only within a readout. Paths for 11-30 and 12-01 runs: by convention, check before use.

Established so far (D unless marked):
- Coast length: truncated scatter 180 s 3.5–4.5, 300 s 2.5–3.7, 420 s 2.5–3.1 µHz; little gain past 300 s; 900 s worse per hour.
- Read at 0.485 Hz, not 0.465 (end of coast is noisier).
- Per-coast offsets (~2.7 µHz) dominate; within-coast jackknife ~0.8 µHz. Offsets are not fixed for a whole coast
  (thirds correlate r +0.09 to +0.31, 900 s night).
- Not explaining the offsets: order (alt vs + −), start-speed mismatch, handover angle, position, tracking, PD;
  air temperature (11-30 r +0.02; 11-28 r +0.30, p ~0.03; probe in air outside the chamber, taped from ~11-24?);
  z height (G3: changes > ~1.2 µm not present; `../zmotion_20261201/README.md`, gate not signed off).
- Unexplained: G3 w0 − w1 vs γ residual r +0.43 at night, per-coast reliability ~0 (zmotion README).
- Night vs day: night quieter in minutes-scale wander (window residual 5.2 vs 11.9 µHz on 12-01), not in 30 s jitter;
  11-28 (mostly daytime) was still the best night.
- Imaging beam: not tested at the tuned tilt. Old tilt: ± offset −5.1 ± 0.8 beam on (ND4) vs −7.6 ± 1.1 / −9.5 ± 2.4 off
  (ND3/ND2), laser-off pairs (M; `../laser_injection_20261116/imaging_beam_figure.py`). Not a clean null.

## Lab plan 12-03 (Molly)

- Day: charge-state tests with a student (separate session). Molly will **not** change tilt, ND2, the push-laser aim, or
  the 3-electrode front-end model. She **will** re-aim the imaging beam. A charge change may change everything (a result).
- Imaging beam power (M): ~30 µW before the window with ND05A (09-11 log: 27.5 µW; 91 µW without), the same as the push
  laser through ND2 (30.5 µW at the window). At the push laser's calibration (2.6e-15 N m/mW) an off-axis spot could give a
  ± offset of ~5 µHz (D; depends on where the spot lands, A). Window AR coating at 405 nm unknown.
- Morning (Molly): rotor held at 0.5 Hz (request sent to the worker2 laser-run session) to centre the large imaging spot
  on the rotor via the LES shadow, ND05A out to see it; ND2 stays in the push beam. Then ND05A back, re-check centring and
  the LES 2f line; note spot size/centring and LES_YAW/PIT at rest.
- Done 12:19–12:45 (M, worker2 `~/spinup/2026-12-03/centring/`): spin-up to 0.48 Hz, free coast; beam re-centred three
  times (final from 12:42); a second filter added on top of ND05A. **Imaging beam now ~3 µW before the window (Molly,
  measured)**; the added filter is stronger than its "ND01" name suggests (LES_SUM fell ~8×; label to confirm). LES 2f line
  ×770–950 of floor in YAW/PIT/SUM at the final position (×850–980 with ND05A alone; 11-16 SNR 840–1080); 1f/2f 0.40–0.48 at
  all three positions (does not separate them). At 3 µW an off-axis torque would be ≲ 0.5 µHz (D, push-laser scaling),
  below the short run's sensitivity.
- Short pre-charge beam-on run: the 11-28 command with `--pairs 6` (or 7), `--outdir ~/spinup/2026-12-03/laser/nd2_alt_420_beam_on_pre`
  (~16 min per pair). Gives a beam-on, pre-charge baseline: ± offset ±~1.3 µHz, laser effect ±~1.9 µHz (D).
- Beam switching in software: the PL205 has only a push-button (2 s safety delay; datasheet MTN022003-S01). Untested
  whether it comes back on after USB re-plug; otherwise a motorised flip mount on the imaging beam (purchase, Molly).
- Night: beam-on run with the 11-28 command (`coast_series.py --spin-fast --coast 420 --pairs 52 --order alt
  --laser-pattern off,on,on,off --laser-on 1000 --laser-off 0 --laser-settle 30 --ncc-min 0.62 --live`, branch `alt-order`).
  Proposed: start with the beam **off** for 4–6 pairs, then turn it on before leaving (beam-off reference at the day's charge
  state). Record the spot position on the rotor after re-aiming, and the charge state at the end of the day.
- Pass criterion for "no beam effect", written before the data: ± offset and laser effect each within 2σ of beam-off
  (11-27, 11-28 and the night's own beam-off start) and within the beam-off night-to-night spread. If the charge tests
  clearly changed the rotor, a beam-off night at the same charge state follows.
- **12-03 afternoon (M, worker2 `~/spinup/2026-12-03/lighting_check/`):** dir −1 spin-ups stalled at 0.39–0.44 Hz all day
  (since the 12-01 17:33 bump: night spin-ups 3–5× slower). Not tracking (lamp fix: < 0.8 % weak frames, still stalled); push
  ceiling 160 °/s raised duty 45 → 62 % but not the stall. **`--c-assumed 0.0` (default 0.030): dir −1 reached target in 55 s
  (spin_m1_c00_b, 17:36)** from a 0.33 Hz coast. Orbit centre 0.54 px off the pin today (0.08–0.13 before; not lighting; cause
  open). Tracker `--show` gives 0.2–0.7 s frame gaps (aborted one test): headless only from now. Side cam: R tab back after
  backlight re-aim, new narrow screw box (x 60–65, rows 44–51). Pending: dir +1 check with c-assumed 0.0 (if + gets worse,
  the cause is an angle offset → re-measure the G1 push map instead of a run).
- **Night 12-03 (Molly, decided):** imaging beam **ON** all night (~3 µW; no beam-off start, Molly away). If + passes: 11-28
  command + `--c-assumed 0.0`, 52 pairs, outdir `nd2_alt_420_c00_beam_on`, side-cam z loop alongside. A beam-off night at the
  same settings to follow for the G4 comparison. **Not run:** c-assumed 0.0 did not fix dir +1; the G1 push map was re-measured
  instead (`spinup/2026-12-03/g1_remeasure`).
- **Drive torque after the 12-01 17:33 knock (12-03 evening):** amplifier outputs fine (scope, M); torque ~7x weaker at 800 and ~3.6x
  at 1600 on all three electrodes, now ∝ V² (was ∝ V on 11-11); reviewer `../spinup_g1_20261111/review_20261203/report.md`.
  Working hypothesis (A, not approved; wording agreed with Molly): something at or around the knock changed the rotor's charge.
  Spin-up plan (gates A-B done, `../spinup_g2_20261203/README.md`): map shape unchanged; sim predicts ~35-45 s reversals at
  `--level 3200` for +1 (−1 not reproduced by the sim). Gate C (bench, both directions at 3200, −1 first; pass: on target within
  300 s, orbit centre ≤ 0.1 px and height ≤ 1 µm change; Molly 12-03) next. Scatter: no sign that losing the charge lowered it.
- **12-04 (M/D; results in `../spinup_g2_20261203/README.md`, Gate C and knock sections):** gate C passed at 3200 for all start
  types with `--c-assumed-by-motion 0.030,0.0` (lead by the sign of the rotor velocity; alt-order bdda0a7 on worker2, not pushed);
  reversals 41 s (−1) / 68 s (+1). The 12-01 knock reversed the free-coasting rotor (+0.40 → −0.68 Hz, drive off): it touched
  something (A). Side-cam w0 − w1 follows time since filming start, not speed: re-check the G3 w0 − w1 correlation for camera drift.
  CTR (V1) DC steps 11:25–11:39 (worker2 `~/spinup/2026-12-04/ctr_steps/`) and Molly's CTR check: interpretation pending, see
  `../charge_state_20261203/HANDOFF.md`. Agreed with Molly 12-04:
  1. Side-cam session: stop the z loop; upload `loop_20261204_gateC_b` and `_c` to Dropbox `spinup/2026-12-04/side_camera/zmotion/`,
     rclone check, delete local clips (keep tables); restart as `loop_20261204_night`, one 30 s clip per 2 min (disk lasts the night).
  2. Drive session, once filming: in `~/wt_alt` (alt-order bdda0a7; confirm `--level` is committed and `--plan` parses):
     `coast_series.py --spin-fast --coast 420 --pairs 52 --order alt --laser-pattern off,on,on,off --laser-on 1000 --laser-off 0
     --laser-settle 30 --ncc-min 0.62 --level 3200 --c-assumed-by-motion 0.030,0.0 --outdir ~/spinup/2026-12-04/laser/nd2_alt_420_L3200_cbm --live`,
     headless tracker with watchdog, imaging beam on (~3 µW). Starts ~15:00 12-04, ends ~05:00: analyse daytime pairs separately
     (day noisier, 12-01); no bench work during the run; log any jolt near the table. First baseline at the post-knock charge state: not comparable to 11-28
     directly; a beam-off night at the same settings needed for G4.
  3. Next session (no hardware): T0 (f_z from existing LES / 425 fps side-cam data), then draft `ctr_probe.py` (modulated V1 at f_z,
     lock-in) per `../charge_state_20261203/CHARGE_BRIEF.md`, coordinated with the charge-state session. By hand at the lab: scope on
     A/B/C during a coast (0 V when the field is off?).
- Later: front-end model change for faster spin-up; scatter above 0.5 Hz never measured.

## Deep-dive plan (gates, proposed; Molly to edit)

| gate | work | pass criterion |
|---|---|---|
| G1 one table | every tuned-tilt night (11-24 → 12-02, plus tonight) re-read the same way: `../coast_length_20261130/readout_curve.py` at 0.485 Hz, whole coast and first 420 s | reproduces the reported 11-27/11-28 numbers within their errors |
| G2 scatter budget | per night: per-coast offset, within-coast wander (window residual), measurement noise (jackknife / 30 s jitter) | the parts add (in quadrature) to the pair scatter within ~10 % |
| G3 correlates, all nights | temperature, start speed, handover angle, time of day, spin-up duration, PD, z (where filmed), tested on the pooled per-coast residuals with one fixed method; count the variables | a correlation significant after counting and present on ≥ 2 nights, or an upper bound per variable |
| G4 imaging beam | tonight's run vs 11-27/11-28 and its own beam-off start | criterion above |
| G4b wobble (LES + side camera; Molly 12-03: use the imaging beam with the side cam) | per coast on beam-on runs: LES 1f line amplitude and phase (YAW, PIT), 2f for reference; side-cam z loop running alongside (w0, w1, w0 − w1) | data good enough: LES 1f per coast agrees between coast halves (reliability stated); then vs γ residual within dir × laser state, counted; and LES 1f vs side-cam w0 − w1 on shared clips (does w0 − w1 see real tilt/wobble?). Outcome: a counted correlation, or an upper bound |
| G5 speed (after model change) | same readout at fixed speeds above 0.5 Hz | scatter vs speed measured with errors; criterion to be set with Molly |
| G6 write-up | notes for the PI | Molly's sign-off |

## Next commands

1. G1 per night: `python3 analysis/coast_length_20261130/readout_curve.py <RUN_DIR> . --out <coasts_CSV>`
   (add `--tmax 420` for the 420 s cut; `--drop PAIR` for known bad pairs as in the README).
2. Figures per night: `python3 analysis/coast_length_20261130/night_figure.py <coasts_CSV> <temps_CSV|-> '<title>' <png>`.
3. Open from earlier sessions: tilt_log short-coast row shift (use method B / curve readout, not tilt_log, for short
   coasts); 12-01 coasts CSV to redo with the curve readout; apparatus_log entry for 12-01/02 still to write.
