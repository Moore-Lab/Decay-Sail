# Handoff: spin-up to >= 1 Hz with the GOV C block in y1rds (written 2026-12-16)

Read first: `CLAUDE.md`; DECISIONS row 2026-12-11 (the push-map governor as a C block in y1rds, Molly); the plan with steps 1-6
in `y1rds_model_change_commutation.md` (revision 2026-12-11); `apparatus_log.md` entry 2026-12-09/11 (steps 1, 2, 0).
Labels: M measured, D derived, A assumed. Nothing in this file has been run on the rotor.

## Where we are

| step | state |
|---|---|
| 1. C block + Mac tests (branch `cgov`) | **done** (D). `lab_utils/rcg/govern.c`: 23 inputs, 9 outputs, one function `GOVERN`, no helpers. Independent review 12-12; its blockers fixed |
| 2. Molly's approval of the block + edit list | **done** 12-12 (Molly) |
| 0. gcc nested-include check on worker2 | **passed** 12-12 (M): no warnings, gcc 15.3 (conda) and 10.2.1 (system). cymac1's compiler not checked; the build log is the real test |
| Rollback prep | **done** 12-14 (M): running `y1rds.mdl` committed to `main` as `models/y1rds.mdl` (bca687a), byte-identical to the Dropbox 09-08 copy the edit list was written from. Settings snapshot on worker2: `/home/controls/y1rds_snapshots/y1rds_20261212_185521.json` (946/970 channels; the 24 misses were wrong LES/MON names in the script's core list, fixed, see below) |
| 3. Molly edits Simulink, builds, restarts y1rds | **next, Molly's** |
| 4. Outputs-off test | not written yet (Claude writes it after step 3) |
| 5. Per-direction LEAD calibration | not started |
| 6. Spin-ups to 1 Hz | not started |

## Files (branch `cgov`, last bf75e09, pushed)
Mac worktree of `cgov`: `~/Desktop/VSCode/decay_sail_wt_cgov` (clean, pushed). Work there for cgov changes; main stays in `decay_sail`.
- `lab_utils/rcg/govern.c`: the block. `test_govern.py` (units, RCG-parse checks, closed loop 12/12, band 0.994-1.008),
  `scan_govern.py` (LEAD 20-35 ms 24/24; noise; loss), results in `test_govern_result.txt`, `scan_govern_result.txt`.
- `lab_utils/rcg/GOVERN_EDITS.md`: Molly's Simulink edit list, "Before you edit", "If you need to go back", checks after restart
  (GOV_STATE 48, precision check with `caget -g 15`, snapshot compare), settings table.
- `lab_utils/rcg/govern_simulink_edit.png` + `draw_govern_edit.py`: picture of the edit drawn from `models/y1rds.mdl`
  (grey existing, blue new). Same picture as a private page for Molly: https://claude.ai/artifact/CREU6HETeLcVbPMJjEEBGo
- `lab_utils/govern_feed.py`: worker2 sender (run/stop/selftest; mock FE selftest 5/5). `camera_utils/tracking/live_blob_track.py`
  with `--publish` (from `feedback-drive`; keep that branch, it holds `feedback_drive.py`).
- On `main`: `lab_utils/y1rds_snapshot.py` (read-only; find/save/compare/selftest; prints restore caputs, never writes),
  `models/y1rds.mdl`.

## Facts learned this session (not obvious elsewhere)
- RCG `cdsFunctionCall` inline: the C is `#include`d inside the cycle function (GCC nested function), so no helper/static
  functions; `checkInputConnect` checks only 25 inputs; literal argin/argout indices. Description field:
  `inline GOVERN /opt/rtcds/userapps/mastqg/src/govern.c`.
- CDS_PARTS names (Dropbox copy, June 2025): cdsEpicsIn = "EpicsInput", cdsEpicsOutput = "EpicsOutput", cdsFunctionCall =
  "Function Name". y1rds uses none of these three yet; no cdsFunctionCall has been built on this front end.
- OUTS wiring (from the mdl): Sum1 -> V2, Sum2 -> V3, Sum3 -> V4; Sum ports: in1 left (In2..In4 = LES/MON), in2 bottom (DRVMTRX
  Demux). GOV levels: Demux 1 -> Sum1 (V2, A), 2 -> Sum3 (V4, B), 3 -> Sum2 (V3, C). DRV/Choice/DRVON/DRVMTRX untouched.
- LES/MON filter-module channels are `Y1:RDS-LES_PIT_...`, `Y1:RDS-MON_...` (no `OUTS_`); electrodes are `Y1:RDS-OUTS_V{n}_...`.
- `/opt/rtcds/userapps/mastqg/` is not under git or svn (svn not installed). `autoBurt.req` for y1rds:
  `/opt/rtcds/yqg/y1/target/y1rds/y1rdsepics/autoBurt.req`.
- worker2: repo at `~/rds-code/Decay-Sail`, checked out on `charge-control` (2bc16c8) with Molly's untracked files. Never switch
  it; use `git show origin/<branch>:<path> > ~/file` or a temporary `git worktree` (then remove it). No `cgov` checkout there,
  so GOVERN_EDITS step 1 is: `git show origin/cgov:lab_utils/rcg/govern.c > /opt/rtcds/userapps/mastqg/src/govern.c`.
- Molly runs worker2 commands herself in a terminal; she pastes output back. The worker2 Claude session is a separate
  Remote Control row (memory note); she relays messages to it herself.

## Open questions with Molly (discussed 12-14/16, nothing decided)
- **Target speed.** Molly raised ~10 Hz or more. Claude's derived view: at 10 Hz the pushes must land within ~±1 ms
  (±4° of rotor; ±10 ms at 1 Hz). The FE output (2048 Hz) is fine to ~10 Hz; the limit is the angle (EPICS 8/s prediction,
  camera timing, tracker at 72°/frame, untested above ~1.25 Hz), plus amp response (~480 switches/s, unmeasured) and drag.
  Suggested path: C block to 1 Hz; measure amp switching; above a few Hz hand over to the DRV oscillator (synchronous lock,
  camera only trims phase). The hand-over is a physics question to discuss with Molly before building. Not simulated.
- **USB DAC driving the amp directly from worker2** (cymac1 out of the actuation path). Viable but needs: hardware-timed buffered
  AO, >= 3 channels updating together, >= 1 kHz/ch (5-10 kHz for 10 Hz), short streaming queue, safe underrun (0 V, not hold),
  readable sample counter, ideally a clock/trigger output to trigger the Basler (shared clock removes most LEAD calibration),
  0-2.1 V amp input via a fixed divider, 0 V at power-up/unplug, Linux + Python driver. LabJack T7 has only 2 AO. Molly may
  send candidate models to check. Claude's recommendation: build the C block first; DAC only if the angle path limits.
- Offered, not run: sim scan at 1.5/2/3 Hz targets (drag at speed not modelled).

## Open items for live use
- L1 EPICS write loss: at 1/40 per channel the watchdog trips 4/6 sim cells; real rate unknown, GOV_NACC measures it (step 4).
- L3 a dropped camera frame shifts FrameClock by 20 ms for up to 60 s (k counts received frames, not BlockID).
- L4 amp/electrode response at ~48 switches/s not in the sim.
- After the restart: check V1/V2 SW1R (came back 8, not 12, on 09-08); `y1rds_snapshot.py compare` shows it.
- Another session's `ctr-probe` work (STATUS, z-resonance sweep) also drives the electrodes; it says to check overlap with cgov.
  Don't run both; coordinate through Molly.

## Exact next steps
**2026-12-17 evening: governor works.** G-a, G-b, Demux1 B/C swap found and rewired (second rebuild 19:49), G-b2, G-b3,
G-c (lead 0.10, outputs on: braked to rest), G-c2 (lead 0.03, outputs on: 0.544 -> 1.0018 Hz in ~10 s, held 4 min).
Analysis `analysis/gov_gb_20261217/README.md`; log apparatus_log 2026-12-17. Use `--lead 0.03,0.03`.
Plan (Molly, 2026-12-17):
1. Gamma from the free coast from 1 Hz (recorded 12-17 22:20, Dropbox `spinup/2026-12-17/coast_1hz/`).
2. Reverse with the governor: a G-c2-style run with `--dir -1` (lead to be found by test).
3. Gamma for the reverse coast.
4. Interleaved coast-pair run with governor spin-up to 1 Hz (`coast_series.py` change, on a branch).
5. Another day: how fast it can go (ftarget steps; `--w-cap`, tracker, camera frame rate / exposure / ROI, `FRAME_DT`).

### Earlier steps (done)
**Steps 1-2 done 2026-12-17** (apparatus_log 2026-12-17): GOV in the running y1rds, GOV_STATE 48, GOV_THETA double
precision, settings restored after the restart (it had set V1-V4 OFFSET 6400). DAQ channels (GOVERN_EDITS step 9) not
added: step 3 compares levels via V2-V4_OUT_DQ, THP via the GOV_THP EPICS channel. Next is step 3.
1. (done) Molly: Simulink edits per `GOVERN_EDITS.md` (picture: `govern_simulink_edit.png`), build, install, restart y1rds.
2. She sends back: `python3 ~/y1rds_snapshot.py compare ~/y1rds_snapshots/y1rds_20261212_185521.json`,
   `caget Y1:RDS-OUTS_GOV_STATE` (expect 48), the `caput`/`caget -g 15` precision check on GOV_THETA, or the build error verbatim.
   Note her worker2 copy `~/y1rds_snapshot.py` predates the LES/MON name fix: refresh it with
   `git show origin/main:lab_utils/y1rds_snapshot.py > ~/y1rds_snapshot.py` (harmless either way).
3. Claude: write the step-4 outputs-off test (sender running, ENABLE 1, SW2 output bits off; measure NACC rate, AGE, mixed
   intakes, levels vs tracker via DAQ if she added the DAQ channels). Ask before anything live.
