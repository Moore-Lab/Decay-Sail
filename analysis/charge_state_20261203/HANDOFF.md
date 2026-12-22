# Rotor charge state: HANDOFF (started 2026-12-03)

Question (Molly): measure the rotor's charge state, change it with the UV LED and the filament, and see whether gamma
(and the per-coast scatter) depends on it. Labels: M measured, D derived, A assumed. Interpretations not approved.

## START HERE (state at 2026-12-04 ~14:15 local)

**Done and verified (M):**
- V1 (CTR) works from the front end: `V1_OFFSET` steps land in `V1_OUT_DQ`; `caput Y1:RDS-OUTS_V1_SW2S 1792` / `768`
  turns the output on / off (`SW2R` is the readback; a write to SW2R does nothing). Scope on the HV amp output saw V1
  switch with the 12-04 steps (Molly). Volts per count on V1 and the CTR wiring inside the chamber: not measured.
- 12-03: first V1 writes (log 2026-12-03). LES showed nothing at 400-count (~5 V) steps; one swing jump at a 16:23 output
  switch-on was matched by a same-kind jump at 16:10 with no V1 event (section "Rotor response" below): no V1 effect shown.
- 12-04: V1 steps 1600/3200/4800 counts × 2, output on, rotor swinging ±30 deg (log 2026-12-04). Run clean.

**12-04 step result** (worker2 helper, read-only; files worker2 `~/wt_charge_out/v1_steps_*_20261204.*`; M/D, not
reviewed, interpretation not approved). Pass mark set before the data: a change at every step that goes away at each
return to 0 and grows ~4× from 1600 to 3200.
- Overhead tracker (4 of 6 steps covered: 4800a, 1600b, 3200b, 4800b): swing centre −0.137, −0.099, −0.168, −0.111 deg
  (control sd 0.015), moving within 1-2 half-swings of each edge and back; period −0.025, −0.009, −0.013, −0.029 s
  (sd 0.0016). Change at every covered step and back: yes. V² scaling: no (centre 1 : 1.7 : 1.25, period 1 : 1.4 : 2.9
  for 1600 : 3200 : 4800; V² gives 1 : 4 : 9, V gives 1 : 2 : 3). One step each at 1600 and 3200.
- LES: no change (all within ~2 control sd, repeats disagree in sign). Side camera (plate top edge vs screw, R tab not in
  view while swinging): no height change, 1 sd 0.36 µm, at all three levels; the expected 1-13 µm at 4800 (D, rough) is
  not seen.
- 0.1 deg = 0.04 px of dot motion: the tracker cannot by itself separate a swing-centre rotation from a sideways shift.
- Clock: the live `Y1:DAQ-DC0_GPS` PV reads ~3 s behind the DQ data timestamps (M, 12-04, two reads). 12-03 tracker
  switch times mapped with caget pairs are ~3 s late: the 16:23 switch came 1.5-5 s before that swing jump (conclusion
  unchanged: a same-kind jump at 16:10 had no V1 event). Possibly the STATUS item "DQ timestamps disagree".
