# Status

What is open now. Overwrite freely: when an item closes, delete it here and record
the outcome in `apparatus_log.md` (and `docs/DECISIONS.md` if it sets a value).
The goal these serve is in `measurement_objective.md`.

## Open

- **Chirp mode for `ctr_probe` (Molly, 2026-12-23, to do, not urgent).** A continuous-chirp resonance search: today's quick
  search used the stepped sweep (29-37 Hz, 0.1 Hz, 5 s dwell, 6.8 min). Rate limit ~0.05 Hz/s at Q ~250 (D). Hardware code:
  branch, test on worker2.
- **New rotor for charge tests (Molly, 2026-12-21).** Snowflake design, graphite, no sail and no sail slots. Chamber being
  vented 12-21; **swap not yet done** as of that entry (log 2026-12-21). Once it is in, the rotor-specific values below (old
  rotor, with sail) need re-measuring:
  1. Mass (weigh; old assembly 7 mg) and dimensions; I (DECISIONS 1.1e-11 is the old rotor).
  2. Levitation height and gap over the board (design h ≈ 0.37 mm, never measured).
  3. z resonance f0 and Q: S2-style CTR sweep (`ctr_probe.py sweep`); find the free LES line first. Old rotor: 33.5-34.1 Hz, Q 270-350.
  4. V_r: V_dc ladder at f0, as S3.
  5. LES alignment, LES divisor and tracker centre, if the view or beam moved.
  6. Gauge: Err12 in mbar with a normal voltage (3.279 V) after replugging the cable; reseat or swap the cable (proper part
     D400-01-010) before pumping down (`docs/reference/wrg_gauge.md`).
  Next session: talk through charge calibration methods with Molly (Kelvin null, UV/filament, what sets the absolute scale), then the
  z-resonance sweep. Notes: `analysis/zcal_notes_20261221/zcal_notes.html` (equations, camera µm/count calibration).

- **Vertical (z) resonance and rotor charge (Molly, 2026-12-16).** *Old rotor (with sail); a no-sail rotor is to replace it (12-21).* **Driven z resonance found 2026-12-17 (S2)**
  (`analysis/ctr_s2_20261217/README.md`, log 2026-12-17): V1 (CTR) drive, amp 800, V_dc 4000: **f0 33.528 ± 0.007 Hz,
  Q 350 ± 50**, 6.0σ in PIT and YAW (pass mark ≥ 5σ met); V_dc 1200: f0 33.575 ± 0.022, 2.8σ. Peak 1200/4000 = 0.29 with
  the same phase (force ∝ V_dc, effective rotor potential near 0 V; not yet separable from a polarisation force).
  V_dc lowers f0 (free line −0.028 ± 0.005 Hz from 1200 to 4000). The line moves between days (34.0-34.1 Hz on 12-16,
  33.55 on 12-17): measure it before each run. 12-16 sweep and S1 (12-17, 0.45 Hz above the line): no or weak response.
  - **V_dc ladder S3 (12-17, 1000-4000):** response ∝ (V_dc − V_r), V_r = −81 ± 241 counts PIT (≈ −1 ± 3 V, assuming
    0.0134 V/count on the DC path); f0 falls as V_dc² (−2.3 ± 0.4 mHz per (1000 counts)²); Q 274 ± 17. V_r precision is
    limited by extrapolating from ≥ 1000 counts (positive-only amp). Open: the LES DC level steps with V_dc (PIT −5.9 counts,
    SUM +0.6 % for 1200 → 4000), ~100× more than the model's ~0.4 µm static pull: pickup or tilt; outputs-off check pending.
    Model-based (parallel plate, g 0.37 mm, 7 mg): peak driven z ≈ 44 µm at V_dc 4000 + 800, ≈ 8 µm per LES count.
  - Second LES line 0.72 Hz (12-16: 0.734): side cam sees only 0.2-0.4 µm at the tab (z line 5-9 µm), so mostly
    sideways/tilt, not z. Matters for spin-up through 0.72 Hz (and maybe 0.36 Hz).
  - Next: (1) displacement in µm: camera-swap calibration (camera in the LES port during an S2-style sweep, then LES back,
    same sweep; ratio gives µm per LES count). The camera run has no LES auto-stop: needs Molly's decision first.
    (2) V_dc ladder at f0 for the force vs V_dc (rotor potential). (3) passive broadband LES survey for other modes.
  - Earlier: LES survey of old data `analysis/les_zres_survey_20261216/`; 12-16 sweep `analysis/ctr_sweep_20261216/`
    (REVIEW.md: no detection); 12-16 side cam: free tab line ~5 µm, no driven response.