- LES follow-up (helper, read-only; `~/wt_charge_out/v1_steps_spectra_20261204.txt`):
  - Swing frequency from LES alone (comb fit, harmonics 1-8, 28 s windows): faster at all six steps, period −9.1/−9.4
    (1600), −14.6/−14.0 (3200), −25.4/−28.7 ms (4800); null sd 0.8 ms; agrees with the tracker to ~1 ms. Frequency
    +0.26 / +0.4 / +0.75 %: the trap is slightly stiffer with V1 on (D). Scaling 1 : 1.55 : 2.92; not V² (1 : 4 : 9);
    4800 matches linear in V (1 : 2 : 3) but 3200 is low (~3 sd). No simple power fits.
  - Spectra 4800 vs 44 zero windows, 0.05-512 Hz, PIT/YAW/SUM: no new or missing line, no floor change, mains the same
    with output on and off (no pickup).
  - A line at ~33.5 Hz is present in all three channels at all times (frequency wanders 33.4-33.9 Hz between windows, no
    V1 shift); origin unknown. Candidate rotor resonance for T0 (the old setup's z resonance was ~29 Hz).
  - LES at matched tracker angle moves with the tracker (centre-shift not a camera artefact; rotation vs sideways shift
    not separated).
  - One reading, not established: a term linear in V, as a charged rotor would give (also bears on the STATUS item on
    which harmonic the drive couples to). Proposed: more levels (800-4800) × 3+ repeats with the tracker on from the
    start; volts per count at the feedthrough; then repeat after UV (a change after UV would implicate charge).
- **Check with Molly before more analysis or tests: the game plan and the analysis approach are to be discussed; Molly
  plans to spend more time on the analysis later (12-04).**

**The game plan is not settled.** Molly and Claude still need to discuss the overall plan (which tests, in what order,
what counts as a result, how this ties to gamma and the night runs). Everything below, including "Next" and the test
table further down, is a proposal for that discussion, not an agreed plan. Start the next session by going through it
with Molly before running anything.

**Next (proposed, to discuss):**
1. Discuss the 12-04 result with Molly (above): is the swing-centre/period response real, and how to test its scaling
   (repeats, more levels, tracker on from the start).
2. Volts per count on V1: meter on the CTR feedthrough's outside connector (or HV amp channel 1 output), Molly's go:
   `caput Y1:RDS-OUTS_V1_SW2S 1792`, `caput Y1:RDS-OUTS_V1_OFFSET 1600` (read; expect ~20 V), `... OFFSET 0`, `sleep 2`,
   `... SW2S 768`. Also, output off: resistance CTR pin to ground should be open (a short = wiring fault inside).
3. UV LED polarity test, then first UV pulses (section "Sources and drivers"). Filament: cold resistance at its BNC, then
   CV 0.5 V / 0.2 A limit (not 2.5 A).
4. Kelvin readout (V_dc staircase with modulation) once a V1 response is seen; otherwise drive near the z resonance (T0).

**Code:** student's branch `charge-control` (`lab_utils/charge_control/voltage_on_off.py`; worker2 checkout
`~/rds-code/Decay-Sail`). Claude's step test on branch `v1-steps` (`lab_utils/charge_control/v1_steps.py`; worker2 worktree
`~/wt_v1steps`). **Keep code for or near the student short and plain, minimal comments, in the style of her
`voltage_on_off.py` (Molly, 12-04).** Her script's safe order: output on at 0 -> step -> 0 -> wait 2 s -> output off.

**Sessions:** one session drives at a time; live actions need Molly's typed go where they run. worker2 sessions: "Charge-state
helper" (read-only analysis), "Nd2_alt_900 laser coast run" (drive/tracker), "side_cam.py G1 coast recording".

## Constraints (Molly, 12-03)

- One session drives the apparatus at a time; every live action needs Molly's typed go in the session that runs it.
- Do not change tilt, ND2, push-laser aim, imaging-beam alignment, or the front-end model. V1 already exists in the
  model (`V1_OFFSET`, `V1_EXC`, `V1_OUTMON`; DRVMTRX V1 row = 0), so driving it needs no model change (to confirm, Molly).

## Earlier result (old configuration; Molly's slides, date not recorded here)

Side-post electrodes, same signal on all, 28.6 Hz, 2 Vpp from a function generator; z channel lock-in against the drive.
Lock-in peak ~10,000 at baseline -> ~0 within ~1 min of UV -> back to ~4,500 over ~6 min (baseline, then filament).
The rise began before the filament was on, so it may be ions from the pump/gauge (Molly). The lock-in amplitude is
proportional to |rotor potential|, but the sign was not measured.

## Method (D): Kelvin-style null on the CTR electrode (V1)

V1 = V_dc + v·m(t) (m = square or sine, frequency f_d). Vertical force on the floating rotor (parallel-plate, small motion):
F_z = ½ C'(V1 - V_r)², where V_r is the rotor's potential relative to the electrode (q / C_rotor plus contact and patch
potentials). Then:
- the response at f_d scales as C' · (V_dc - V_r) · v, so it is **linear in V_dc and crosses zero, with a sign flip, at
  V_dc = V_r**. A V_dc staircase therefore gives V_r in volts without knowing the z transfer function or C';
- the response at 2 f_d scales as C' · v² / 4 and does not depend on charge, so it shows whether the coupling or the
  height changed;
- only changes in V_r are read as charge changes (contact potentials assumed stable, A). Δq ≈ C_rotor ΔV_r, with
  C_rotor ~0.2 pF (D, plate over ground at 0.37 mm, cutouts ignored), so 1 V ≈ 1e6 e.

Sizes (D, rough; k_z unknown, A): CTR C' ~7e-11 F/m (r 0.58 mm disk at 0.37 mm). At V_dc - V_r = 40 V and v = 20 V,
F at f_d ~6e-8 N, i.e. ~0.6 µm if f_z ~ 20 Hz. The static pull at 60 V is ~1e-7 N, about 0.2 % of the weight (7e-5 N).
The HV amp is DC-coupled and unipolar (0 to ~160 V, ~0.0124 V/count, A for channel 1), so V_dc ≥ v. If V_r < 0 the zero
is extrapolated, not crossed.

## Sources and drivers (12-03)

- **UV LED: Epigap OSA EOLD-255-012** (datasheet https://epigap-osa.com/datasheet/EOLD-255-012.pdf, preliminary 4/24):
  255 nm (250-260; 4.86 eV), FWHM 11 nm; Vf 5.8 V at 20 mA, 6.2 V at 100 mA; **20 mA DC max, 100 mA pulsed max**,
  190 mW dissipation; radiant power 1 mW at 20 mA; viewing angle 6° (datasheet; DigiKey lists 12°); **anode = pin 1 =
  case, cathode = pin 2 isolated**; **never reverse-bias**; ESD class 1. Driver: AFG-2225 (50 Ω source).
  - 4.86 eV is near the work functions of gold and graphite (~4.5-5.3 eV, A, surface-dependent), so photoemission is
    marginal and photoelectrons leave with ≲ 0.5 eV: UV should pull V_r toward a value within ~1 V set by emission
    balance (D, rough). The old setup's UV did neutralise (Molly's slide).
  - **Polarity found 2026-12-22: BNC centre = anode** (LED flashed at 0 → +7 V); wiring and settings now in
    `docs/reference/charge_sources.md`. The rest of this bullet is the 12-03 plan, kept as written.
  - Already in the chamber on a BNC; old drive by function generator (Molly), polarity and settings not recorded in
    the repo (grep 12-03). If the old drive was a sine about 0 V it was reverse-biased each half cycle: output unknown
    until the first UV test. Polarity test: AFG DC → 10 kΩ series → BNC, meter across the BNC, +2/4/6/8 V; the reading
    stops rising at ~4.5-5.5 V → centre = anode (case); it follows the AFG → centre = cathode (≤ 0.8 mA either way).
    Existing series resistor 120 Ω (Molly's note; location to confirm). With the AFG's 50 Ω: I ≈ (V − 5.8 V)/170 Ω, so
    7 V ≈ 7 mA (start), 8 V ≈ 13 mA, 9 V ≈ 19 mA (max; 10 V ≈ 25 mA exceeds the 20 mA DC rating) (D). AFG Load = High Z;
    pulse set by High/Low levels (Low 0 V exactly), checked on a scope first; add a 10 kΩ shunt and a reverse diode at
    the BNC.
  - 1 mW is ~30× the push laser at the window (30 µW). If the UV hits the sail it pushes and heats it: pulse only with
    the rotor at rest, never during coasts.
- **Filament.** Molly's note: "power with 2.1 V, max current set as 2.5 mA". Photo of the old setup (Molly, IMG_5637,
  date not recorded): PPX-1005 screen **V Set 2.000 V, I Set 0.4100 A**, 2-wire, output off (M, read from the photo).
  So the old current limit was ~0.41 A, not 2.5 mA or 2.5 A: a thin filament (A). **Do not set 2.5 A** (an earlier
  draft of this file said 2.5 A; withdrawn 12-03). Start: CV 0.5 V, current limit 0.2 A; raise to at most 2.0 V /
  0.41 A while watching V_r and pressure. Measure cold resistance at the BNC first (supply off): several Ω → the supply
  stays in CV; ~0.1-0.5 Ω → it reaches the current limit at a fraction of a volt (CC), so step the current. ≤ ~0.8 W
  inside the chamber (D): short bursts, never during coasts; log temperature and pressure. Wiring today: BNC centre → +,
  shield → − jumpered to GND (adapter's GND tab on the GND post); the old photo's wiring is not clear enough to copy.
  With the − end grounded, electrons charge the rotor only to about the filament's potential (D), so a clearly
  negative rotor needs a negative bias (later). The old slide's charge rise started before the filament was on, so a
  filament effect was not shown. Driver: GW Instek PPX-1005 (0-10 V, 0-5 A, floating output, USB/LAN).

## Old charge-setup photos (Molly's phone, 2025-02-06, 02-10, 03-07; M = read from the screens)

Both AFG-2225s are the units in the rack today. Settings seen: 11-11.3 Hz excitation (50 mVpp-2.5 Vpp); a 10 Vpp
20 ms pulse swept linearly 10-100 Hz over 240 s (02-10, the z-resonance search); 29 Hz 10 Vpp pulse with CH2 2.000 Vpp
(03-07, the slide's 28.6 Hz / 2 Vpp excitation); one unit set to Load 50 Ω (03-07). The only possible LED drive: a
0 to +5 V sine (5 Vpp, +2.50 V offset, 11.3 Hz, 02-06), which would put the anode on the BNC centre, but 5 V is below
the LED's 5.8 V, so it may have been excitation (A). The LED polarity test is still needed.

## V1 switch (worker2, Molly, 12-03; M)

`caput Y1:RDS-OUTS_V1_SW2S 1792` turns V1's output on and `768` turns it off; `V1_SW2R` is the readback (a write to
SW2R does nothing). Done by hand with V1_OFFSET = 0. Use only 768 / 1792, after checking SW2R = 768 (never 0: that
drops the LIMIT bit). The student's script is on branch `charge-control`, `lab_utils/charge_control/voltage_on_off.py`
(worker2 worktree `~/rds-code/Decay_Sail`); Molly's local edits there (offset 400, DRVON lines hashed out) are not
committed.

## Rotor response to today's V1 events (worker2 helper, read-only, 12-03; M/D, interpretations not approved)

- LES (PIT/YAW/SUM IN1_DQ) at the four output-on 400-count steps (~5 V, A): no change beyond the spread at nearby
  non-event times (16:41 step, rotor swinging, the cleanest). Expected (D: ~10-100 nm pull). LES counts per nm not
  known, so no displacement limit. No side-camera clip covers any event.
- Overhead tracker at the five output-switch changes at offset 0 (V1_OUT_DQ = 0): one-cycle swing change only at the
  16:23:04 ON (lower turning point 2.8 -> 8.9 deg, period 8.4 -> 6.6 s, centre +3 deg; within ~1 half-swing, mapping
  ±2.5 s); none at 16:05 ON (rotating), 16:18 OFF, 16:28 OFF, 16:39 ON.
- Control search, same test over 794 half-swings 16:07:30-16:48: two such events, the 16:23 one and a larger one at
  16:10:07 (upper turning point 318 -> 304 deg in one cycle) with no V1 switch or level change within 177 s (V1 output
  was on, offset 0). Both followed a growing dwell at the turning point that then jumped. So this kind of jump occurs
  without a V1 event; the 16:23 timing is a post-hoc ~2-4 % coincidence (D, n = 2). No V1 effect shown; not excluded.
  Direct check: meter on the CTR screw while switching V1's output on at offset 0.
- Files (worker2, not uploaded): `~/wt_charge_out/les_v1_events_20261203.{txt,json}`, `tracker_v1_switch_20261203.txt`,
  `tracker_swing_control_search_20261203.txt`, PNGs alongside.

## Tests (proposed order; Molly to edit)

| test | what | pass / output (written before data) |
|---|---|---|
| T0 (no actuation) | z mode: f_z, Q, and which LES channel sees z, from existing LES DQ at rest and 425 fps side-cam clips | f_z found, or "not in the data" |
| T1 z calibration | rotor at rest: V1 DC steps 0 -> 20/40/60 V -> 0 (V² pull), side cam and LES together; then a swept sine on V1 if T0 found nothing | LES z response in µm per V², from the side cam; f_z |
| T2 baseline V_r | V_dc staircase (e.g. 10, 25, 40, 55, 40, 25, 10 V), v fixed, ~60 s per step; done twice | V_r ± σ; the two runs agree within 2σ |
| T3 sources | at fixed V_dc, monitor the f_d amplitude continuously: gauge on/off, UV (10 s pulses), filament (lowest current); T2 again after each | dV_r/dt per source and its sign; whether the gauge charges the rotor |
| T4 gamma vs charge | short coast run (6-7 pairs, as this morning's) at as-found and at UV-shifted V_r; V1 = 0 during coasts; T2 before and after each block | gamma and ± offset vs V_r, with errors; whether V_r drifts across a run |
| end of day | T2 again, same settings | the record the night run is compared with |

## Next commands (none run)

1. T0 on the Mac from existing data (Claude, no hardware).
2. Student: build `ctr_probe.py` from `CHARGE_BRIEF.md` (this folder), on branch `ctr-probe`; `selftest` on the Mac;
   outputs-off run on worker2 (OUT_DQ only) before any outputs-on run.