- **Tracker centre since 2026-11-12 15:00 local: (131.03, 178.79)** after Molly moved the camera (twice; final view vs 11-11: +10, +16 px, rotation -1.2 deg, scale -1.1 %). Molly confirmed it on a still; the tracker locks (median ncc 0.945). Rest angle checked 2026-11-12 22:02 local on the still rotor: median 208.48 deg (sd 0.23, 6001 frames), matching 208.5 before the move, so no angle offset at rest (log 2026-11-12 night). Data before 14:19 local 11-12 used (117.5, 165.1). Files: Dropbox `camera_check/2026-11-12b/`. Earlier entry:
- **Tracker centre re-derived 2026-11-10:** (117.5, 165.1), the 11-06 clicked centre, passes the replay check on the S1 video (median ncc 0.965; checked over a ~63° arc only) and Molly confirmed it on a still. Rest angle 208.6° (F3 had 229.8°; cause unknown). Source: `analysis/voltage_steps_20261110_s1/README.md`, "Rotor".

- **Angle tracking (white blob):** gates 1–6 passed on recorded video
  (2026-10-30, `blob_track.py`, new lighting): 100% of 200 hand labels within 5°, rms 1.0°.
  LES vs video: ÷2 when rotating; while swinging LES shows a comb, no fixed divisor.
  Live tracker `live_blob_track.py` built (branch `live-blob-tracker`; replay = offline
  exactly, board-registration centre within 0.9 px). Open: L3 speed + gate 7 on worker2
  via the runbook in `lab_utils/DRIVE_LOCK_HANDOFF.md`. The old `rotor_angle_loop.py` 83% recorded / 31% live gap is unexplained but
  belongs to the old detector. State: `camera_utils/tracking/HANDOFF.md`.

- **DQ timestamps disagree:** in the F3 runs of 2026-11-04, OUT_DQ (V2–V4) and LES DQ timestamps from the same
  front end differ by 3.3 s (brake 1) and 4.2 s (live 2), with OUT_DQ later; which is off is undetermined. Measured by
  matching OUT_DQ to the logged writes and LES to the tracker (`analysis/f3_20261104/README.md`). It matters for any
  analysis that aligns these channels with each other or with host time. F1's "~2.6 s late" may be the same thing.
- **LES channel choice:** look at both `LES_PIT` and `LES_YAW` and use the better one
  (Molly, 2026-11-01). `track_spindown.py:30` and both `noise_budget_20260911*` notebooks
  still hardcode YAW (`monitor_libration.py` already reads both).
- **Re-measure the laser and PD calibration** (power per count, PD counts/mW): the setup
  changed after the 2026-10-09 values (Molly, 2026-11-01). Values: `analysis/calibration_history.md`.
- **Re-run §2 of `noise_budget_20260911_clean.ipynb`** with F0 = 0.81 fN.
- **`I = 1.88e-11` still in** `analysis/laser_dark_vs_on.py:117` (and Dave's
  `thermal_noise_spindown.py:37`, left alone on purpose).
- **HV amp output coupling:** answered 2026-11-11: the J1/J5 jumpers do select the coupling, and the outputs are now on the direct (DC) path (DECISIONS 2026-11-11). Open: measure the DC path (V/count, output at 0 counts, VPP ceiling) with an S1-style scope check. The earlier note follows. **(lab check, Molly):** read the code on R1 (0805 chip resistor
  near the output headers) and which pins the jumpers on J1/J5 connect. From the
  schematic/board netlist (not confirmed on the board), each output looks
  jumper-selectable: direct from `HVOUT`, or through 5 × 1 µF in series with R to GND,
  a high-pass with τ = R × 5 µF. The 2026-08 DC step "returned to 0 over roughly 20 s"
  (≈ 3–4 τ, so τ ≈ 5–7 s, R ≈ 1–1.5 MΩ: an estimate). Ceramic caps lose capacitance
  at high DC bias, so R × 5 µF is an upper bound; timing a DC step to 37% on the scope
  measures τ directly. If DC coupling is available, it bears on the two items below.
- **Detent test:** one phase on → rotor should snap to one of 8 detents; step
  A→B→C → 15° mech per step. The amp output is AC-coupled (DC fades over ~20 s), so a
  static detent fades unless read within seconds or the J1/J5 coupling allows DC. Confirms m = 8 (now only derived) and calibrates τ_max
  vs V². The blob tracker can measure the steps.
- **Drive lock:** at amplitude 6400, a 0.4 → 4 Hz electrical sweep (gps1477428272) did not
  lock the rotor at ±f/8 or ±f/4; it kept swinging (~0.3 Hz) with bursts of net rotation
  one way. C2 holds (2026-11-02): no lock either; results and open questions in
  `analysis/c2_20261102/README.md`. Next (C4): Molly picks one variable (DC coupling
  via J1/J5, slow pedestal ramp, rotor charge, CTR bias). `lab_utils/DRIVE_LOCK_HANDOFF.md`.
- **Drive start/stop transients:** `bring_up()` glides DRV_FREQ from the previous run's
  value while the gains ramp in, and the pedestal step reaches the electrodes as a DC
  kick (decays ~20 s; Molly sees it). Proposed: set the frequency with the gains at 0
  (TRAMP 0, guard gains = 0), and ramp the pedestal over ~60 s. Branch + outputs-off test.
- **Max ramp rate vs V** (expect ∝ V²): confirms the capacitance-motor mechanism.
- **Which rotor harmonic the drive couples to** (derivation to check, 2026-10-14). With
  no DC at the electrode, torque ∝ V², and on 24 sectors V² couples the rotor's
  **m = 16** pattern forward at f_elec/8 (intended) and its **m = 8** pattern
  *backward* at f_elec/4. Forward m = 8 coupling needs a term linear in V, which only a
  net rotor charge would give. Watch for a backward lock at f_elec/4 in spin-up
  attempts; check whether stiffness changes with rotor charge. Checked on the 2026-10-30
  sweep: no lock at either (see Drive lock).
- **Levitation height** over the installed board, to confirm h ≈ 0.37 mm.
- Confirm the magnet sits flush in the plate's Ø7 hole; cross-check the
  exp(−m·h/r) coupling model against 3-D BEM/COMSOL.
- **Rotor dimensions:** the drawing (`stator_flex/inputs/Snowflake_disk_V1.3_drawing.png`)
  gives Ø3.50 mm × 0.75 mm, CAD mass 9.89 mg for the disk alone, but the whole rotor
  (disk + sail) weighed 7 mg. Some models assume 0.5 mm thick. Measure the actual disk
  thickness and OD.
- **Trap / libration frequency:** small-amplitude f₀ ~ 0.31 Hz (stopwatch 09-09 0.310 Hz and
  video 10-30 0.311 Hz agree); how it depends on amplitude and time is open (`analysis/ringdown_20261102/README.md`). Current value:
  `docs/DECISIONS.md`. The older LES-based 0.12–0.16 Hz values predate the comb rule and
  are unexplained. f₀ matched before and after the 10-15 → 10-26 rebuild (log 2026-11-04).
  Planned (Molly): tilt-stage check, f₀ and rest angle at small tilt steps, to test whether tilt sets the trap. Note (Molly, 2026-11-12): in October 2025 on the old rotor (no cutouts), tilting to the f₀ minimum made the damping worse (log 2026-11-12 evening). Re-examine `Y1_RDS-LES_YAW_IN1_DQ_1472933400_1472935200.h5` in the
  time domain (cusp spacing, not a peak finder).
- **Rotation direction:** which way A→B→C turns the rotor has not been observed. No lock
  yet; on the sweep the camera-to-board sign mapping is not established.
- **PD check** across the 09-11 laser-only segment (from GPS 1473204806) for drift or
  mode hops.
- **`VOLTS_PER_COUNT` on `_OFFSET`:** ~0.0134 V/count is measured on the `_EXC` path only;
  `stator_osc_drive.py` sets the pedestal with `_OFFSET`, which is unverified. Measure
  with a meter on the amp output.
- **Capture bracket:** detent runs at 4000 / 4800 / 5600 counts, recording the
  pre-drive rms each time.
- **Measure `I` directly** from the high-frequency asymptote of χ(f).
- **Free spindown (laser off) with the tilt stage in:** the replacement stage was put on the table
  on 2026-10-15 and the chamber on it on 2026-10-26 (Molly, 2026-11-04; alignment not recorded here). Re-measure τ to get
  the current γ (drag row in `docs/DECISIONS.md`).
- **PD / pickoff:** measure the pickoff ratio; find why the PD lost ~28% response when
  the PBS went in; replace the PBS251 with a wedged window or characterise its drift.
- **Torque-per-mW drop (4.5×):** separate beam geometry from sail alignment (the tilt
  stage is now in).
- Tilt the ND filter to break the etalon. Commanded laser counts before/after the 08-03
  step.
- **Slow-controls logging:** get **temperature** and the **pressure gauge** logging
  continuously. Existing pieces: `lab_utils/log_pressure.py` (written, gauge not
  recording); `analysis/ambient_temp_pull.py` pulls the GHS room sensor from InfluxDB
  after the fact. Gauge notes: `docs/reference/wrg_gauge.md`.
- **Basler:** more magnification (16 mm lens is at ~0.09×; options in
  `camera_utils/README.md`). Lossless FFV1 + per-frame timestamps are done (2026-10-28).
- **Log housekeeping:** accuracy audit (label claims measured / derived / assumed);
  the October entries in `apparatus_log.md` are still long-form (pre-October is archived
  in `logs/2026-q3.md`).

## Process (later)

- **Hooks:** `PreToolUse` guards that block `--live`/`--leave-running`, `ssh cymac1` and
  GNOME Shell restarts without approval (about 15 lines each, in `.claude/settings.json`).
- **Process improvements:** go through what has gone wrong with agents and fix the
  owning doc or rule.
- **Script cleanup (Molly, 2026-12-04, later):** remove old scripts that are no longer used, so they don't cause
  confusion. Start from `lab_utils/STALE_SCRIPT_CANDIDATES.md` (2026-11-01 list); Molly decides what goes.
