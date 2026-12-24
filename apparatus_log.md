# Apparatus log

Dated record of what changed and what was run. **New entries go at the top of
`## Changes`**, newest first. Dates are UTC unless noted.

Each entry is short: what was done or run (command, front-end GPS start–stop), what was
seen, and a link to any analysis. Label claims as measured, derived or assumed.
Open items live in `docs/STATUS.md`, current values in `docs/DECISIONS.md`, and which
constants applied to which datasets in `analysis/calibration_history.md`.

Entries before October 2026 are archived in `logs/2026-q3.md`.

---

## Changes

### 2026-12-24 (local, EST) — Pb-212 week run continues; false stop at 13:41, restarted 14:06; loop loosened for this run

- **Week run** (worker2, `charge_track_loop.py`, 33.05 Hz, amp 800, `--autostop 30`): segments 15-63 clean (exit 0, V1 at
  rest, no pauses; watcher max 2.2-3.7). **Stopped itself 13:41:29 after segment 63 on a false alarm:** the readback read
  `EXCMON -0.0` and the loop compared it as text. V1 at rest throughout. Fix (numeric parse) committed `charge-track`
  0e876d9; restarted on Molly's go, **segment 64 driving 14:06:36**. Gap 13:41:29-14:06:36.
- **Loop loosened for this run and a standing restart go** (DECISIONS 2026-12-24): only caget-confirmed V1 driven, a STOP
  file or the disk floor end the run; the rest pauses and retries. Swap-in time and commit: to come from worker2.
- **Free line per segment** (Mac, `analysis/charge_vstar/freeline_track.py` on the uploaded fe, segments 1-60) (M): rose
  from ~33.66-33.70 Hz (12-23 13:30) to ~34.00-34.05 Hz (12-24 12:30); YAW and PIT identical. Its rms fell from ~7 to ~3
  counts (YAW) over the same night; the 12-23 overnight survey found the free line moving with amplitude, so part of the
  rise may be amplitude, not f0 (not separated). Step at ~02:30-03:30: LES_SUM −5 %, YAW driven response −25 %, YAW free
  rms −35 %, with no frequency step; PIT response fell smoothly (0.87 → 0.42). Cause not established.
- **V\*** (worker2 hourly tracker, M): ~+9-10 V and slowly rising (+0.13 V/h over segments 15-60); plot
  `analysis/charge_vstar/vstar_overview.py`. Interpretation open (analysis README to come).
- Alerts: worker2 messages the Mac session on any stop/pause/restart; the Mac session pushes to Molly's phone (Remote
  Control, Moore Lab Yale org).

### 2026-12-23 (local, EST) — overnight undriven survey; hotter filament (1.46 W) at −10 V and −30 V: no lasting charge change; vent for a new rotor with a Pb-212 foil

- **Overnight, no drive** (worker2 helper, read-only NDS, FE 1482045450-1482088942, 20:30-08:35): the free line's frequency
  falls as its amplitude grows (Spearman −0.93; YAW ~33.85 Hz at 6 counts rms to ~33.33 Hz at 22) (M). Large-motion
  episode 23:50-04:20 at 33.31-33.50 Hz, abrupt edges, cause not established; an `--autostop 15` drive would have tripped
  (max 15.28). Other lines: 29.22 Hz (YAW, all night), 12.45 Hz, 1.34 Hz (evening), ~99.97 Hz (PIT, episode only), 59.94 Hz
  (SUM). 25.0 and 37.06 Hz absent. A planned overnight drive loop (`run_overnight.sh`, dry-run only) was not run.
  Dropbox `spinup/2026-12-23/overnight_undriven/`. 10:35 check: quiet state (watcher median ~2), `morning_les_check/`.
- **Heater limits** in `charge_source` raised to Molly's settings: 0.73 V / 2.0 A (88ff01e), then 0.78 V / 2.05 A (130764c),
  branch `charge-source`. By hand: CV 0.76 V at 1.938 A (1.47 W vs 1.15 W on 12-22), "much brighter, more of the filament lit".
- **Scripted run, filament + bias −10 V, 3 min** (Molly's go; drive AC FE 1482098063-1482099143): no lasting rho step.
  Rho fell before the heater and recovered by the end; the 4000-level phase moved ~−11° during the ON period and recovered
  within ~5 min (M), heat-like (A). Bias current 0.000 A (1 mA resolution). Dropbox `spinup/2026-12-23/combined_filament_run/`.
- **Scripted run, filament + bias −30 V, 5 min** (Molly's go; AC FE 1482100072-1482101332): after − before PIT −0.13 ± 0.30,
  YAW −0.18 ± 0.25 (worker2, D), so no drop of ~2 as a rotor at −30 V would give. Phase excursion −15°, not fully recovered
  at 8 min (M). Bias current 0.000 A in all 280 readings. Dropbox `spinup/2026-12-23/bias30_filament_run/`. Summaries in each
  folder (worker2's analysis); not yet re-checked on the Mac (files cloud-only on the Mac).
- **Phase-locked V* tracker** `analysis/charge_vstar/vstar_track.py` (signed in-phase lock-in, V* per pair in volts at
  0.0125 V/count, A). On 12-22 `filament_persist`: V* +0.5 V (YAW), +2.0 V (PIT), ±1-2 V per pair, no change across the ON period.
- Vent ~12:15 for a **new rotor (same size) with a thin Pb-212 foil on top**. V1-V4 at rest 12:15:22 (worker2, M); NGE/AFG
  outputs off per the script's exit commands, not read back. After pump-down: LES check, coarse sweep 29-37 Hz / 0.1 Hz
  (dry-run done), then a fine sweep, each on Molly's go.
- **12:52 EST: new rotor with the Pb-212 foil in, pumping down** (Molly). Foil-in time 12:52 = t0 for charge tracking, FE GPS 1482104327 (worker2, read live; ±2 s plus rounding to the minute)
  Activity ~5 kBq on the foil, rough estimate, at 12:20 EST, when collection of decay products onto the foil
  stopped (Molly). Foil material and position not yet recorded. LES check 12:58-13:03 (worker2, M): SUM 37.9, free line
  33.69 Hz, watcher median 3.7 / max 4.1, libration combs at 0.41 and 0.50 Hz spacing (YAW).
- **Quick sweep, new rotor** (Molly's go; `ctr_probe.py sweep --vdc 4000 --amp 400 --f1 29 --f2 37 --df 0.1 --dwell 5`, AC FE
  1482105065-1482105470, 13:04-13:11): f0 33.64 ± 0.05 Hz from the wings (PIT 33.662 ± 0.052, YAW 33.616 ± 0.039, D); peak
  not resolved (free line at 33.5-33.85 Hz as large as the driven response); no other resonance 29-37 Hz (M). Fine sweep skipped.
- **Phase-1 tracking run started 13:16:10** (Molly's go, with a standing go for uploads; worker2
  `wt_charge_out/2026-12-23_track/run_track_phase1.sh` = `run_overnight.sh` with `kelvin --freq 33.05 --amp 800`, levels
  1000/4000, 15 s steps, 74-step segments, `--band 28.5 37.5 --autostop 30`; 32 segments to ~01:45; stops on a trip).
  Off resonance by choice (Molly). Segment 1 AC FE 1482105798, clean (watcher max 4.22); V_dc 4000 PIT ~2.0 / YAW ~3.5 counts,
  1000 ~0.4 / ~0.7, ratio ~4.9 / ~4.7 (M).
- **Lighting during the run** (Molly; worker2 lamp test with the drive on): desk lamp and near room light off ~13:23 (one SUM
  step −0.41, scatter 0.05); room lights on ~13:31 (SUM +0.22, 120 Hz in SUM ×1.7); desk lamp on ~13:40 (confounded with the
  segment 1→2 boundary). No effect on the 28.5-37.5 Hz band or on lock-in noise near the drive (M). Lights left on from 13:40
  so the rotor is visible; to stay unchanged.
- **Auto-stop found inoperative in background-launched runs** (independent review of `charge-track` b4cdaad, confirmed
  on worker2 14:28 read-only, M): ctr_probe's watcher stops the run with `_thread.interrupt_main()`, but a process
  launched from a non-job-control shell (`nohup ... &`, `setsid`) inherits SIGINT ignored, so the call does nothing. Phase-1
  segment 4 (pid 2402184): SigIgn 0x...1001006 (SIGINT set). The same applies to every background-launched live run of
  12-22/23 (worker2, D); none reached its limit (max 12.6 of 15), so no trip was missed in practice. SIGTERM/SIGHUP
  teardown still works. Fixes in progress on `ctr-probe` / `charge-track`; switch-over held.
- **worker2 out of memory 18:13-18:24** (M): gnome-shell 9.35 GB RSS plus an Eye of GNOME window on
  /dev/shm/basler_latest.jpg growing 18-110 MB/min; available 0.3 GB, swap full; journal: gnome-shell
  `Failed with result 'oom-kill'` 18:21:01 (restarted by systemd, not by any session). Viewer closed 18:24; new gnome-shell
  ~385 MB, steady. Drive, camera and snapshots survived; segment 13 ran 11 s long, segment 14 armed ~4 min late. Total RAM
  15.7 GB; no earlier reading today.
- **Switch to the new loop** (Molly's "go switch" ~18:36): phase 1 ended after segment 14 (18:44, at rest). Outputs-off acceptance
  test 18:44-18:46 (`--autostop 0.1 --no-outputs`): both segments tripped in 13 s with exit 3, paused and resumed, readback
  at rest; the SW2R output bit (1024) was clear in all 121 one-second polls; 7 polls read 8960 (768 + 8192) for 1-2 s after
  each OFFSET write (8192 = ramp in progress from TRAMP, A; not in the README bit table). **Week run** started 18:47:01:
  `charge_track_loop.py --freq 33.05 --amp 800 --band 28.5 37.5 --autostop 30 --nseg 450 --first 15 --live`
  (charge-track 832c75c, nohup setsid), launch LES_SUM 37.37, disk 59 GB free; ctr_probe now catches SIGINT.
- Camera (Molly's go to worker2, ~14:27): grab_basler restarted headless at `--exposure 50` in tmux `basler` (14:27:43);
  once-a-minute snapshots since 14:17:29 (`wt_charge_out/2026-12-23_track/snapshots/`).

### 2026-12-22 (local, EST) — LES beam re-centred on the new rotor; z-line candidate 33.69 Hz (hardware, Molly; read-only checks by the worker2 helper)

- Molly re-centred the imaging beam on the new (no-sail) rotor ~11:00-12:15 and removed one imaging-side ND filter (leaving ND0.5),
  then put it back ~12:20 because YAW froze at a limit whenever SUM > ~150 (M: never frozen at SUM < 60, 92-100 % frozen above 150;
  cause, beam vs electronics, not established). She also moved the chamber by hand earlier to excite the rotor (her statement).
- Filter-off windows (FE 1482014980-250, 1482015394-544): SUM 488 and 314, YAW pinned at +5781 / −7407, PIT line at 33.4-34.1 Hz
  23-36 counts rms (partly excited by the chamber move) (M).
- Filter back, FE 1482016006-126 (120 s, all V outputs 0): SUM 27.0, PIT 1406, YAW −3141, no clipping; **line at 33.69 Hz** in
  PIT (1.38 counts rms), YAW (5.58) and SUM, PIT-YAW coherence 1.00; no 0.67-0.72 Hz line; floor as 12-21 evening (M). Whether it
  is the z line is not established. Files worker2 `~/wt_charge_out/2026-12-22_align/`.
- **CTR sweep (live, worker2 helper on Molly's typed go):** `ctr_probe.py sweep --vdc 4000 --amp 600 --f1 33.3 --f2 34.2 --df 0.05
  --dwell 10 --band 32.5 35 --enable-outputs --live` (up then down; `ctr-probe` c00a531, not pushed). Output on FE 1482016749, AC
  1482016767-1482017147 (38 segments), output off 1482017154. Output bit on throughout; auto-stop max 4.40 (limit 6), not tripped;
  readback after OFFSET 0, SW2R 768 (M).
- Saw: **driven resonance at 33.342 ± 0.007 Hz, Q 220 ± 21 (PIT; YAW 33.340 ± 0.006, Q 236 ± 21)**, up and down agree; peak 5.9 PIT /
  23.5 YAW counts, same phase in PIT and YAW (D, driven-oscillator fit; M lock-in). Only 33.30 Hz lies below the peak, so f0 and Q
  lean on the high side (errors do not cover that). The undriven line at 33.69-33.94 Hz is still present during the run (V_dc 4000)
  and shows no driven response. Why the driven peak sits 0.35-0.6 Hz below it is not established; z identity not established.
  Files worker2 `~/wt_charge_out/2026-12-22_sweep/` (summary, per-frequency csv/png, fe/ h5).
- **Interleaved CTR sweep (live, Molly's typed go):** `sweep --vdc 1200 4000 --interleave --amp 600 --f1 32.9 --f2 33.8 --df 0.05
  --dwell 10 --band 32.5 35 --enable-outputs --live`; output on FE 1482018584, AC 1482018602-1482019362 (76 segments), off
  1482019370; output bit on throughout, auto-stop max 4.40, readback OFFSET 0 / SW2R 768 (M). Both sides of the peak covered.
  Fit (D): **f0 33.336 ± 0.006 Hz, Q 246 ± 20 at V_dc 4000; 33.356 ± 0.012, Q 284 ± 57 at 1200 (PIT; YAW agrees)**; shift
  −0.020 ± 0.013 Hz (not significant). Peak ratio 4000/1200 PIT 2.34 ± 0.34, YAW 2.56 ± 0.37 (3.33 if V* = 0), i.e. V* ≈ −600 to
  −900 counts under the linear model (range ~−1500 to −300; A: model, V/count). Molly saw a step and ring at each V_dc change. The
  0.02 Hz shift does not explain the undriven clump at 33.4-34.0 Hz sitting above the driven f0. Files worker2
  `~/wt_charge_out/2026-12-22_sweep/ctr_sweep_summary_20261222_130441.txt` and siblings.
- **Filament charge run (live, Molly's typed go):** `ctr_probe.py kelvin --freq 33.34 --amp 400 --step-s 15 --band 32.5 35
  --enable-outputs --live`, levels 1000/4000 ×4, 1000 ×20, 1000/4000 ×4 (steps took 18 s, not 15). Output on FE 1482019811, AC
  1482019829-1482020480, off 1482020483; output bit on throughout; auto-stop max 4.83, not tripped; readback OFFSET 0, SW2R 768 (M).
  Same-value OFFSET writes confirmed no-ops (no ramp bit, OUT_DQ unchanged) (M).
- Filament (Molly; times are when her messages reached the worker2 session, not exact): set **2.1 V with a 2.5 A limit** (the 12-03
  plan's limit was 0.41 A), turned on, "current too large", off by ~13:29:41; electrical tape put on the jacket; at 13:32 Molly:
  **filament needs replacing**. Whether it emitted at all is not known. No UV during the run.
- Saw (M/D): 4000/1000 amplitude ratio |ρ| PIT 2.69 ± 0.29 before, 3.17 ± 0.35 after (~2σ, ~4 independent pairs per side); YAW
  2.90 → 3.17 (~1σ). Fixed V_dc 1000 section: no sustained change or sign flip at 10 s resolution; two short transients (FE ~1482020224,
  1482020304-306) not tied to any event, unexplained. SUM drifted 27.8 → 28.6 → 27.9 with no on/off edge. Free line 33.8-33.9 Hz, no
  trend. So the run does not test filament charging (filament state unknown). Files worker2 `~/wt_charge_out/2026-12-22_filament/`.
- UV LED polarity: BNC centre = anode (LED flashed at 0 → +7 V, Molly by eye ~14:20); wiring and settings in
  `docs/reference/charge_sources.md`. A pre-run flash (time and length not recorded) left no 4 Hz trace in the LES (M).
- **UV kelvin run (live, Molly's typed go):** same command as the filament run. Output on FE 1482023245, AC 1482023263-1482023914,
  off 1482023917; output bit on throughout; auto-stop max 3.45; readback OFFSET 0, SW2R 768 (M). LED 4 Hz square 0 → +7 V on from
  FE ~1482023436-450 to ~1482023622-653 (~3 min, inside the fixed V_dc 1000 section; edges from cue/message times, not measured).
- Saw (M): ratio |A(4000)/A(1000)| PIT 2.80 → 3.10 (+0.30), YAW 2.99 → 3.30 (+0.31), ~1.5σ; the filament run (no effective source)
  moved +0.48 / +0.27. Amplitude fell at both levels and did not recover: 4000 −7 % (PIT 3.76 → 3.48), 1000 −19 % (1.39 → 1.13);
  fixed section on 1.15, post 1.15. No phase flip. Transient (2 s amplitude to 5 PIT, phase rotating) at FE 1482023434-458, at the
  LED-on moment or Molly's handling. No 4 Hz light in the LES (< ~0.05 % of SUM; expected: notch filter for the blue imaging beam, LED not facing the LES, Molly), no DC step at LED on; free line 33.75-33.79 Hz.
  No UV-attributable change established (D). Files worker2 `~/wt_charge_out/2026-12-22_uv/`.
- **Sham + UV kelvin run (live, Molly's typed go):** levels pairs A / fixed 1000 sham / pairs B / fixed 1000 UV / pairs C, 33.34 Hz,
  amp 400, 15 s steps (18 s actual). Output on FE 1482026915, AC 1482026933-1482028088, off 1482028091; output bit on throughout;
  auto-stop max 3.20; readback OFFSET 0, SW2R 768 (M). LED 4 Hz square 0 → +9 V, typed on FE 1482027594, off 1482027846 (~4 min).
- Saw (M/D): ratio |A(4000)/A(1000)| unchanged across UV (PIT −0.11 ± 0.26, YAW +0.03 ± 0.21) and across the sham (+0.14 ± 0.17,
  +0.08 ± 0.16): **no V* shift resolved at about ±170 counts (~±2 V, A)**. The first UV run's uneven drop (−19 % at 1000, −7 % at
  4000) did not repeat. Repeated in both UV runs: the V_dc 4000 amplitude fell 7-9 % across UV and not across the sham (YAW −9.2 ±
  2.5 %, PIT −7.8 ± 4.2 %), phase −4 deg; the 1000 level fell by a compatible fraction. A common drop like this is a gain-like change,
  not a V* shift under the linear model; cause not established. No 4 Hz light in the LES (< 0.01 % of SUM). Free line 33.80-33.90 Hz,
  no trend. Files worker2 `~/wt_charge_out/2026-12-22_uv2/`.
- Data uploaded by the worker2 helper on Molly's go: Dropbox `spinup/2026-12-22/zres_newrotor/` and `charge_newrotor/` (115 files,
  rclone check 0 differences). V1-V4 at rest 15:48 (M).
- **Venting started 15:52 EST** (Molly) to replace the filament.
- T-Station showed **Err 41** after venting began (turbo isolated from the chamber by its valve, Molly). Err 41 = "Turbo pump
  fault" (T-Station 85 manual D395-94-880, Table 11, p. 29; details in the turbo status word, shown by holding ENTER). The message
  then went away; the status word and podule LEDs were not recorded, so the cause is unknown.
- Filament replaced (new Pella 1403). Meter checks (M, Molly): bare filament 0-0.9 Ω (meter limit; ~0.1-0.2 Ω expected, D);
  filament BNC centre → jacket < 1 Ω; filament jacket, LED jacket and LED centre → chamber all OL; LED centre → LED jacket OL. So
  both circuits float with no shorts (the 12-03 ground link for the filament's − side is at the BNC adapter on the supply side).
  An earlier set of "0 Ω" readings from the filament centre is inconsistent with these and is taken as a probe-contact error (A).
- Chamber closed and pump-down started by Molly, ~16:xx EST (time not recorded).
- Post-vent LES (worker2, read-only, M): line back at 33.75 Hz; SUM 41.1-41.4 (pre-vent ~27), PIT free line ~2x pre-vent,
  YAW unchanged; room lights off changed SUM by at most -0.2. Files on worker2 `wt_charge_out/2026-12-22_postvent/`.
- Instruments on worker2 USB (M): AFG-2225 /dev/ttyACM1, PPX-1005 /dev/ttyACM0 (both root:dialout, not readable by
  controls), R&S NGE102 /dev/usbtmc2 (the filament supply, Molly), RTB2004 /dev/usbtmc1. No queries sent yet.
- **Chamber opened again** (Molly, ~17:00 EST, time not exact): a wire was sitting on the filament.
- Closed again and pumping down (Molly, ~17:0x EST). Meter checks at the filament BNC after closing (M, Molly):
  centre → jacket 0.3 Ω, every other pair OL. Filament intact and isolated.
- udev rule `/etc/udev/rules.d/99-gwinstek.rules` (GW Instek vendor 2184 tty → group plugdev) added on **worker2** by Molly,
  ~17:29 EST; /dev/ttyACM0 (PPX-1005) and ttyACM1 (AFG-2225) now root:plugdev 660 (M). The same line was first run on
  **cymac1** by mistake (no ttyACM devices there; rule inert, A); removal on cymac1 pending.
- Filament bench test on the NGE102 (Molly, ~17:4x EST), 2.1 V ceiling, CC ramp from 0.5 A: first try read 2.09 V / 0.001 A
  (open circuit); cause a faulty BNC connection on the supply side (Molly). Worker2 logging LES read-only,
  `wt_charge_out/2026-12-22_filbench/`.
- Post-vent sweep (worker2, Molly's go): `ctr_probe.py sweep --vdc 4000 --amp 400 --f1 32.9 --f2 33.8 --df 0.05 --dwell 10
  --one-way --autostop 15`, FE 1482036831-1482037047. f0 33.313 ± 0.012 Hz (PIT), Q 254 ± 47 (D): −0.023 ± 0.013 Hz from
  pre-vent, same Q. YAW peak as pre-vent at equal drive; PIT 1.5× larger (beam on sensor changed). No auto-stop. Files on
  worker2 `wt_charge_out/2026-12-22_postvent2/`.
- Filament charge runs, block-interleaved (worker2, Molly's go): `ctr_probe.py kelvin --freq 33.31 --amp 400 --levels 1000
  4000 x35 --step-s 15 --autostop 15`, filament switched by hand in three ~3-min ON blocks. Heater NGE102 CH2 at 0.65 V ceiling /
  1.9 A (CC then CV; glows, Molly).
  - No bias, FE 1482037365-1482038650: ON step in rho = A(4000)/A(1000) −0.03 ± 0.10 (YAW), +0.10 ± 0.14 (PIT) (D, Mac fit).
  - Bias −10 V on CH1 (sign checked with a meter), FE 1482039851-1482041135: +0.15 ± 0.14 (YAW), +0.17 ± 0.19 (PIT) (D, Mac fit,
    3 kick-affected pairs removed). A rotor charged toward −10 V would give about −1.2 (D, simple model, not reviewed).
  - No filament effect seen in either, as a reversible ON step. An independent review (reviewer agent, not yet checked by
    Molly; `analysis/filament_charge_20261222/REVIEW_charge_sensitivity.md`) finds the indicator IS sensitive for the real
    Ø3.5 mm rotor (V* moves ~0.7 V per volt of rotor potential, D), and that a persistent step from the first ON block is
    the right test: with that fit a 1.5-3 V change is not excluded. Emission at 0.65 V / 1.9 A is unmeasured. Figures: `analysis/filament_charge_20261222/`. Data: Dropbox `.../zres_newrotor/postvent/`.
- NGE102 at end of day (Molly): CH2 heater 0.65 V / 1.9 A; CH1 bias 10 V, current limit 3 A (set by the PI), lowered to
  0.5 A by Molly ~20:xx EST. CH1 peak-current statistic on the panel read 3.001 A (Pmax 1.92 W); not explained, Molly believes the bias is fine.
- Remote filament control (branch `charge-source`, worker2 `~/wt_charge_source`, Molly's go):
  - `status --live` 19:54 EST: NGE102 fw 1.20, CH1 10 V / 0.5 A, CH2 0.65 V / 1.9 A, OVP/OPP at max, fuse off; AFG-2225 CH2 holds the
    UV square (0-9 V, 4 Hz).
  - Cold heater test 20:02:00-20:02:20 EST: `cli --live blocks --source filament --current 0.2 --ceiling 0.65 --ramp-s 5 --on-s 10
    --off-s 8 --cycles 1 --baseline-s 2`. CH2 followed the ramp to 0.200 A / 0.04 V and back to 0; master off and local at the end (M).
    Log `wt_charge_out/2026-12-22_charge_source/cold_heater_log_200200.csv`.
- Scripted persistent-step charge run (worker2, Molly's go "go combined run"): drive `ctr_probe.py kelvin --freq 33.31 --amp 400`
  1000/4000 x37, FE 1482044085-1482045442; filament by `charge_source cli blocks` (heater CH2 0.65 V / 1.9 A, bias CH1 10 V / 20 mA),
  heater on 20:22:27-20:25:47 EST, bias 20:22:47-20:25:27. Heater went CC→CV, 0.63 V / ~1.83 A, hot R ~0.35 Ω; bias current
  0.000 A (1 mA resolution) (M). Worker2's analysis (D), checked on the Mac (robust medians 5 min before ON vs 5 min after OFF: YAW +0.03 ± 0.40,
  PIT +0.55 ± 0.30; `analysis/filament_charge_20261222/block_fig.py filament_persist`): no lasting drop in rho; clean pairs C − B
  PIT +0.21, YAW −0.20 (pair sd 0.25-0.5); a −1.1 lasting drop excluded at ~3σ by medians. Many kicks (incl. one at heater
  switch-on, 12.8 counts). Launch bug (caget default format, ~4000 s) worked around by hand; fixed in charge-source ff79265.
  Data: Dropbox `.../zres_newrotor/postvent/filament_persist/` and `charge_source/` (uploaded 21:35 EST).
- Passive LES survey (worker2 helper, read-only): undriven W1 FE 1482016006-745 and W2 1482017274-1482018423 (filters on, SUM ~26),
  against the 12-21 evening window (beam taken as off the rotor, A) and the two filter-off windows. With filters on, the only line
  > 4× the floor below 400 Hz that is absent in the no-rotor window is the **33.4-34.0 Hz clump** (peak bin 33.69-33.75), in both
  windows (M). Nothing above 4× below 2 Hz (0.01 Hz resolution), nothing at 0.67-0.72 Hz. 12.4-12.5, 21, 25, 29.19, 37.4, 46 and 67 Hz
  exceed 4× only in the filter-off windows (12-19× more light and after Molly moved the chamber; the two can't be separated); 29.19 Hz
  sits at 3.6× in YAW with filters on (M). 473 Hz YAW candidate near Nyquist, not investigated. Files worker2
  `~/wt_charge_out/2026-12-22_survey/les_survey_provisional.*`.

### 2026-12-21 (local, EST) — Gauge Err12 after replugging its cable; turbo stopped; venting to swap in a no-sail rotor for charge tests (hardware, Molly)

- Gauge: Molly unplugged and replugged the WRG gauge cable (RJ45); the T-Station then showed **Err12** (under-range). Units set to
  voltage read **3.279 V** (M), i.e. P = 10^(1.5·3.279 − 12) ≈ 8e-8 mbar (D), the usual ~1e-7 baseline. The panel still showed Err12
  in mbar: panel code and voltage disagree, which `docs/reference/wrg_gauge.md` reads as a contact fault between head and controller
  (A, not checked). Not fixed before venting.
- Turbo stopped by Molly ~5 min after the Err12, **12:05 EST**. Turbo–chamber valve: **closed** (Molly). Vent: see below.
- Sample swap **planned, not yet done** (as of this entry): old rotor (Snowflake V1.3 with sail, 7 mg assembly) out; in:
  **Snowflake design rotor, graphite, no sail and no sail slots**. Swap done: **yes, before ~15:45 EST** (Molly; exact time not recorded); pump-down restarted, **3.2e-3 mbar** at ~15:45 (M, gauge reading normally). Mass **0.007 g = 7 mg** (M, Molly, reported 12-22; balance resolution not recorded), the same as the old assembly. Nothing else changed (Molly).
- Next (brief sent ~15:45 to the worker2 charge-state helper; nothing live without Molly's typed go there): (a) passive LES
  spectrum at rest for the new rotor's z line and beam check; (b) `ctr_probe.py` auto-stop band made a `--band` option
  (was hard-coded 33-35 Hz, `ctr-probe` branch); (c) CTR sweep across the found line prepared as a dry run only.
- Molly excited the rotor by hand while aligning (her statement; she set these herself): V2 at 1000 counts 16:41:37-16:44:09 EST (FE
  1481945108.76-1481945259.97), V1 at 1000 counts from 16:50:23 (FE 1481945633.89), still on at 16:56 (M, OUT_DQ, read by the
  worker2 helper); set back to 0 by Molly before she left the lab (her statement, time not recorded).
  V1_OUT_DQ 1000 → 0 at FE 1481946033 (~16:57 EST) (M). V1_SWSTAT: output bit on only twice for ~1 s (FE 1481945636.5-637.6,
  1481945639.6-640.6) and off for the rest of the 1000-count hold (M); whether the electrode saw 1000 counts with the bit off is
  not established (same pattern as 12-03). Evening, all outputs 0: SUM 2.26-2.46 steady from 16:54 to 20:56 (0.15× this morning),
  PIT ~1190; 10 min window FE 1481959787-1481960387: no line in 25-45 Hz in PIT or YAW, floor 0.19 counts/√Hz as this morning (M).
  So no f0 from the LES in the state left; beam on the rotor not confirmed (A). Files: worker2 same folder, `les_rest10min_SUM2p4_*`.
- Coarse CTR sweep, started on Molly's typed go in the worker2 charge-state helper, **stopped early** at her request (side-camera
  recording to fix): `ctr_probe.py sweep --vdc 4000 --amp 200 --f1 30 --f2 36 --df 0.05 --dwell 15 --one-way --band 29 37
  --enable-outputs --live` (branch `ctr-probe` c00a531, local on worker2, not pushed). Output on FE 1481963868, AC 1481963886-979
  (only 30.00-30.25 Hz played), output off 1481963982 (caget times, ~3 s late). Output bit confirmed on (V1_SWSTAT) (M). Auto-stop
  0.49-0.63 counts in 29-37 Hz, as undriven (M). Teardown clean: OFFSET 0, SW2R 768. No resonance result. Files worker2
  `~/wt_charge_out/ctr_probe_sweep_20261221_215352*.csv`, log `2026-12-21_newrotor_rest/ctr_probe_live_coarse_20261221.log`.
- Side camera (worker2 side-camera session, Molly's typed instructions, cameras only). Old rotor after vent, 14:32-14:34 EST: same
  captures as before the swap, Dropbox `spinup/2026-12-21/rotor_after_vent/` (18 files, rclone check 0 differences; side clip FE
  1481937346-376, Basler FE 1481937386-416). New rotor, evening: IDS recording 21:52:51-22:07:12 EST (FE 1481963803-1481964668,
  with a restart at 1481963909), **stopped and deleted on Molly's instruction, never uploaded**. In the new view the screw and
  plate sit ~10 px from the afternoon position (cause unknown), a wire crosses the background, and the rotor could not be
  identified (Molly, by eye; the candidate "sliver" is a brightness fall-off, not an edge, M). Lines at 111-118 Hz are common to
  the whole window, screw included (M). Stills kept on worker2 `~/wt_sidecam/camera_utils/side_camera/zmotion/view_20261221_newsample/`.
- End of day: neither the LES (SUM 2.4, no line) nor the side camera currently sees the new rotor (M); the reason is not established. LES SUM 15.8 (07:30) → 20.2 (16:00) → 35.2 (16:45) → 2.4 (16:55) (M), the beam/view changing in between (A).
  Candidate line in the only undriven quiet stretch, 16:44:29-16:47:29 (FE 1481945280-460, 180 s): PIT 33.938 ± 0.011, YAW
  33.970 ± 0.007 Hz, FWHM 0.09 Hz (Q ~380, rough) (M); absent at 16:09-16:19 (SUM 20.2). Not yet established as the new rotor's
  z line. Files worker2 `~/wt_charge_out/2026-12-21_newrotor_rest/`. `--band` option for `ctr_probe.py` edited in worker2
  `~/wt_ctrprobe`, uncommitted. Undriven line reaches 2.2-3.4 counts of the 6-count auto-stop (M), so amp 800 would likely trip.
- Reference images of the old rotor before the swap, at rest, no drive or laser, chamber not at vacuum (turbo off, pressure
  rising): requested from the worker2 side-camera session 12-21 ~13:40; Basler still + ~30 s clip, IDS full-frame still + 30 s
  clip at AOI 388,312,200,100 (~425 fps). Captured by the worker2 side-camera session on Molly's "go including basler",
  13:45:36-13:47:31 EST, FE GPS 1481934530-1481934645 (caget before each step; `capture_log.txt` has each). Dropbox
  `spinup/2026-12-21/rotor_before_swap/` (18 files, 88.5 MiB, rclone check 0 differences, reported by worker2; not yet synced to
  the Mac when logged). Side: full-frame stills at 0.73 and 5 ms, AOI still, 30 s AOI clip (424.75 fps, 12744 frames, FE
  1481934535-1481934570). Basler: full and ROI stills at 2 and 20 ms, 30 s ROI clip (544,432,256x292, 50 fps, 1501 frames, FE
  1481934585-1481934615). File-name gps numbers are the worker2 clock, not the front end. Not done: sail orientation read off the
  Basler images; bounce-clip analysis.
- Gauge at capture (Molly, ~13:47-13:48): panel Err12, **voltage 1.005 V** (M). That is an error level, not a pressure: 1.000 V is
  the Pirani-fail level (Err21) in `wrg_gauge.md`, and Err12 is < 0.95 V. Earlier today the voltage read 3.279 V. Pressure at
  capture unknown. Cause not established (cable contact suspected, A).
- Vented with the SpeediValve after the captures (Molly), **14:29 EST**. At atmosphere the gauge read normally again: **1e3 mbar**
  (M), no error, cable not touched. So the head works; an intermittent contact is the likely cause (A). Reseat or swap the cable
  before pump-down.
- Why: charge tests with a plain rotor. The old rotor's z resonance, Q, k and V_r do not carry over (`docs/STATUS.md`).

### 2026-12-21 (local, EST) — Notes pages: 1.88 Hz coast, z resonance at 33.5 Hz, 1 Hz night across speeds (Mac, analysis only)

- Ran: `analysis/spin2hz_20261220/notes_figs.py`, `analysis/zres_notes_20261221/zres_figs.py`, `analysis/night_gov1hz_20261217/speeds_fig.py`,
  page text `analysis/notes_20261221/build_pages.py` (three private claude.ai pages for Molly).
- Saw (M/D, not reviewed): on the 1.88 Hz coast the damping scatter in fixed 30-s blocks is flat with speed (the 15-turn local γ only
  looked noisier because 15 turns is a shorter time at high speed); at rest on 12-04 the 33.6 Hz LES line has ±0.62 Hz sidebands and YAW
  shows a weak 12.85 Hz line; laser effect × f at 1 Hz 2.56 ± 0.84 vs 2.69 ± 0.14 (10⁻⁶ Hz/s) at 0.45-0.47 Hz.
- Links: the three READMEs above, `analysis/zres_notes_20261221/README.md`.

### 2026-12-21 (local, EST) — Governor 1.40 Hz check, run b (NEG lead 0.0): dir −1 stalls at ~1.02 Hz; night not launched (live, worker2 session on Molly's typed go)

- Ran (worker2 driver `gov140_go_b.sh`, md5 d80369dc): `coast_series.py --spin-fast --coast 300 --pairs 2 --order alt --laser-pattern off --laser-on 1000 --laser-off 0 --laser-settle 30 --ncc-min 0.62 --level 3200 --c-assumed-by-motion 0.030,0.0 --gov-to 1.40 --gov-s 240 --gov-fmin 0.40 --gov-ncc-min 0.7 --gov-lead 0.03,0.0 --gov-brake-to 0.45 --gov-brake-lead 0.03,0.0 --gov-brake-s 150 --gov-brake-max 0.60 --gov-level 1600 --gov-pband 0.12 --gov-wdog 1.0 --gov-wcap 950 --first-dir 1 --no-final-brake --live` (cgov-wcap 3da7aac, local on worker2, not pushed; watchdog RMAX 1.60, output-on limit 600 s). Launched 08:21:45, FE GPS 1481915080; ended 08:48:30, FE GPS 1481916685.
- Saw (M): dir +1 to 1.40 Hz in 83 s; dir −1 plateaued at 1.00-1.05 Hz twice (lower than run a's 1.12-1.18 Hz with lead 0.03); series stopped itself at O03, no final brake, rotor left coasting dir −1 from ~1.02 Hz. Brake and reversals fine, no trips. Coast O01 γ 207 µHz.
- Data: Dropbox `spinup/2026-12-20/gov140_check_b/` (36 files, rclone check 0 differences). Analysis `analysis/gov140_20261220/README.md`.

### 2026-12-20 (local, EST) — Governor 1.40 Hz check, run a (lead 0.03,0.03): dir −1 stalls at 1.12-1.18 Hz (live, worker2 session on Molly's typed go)

- Ran (worker2): `coast_series.py` as run b above but `--gov-lead 0.03,0.03 --gov-brake-lead 0.03,0.03` (cgov-wcap 53d1164, local on worker2). Launched 22:14:59, FE GPS 1481878624; ended 22:45 on the watchdog's 420-s output-on rule (brake_offsets writing zero voltages after the second stall).
- Saw (M): dir +1 reached 1.406 Hz; dir −1 stalled at 1.12 and 1.18 Hz; governor brake 1.39 -> 0.45 Hz in ~90 s and the reversal worked. Coast O01 1.405 -> 1.324 Hz, γ 204 µHz. worker2 then added `--gov-wcap`, `--gov-brake-max` and a watchdog output-on limit argument (cgov-wcap 3da7aac).
- Data: Dropbox `spinup/2026-12-20/gov140_check/`. Analysis `analysis/gov140_20261220/README.md`.

### 2026-12-20 (local, EST) — Spin-up toward 2 Hz, free coast from 1.88 Hz, laser off (live, worker2 session on Molly's typed go)

- Ran (worker2 driver `spin2hz_go.sh`, md5 8467cdeb, copy in the data folder): night spin-up recipe to 0.5 Hz, then `govern_feed.py run --enable --enable-outputs --dir 1 --ftarget 2.0 --fmin 0.4 --lead 0.03,0.03 --level 1600 --pband 0.15 --wdog 1.0 --w-cap 790 --jump 5 --ncc-min 0.7 --duration 1200 --live`, then outputs off and free coast. 14:13-16:08; coast from FE GPS 1481850159.
- Saw (M): 0.51 -> 1.88 Hz in 340 s; the block's speed cap tripped at 1.88 Hz (one 791 deg/s sample vs WCAP 790) and the outputs went off as designed. Free coast 1.88 -> 0.40 Hz in 6413 s. Damping flat ~210 µHz from 1.1 to 1.8 Hz; drag peaks at 12.77 Hz/n continue (n = 10, 12 new); extra peaks at 1.49 and 1.70 Hz unexplained.
- Data: Dropbox `spinup/2026-12-20/spin2hz/` (16 files, rclone check 0 differences). Analysis `analysis/spin2hz_20261220/README.md`.
- Also: cgov (e9c8732) and cgov-pattern (d491feb) pushed from worker2 on Molly's typed go. The running front-end model (`/opt/rtcds/userapps/mastqg/y1rds.mdl`, md5 563a9308, saved 12-17 19:49) committed as `models/y1rds.mdl` (bed4d99). Background MATLAB on worker2 (since 12-17) stopped by Molly.

### 2026-12-19/20 (local, EST) — Interleaved governor on/off night at 0.48 Hz, 40 pairs (live, worker2 session on Molly's typed go)

- Ran (worker2, cgov-pattern d491feb): `coast_series.py --spin-fast --coast 420 --pairs 40 --order alt --laser-pattern off,on,on,off --laser-on 1000 --laser-off 0 --laser-settle 30 --ncc-min 0.62 --level 3200 --c-assumed-by-motion 0.030,0.0 --gov-to 0.48 --gov-fmin 0.40 --gov-ncc-min 0.7 --gov-brake-lead 0.10,0.10 --gov-brake-s 0 --gov-level 1600 --gov-pband 0.30 --gov-wdog 1.0 --gov-pattern on,on,on,on,off,off,off,off --first-dir 1 --no-final-brake --live`. First launch 12-19 19:40:53 (FE GPS 1481782861) stopped at O01: govern_feed read the previous night's latched trip bit 85 ms after ENABLE (files in `aborted_launch_1940`); relaunched with `night_govpat_go_v3.sh` (pulses ENABLE 1->0 with outputs off when the trip bit is set), 12-20 00:09:37-10:42:16.
- Saw (M): 80/80 coasts, no trips. Governor on vs off laser effect +0.8 ± 1.8 µHz (joint fit). Swap refilled to 964 MB by 09:20; Molly cleared it with swapoff/swapon afterwards.
- Data: Dropbox `spinup/2026-12-19/laser/night_govpat/` (359 files, rclone check 0 differences). Analysis `analysis/weekend_gov_20261219/README.md`.

### 2026-12-19 (local, EST) — No-governor day block at 0.48 Hz, 43 pairs (live, worker2 session on Molly's typed go)

- Ran (worker2, cgov e9c8732): `coast_series.py --spin-fast --coast 420 --pairs 43 --order alt --laser-pattern off,on,on,off --laser-on 1000 --laser-off 0 --laser-settle 30 --ncc-min 0.62 --level 3200 --c-assumed-by-motion 0.030,0.0 --live`, 08:28:38 (FE GPS 1481742480) - 19:39:25.
- Saw (M): 86/86 coasts on target. Laser effect +5.44 ± 0.85 µHz with the speed term (sd 2.74), +6.96 ± 1.53 without (sd 5.01). Laser PD wander as on 12-18.
- Data: Dropbox `spinup/2026-12-19/laser/day_nogov/`. Analysis `analysis/weekend_gov_20261219/README.md`.

### 2026-12-18/19 (local, EST) — Check 2 passed; governed night at 0.48 Hz, 17 pairs, stopped 03:52 on a watchdog trip (live, worker2 session on Molly's typed go)

- Ran (worker2, cgov 97b04d1): check 2 (below) passed; night `coast_series.py --spin-fast --coast 420 --pairs 33 --order alt --laser-pattern off,on,on,off --laser-on 1000 --laser-off 0 --laser-settle 30 --ncc-min 0.62 --level 3200 --c-assumed-by-motion 0.030,0.0 --gov-to 0.48 --gov-fmin 0.40 --gov-ncc-min 0.7 --gov-brake-lead 0.10,0.10 --gov-brake-s 0 --gov-level 1600 --gov-pband 0.30 --first-dir 1 --no-final-brake --live`, launched 23:07:46 (FE GPS 1481708785; the 23:04:30 launch was refused by the driver's pre-launch rotor gate, which worker2 then widened 0.10 -> 0.50 Hz), ran to 03:52. Stopped by the governor watchdog (4 consecutive missed updates); afterwards `--gov-wdog 1.0` (cgov e9c8732). Dropout survey: Dropbox `spinup/2026-12-18/laser/gov_dropouts_20261219.md`.
- Saw (M): 35 coasts, 17 pairs; pair speed-difference sd 0.4 mHz; laser effect +3.74 ± 1.28 µHz (sd 2.63). Laser PD within-block sd 1.1 (vs ~0.6 on earlier nights); cause not known.
- Data: Dropbox `spinup/2026-12-18/laser/night_gov048/`. Analysis `analysis/weekend_gov_20261219/README.md`.

### 2026-12-18 (local, EST) — Governor check at 0.48 Hz, 2 pairs, laser 0: NOT ALL PASS, night not started (live, worker2 session on Molly's typed go)

- Ran (worker2 `~/wt_gov`, cgov 5d68abf): `coast_series.py --spin-fast --coast 420 --pairs 2 --order alt --laser-pattern off --level 3200 --c-assumed-by-motion 0.030,0.0 --gov-to 0.48 --gov-fmin 0.40 --gov-ncc-min 0.7 --gov-brake-lead 0.10,0.10 --gov-brake-s 0 --first-dir 1 --no-final-brake --live`, 18:30:42–19:07:38. Night (conditional on ALL PASS) not started.
- Saw: see `CHECK_RESULT.md` in the data folder; not analysed on the Mac yet.
- Data: Dropbox `spinup/2026-12-18/laser/gov048_check/` (rclone check 0 differences).
- Then (Molly's typed go, worker2): governor gain scan 21:06–21:18, dir +1, laser 0, govern_feed standalone 30 s + 90 s coast at (LEVEL, PBAND) = (3200, 0.12), (1600, 0.30), (800, 0.30), (1600, 0.50), (800, 0.50); taper step not run (script bug, nothing driven). Data: Dropbox `spinup/2026-12-18/laser/gov048_scan/`; per-step table in its `run_log.txt`. Check 1's 3200/0.12 behaviour did not recur.
- Then check 2 from 22:30:12: same as check 1 plus `--gov-level 1600 --gov-pband 0.30` (cgov 97b04d1 on worker2, not pushed); pass adds |field-off step| < 0.01 Hz; night auto-starts only on ALL PASS. Outdir `/home/controls/spinup/2026-12-18/laser/gov048_check2`.

### 2026-12-18 (local, EST) — Blind re-derivation of the 12-18 results 1 and 3; 1 Hz night notes corrected (Mac, analysis only)

- Did: two reviewer agents re-derived the drag peaks (12-17 free coast + 12-17/18 night) and the 33.5 Hz bounce vs pair Δγ (12-04/05) from raw Dropbox data with their own code, without reading the earlier analysis. No hardware, no FE fetch.
- Saw: comparison tables in the link; the notes were corrected from them.
- Also (worker agents, analysis only): scatter vs fit-window length at 0.47 Hz `analysis/scatter_window_20261218/`; 33.5 Hz line absent on 11-27/28 `analysis/bounce_repeat_20261218/`; per-coast scatter budget, 5 nights `analysis/scatter_budget_20261218/`. LES for 12-17/18 b+c and 11-27/28 fetched by worker2 (no go needed, copy-only upload).
- Link: `analysis/review_blind_20261218/README.md`; notes regenerated, `python3 analysis/night_gov1hz_20261217/notes.py analysis/night_gov1hz_20261217/notes_20261218.html`.

### 2026-12-17 (local, EST) — Governor tests G-a … G-c2: Demux B/C swap fixed, governor holds 1.00 Hz (live, worker2 session on Molly's typed go)

- Ran (worker2 `~/wt_gov`, cgov copies): G-a 17:39 (feed, no enable); G-b 17:54 (brake_offsets spin-up, then `govern_feed.py run --enable --ftarget 1`, outputs off, 600 s); Molly rewired `Demux1` (out 2 -> Sum3/V4, out 3 -> Sum2/V3; mdl 19:49, md5 563a9308), rebuilt, restarted, restored 20:08 (compare: only DRV/DRVMTRX + LASER_SW2S); G-b2 20:14 (same as G-b); G-b3 20:42 (`--lead 0.10,0.10`); G-c 21:09 (`--enable-outputs --lead 0.10,0.10 --duration 240`, FE GPS 1481615477-1481615722); G-c2 22:08 (`--enable-outputs --lead 0.03,0.03 --fmin 0.48 --duration 240`, FE GPS 1481619023-1481619268); tracker-only coast from 22:19:54 (FE GPS 1481619403).
- Saw (M): G-b OUT_DQ showed the block's B output on V3 and C on V4 (saved mdl wiring); fixed in G-b2. G-c braked the rotor from 0.547 Hz to reversal in ~6 s. G-c2: 0.544 -> 1.002 Hz in 7 turns, then 231 turns at 1.0018 ± 0.0010 Hz, no trips; crossed 0.72 Hz with no visible effect. Why lead 0.10 brakes is unexplained (the tracker-angle push-map check does not separate G-c from G-c2).
- Data: Dropbox `spinup/2026-12-17/gov_gb, gov_gb2, gov_gb3, gov_gc, gov_gc2, coast_1hz`. Analysis `analysis/gov_gb_20261217/README.md`. Next: `lab_utils/GOVERN_HANDOFF.md`.

### 2026-12-17 (local, EST) — y1rds rebuilt with the GOV governor block (Molly; cymac1)
- Simulink edits per `lab_utils/rcg/GOVERN_EDITS.md` (branch cgov) steps 1-8 and 10; step 9 (DAQ channels) skipped.
  Repo `models/y1rds.mdl` (last saved 09-08) matched the pre-edit file: diff of the saved model shows only the GOV
  additions, Sum1-3 `|++` → `|+++`, three re-routed wires and save metadata.
- First build failed "Cannot find SourceFile": GOV Description was empty. Fixed with
  `inline GOVERN /opt/rtcds/userapps/mastqg/src/govern.c`; build and install then passed.
- The first `rtcds restart y1rds` did not restart anything (services still "since 2026-09-08"); the second did
  (rts-epics@y1rds active since 17:08:48 EST). Then `systemctl restart` rts-daqd, rts-nds, rts-edc.
- Checks (M): `GOV_STATE` 48; `caget -g 15 GOV_THETA` returned 123456.789012 (double precision; set back to 0).
- Snapshot `~/y1rds_snapshots/y1rds_20261217_162504.json` (worker2) compare after restart: **V1-V4 OFFSET came back
  6400** (outputs off, SW2R 768), LES_YAW GAIN/SW1S, PD GAIN/SW1S, LASER GAIN/SW1S/SW2S, DRV/DRVMTRX values at 0.
  Restored by Molly: V1-V4 OFFSET 0, LES_YAW, PD, LASER (laser output then switched off in MEDM, SW2S 512).
  DRV_FREQ, DRV_TRAMP, DRVMTRX not restored (stator_osc_drive.py writes them at each run).
  **After any y1rds restart, run the snapshot compare before switching any output on.**
- Also today (analysis): the LES DC step with V_dc needs V1's output on (SUM step +0.095 on, −0.012/+0.000 in the two
  outputs-off tests) and each V_dc step rings the 0.72 Hz mode (step average over 63 steps,
  `analysis/ctr_s2_20261217/s1_step_average.png`): rotor motion in the soft sideways/tilt mode, not pickup.

### 2026-12-17 (local, EST) — CTR (V1) runs S1 and S2: driven z resonance found (live, worker2 session on Molly's typed go)
- Rest angle 160.70° (sd 0.05, rate 0; pinned centre since 12-04): unchanged overnight. The STATUS 208.5° was measured
  11-12 before the tilt-stage change, with the old centre.
- Outputs-off tests 10:35 and 10:45 (repeat with a fixed launcher; LES auto-stop watcher seen running, 13 readings).
- S1 10:55-11:22, FE 1481578266-1481579879: `sweep --interleave --f1 33.95 --f2 34.10 --repeats 4 --amp 200 --autostop 10`.
  Max 4.4σ (PIT, V_dc 4000), below the pass mark; the band was 0.45 Hz above today's line (33.55 Hz).
- S2 13:02-13:40, output on 1481586251-1481587897: `sweep --interleave --f1 33.40 --f2 33.80 --repeats 3 --amp 800
  --autostop 10`. **6.0σ in PIT and YAW at V_dc 4000; f0 33.528 ± 0.007 Hz, Q 350 ± 50** (D). No auto-stop (max 6.78);
  readback OFFSET 0, SW2R 768. SW2R bit 8192 seen only during the 2 s offset ramps.
- Data: Dropbox `spinup/2026-12-17/ctr_s1/`, `ctr_s2/`. Analysis: `analysis/ctr_s2_20261217/README.md`.
- DECISIONS 12-17: copy-only uploads into new dated folders need no go, only when nothing is running on worker2.

### 2026-12-16 (local, EST) — CTR (V1) stepped-sine sweep 32–35 Hz for the z resonance, side camera recording (live, worker2, Molly's go); GOV block files placed

- Before: `ctr_probe.py` (branch `ctr-probe`) reviewed; teardown fixed (14c2c45: safe teardown, signals, output off on any
  failure, readback). LES survey of existing data: one candidate, ~33.6 Hz, at rest and rotating, not in the drive
  (`analysis/les_zres_survey_20261216/README.md`, not reviewed). Worker2 sessions checked idle; front end at 15:20: V1–V4 OFFSET 0, SW2R 768, DRVON off.
- Test, outputs off: `python3 ctr_probe.py sweep --f1 32 --f2 35 --live` (~/wt_charge_out, 14c2c45). AC armed for FE GPS
  1481509208; V1_EXCMON ±40, OFFSET 1200, SW2R 768 (read 15:48); Ctrl-C at FE 1481509598, teardown readback 0 / 768 / 0 (M).
  First live use of the AWG sine on V1_EXC.
- Sweep: `python3 ctr_probe.py sweep --f1 32 --f2 35 --live --enable-outputs`: output_on FE GPS 1481509856 (15:56:23), AC from
  1481509879, V_dc 1200 up/down, ~10 s gap, V_dc 4000 up/down (vdc 4000 at 1481511709), ac_off 1481513554, output_off 1481513557
  (16:57:54). 40 counts AC, 0.05 Hz steps, 15 s, 244 segments. Mid-run read (15:57): V1 SW2R 1792, OFFSET 1200, EXCMON ±40,
  V2–V4 768 (M). Rotor at rest at start (side-cam snapshot at the 12-06 rest angle). Run log and schedule: worker2
  `~/wt_charge_out/ctr_probe_sweep_20261216_155622*.csv`.
- Final readback printed SW2R 1792 right after the 768 write ("NOT SAFE"); the MEDM screen showed the output off (Molly). Readback
  now waits 1 s (28fc3d7).
- Side camera (T0 settings, 425 fps): 15:53:50–17:00:01, 7 clips (13 + 10 min), 8.1 GB, gaps 1.2 s, 75 missed frames in 1.68 M;
  worker2 `~/wt_sidecam/camera_utils/side_camera/zmotion/ctr_sweep_20261216/`.
- Saw: FE − host time from the run log's four pairs spreads 9.5 s over the hour, growing steadily (M; cause not known: PV lag
  or clock rate). LES and OUT_DQ share the FE clock; camera alignment will use the AC edges in its own data.
- GOV block: `govern.c` (cgov) placed at `/opt/rtcds/userapps/mastqg/src/govern.c` (13278 bytes, matches cgov). Simulink edit
  in progress; no build yet.
- Analysis (gates G0–G3, pass marks set in advance): `analysis/ctr_sweep_20261216/` (pending).

### 2026-12-11 (local, EST) — Demo spin-up to ~0.5 Hz, no coasts (live, worker2, Molly's go)

- Ran (worker2 drive session): the 12-06 spin-up only, no `coast_series` and no brake (Molly: "just spin it up", "I'd rather not
  brake"). `brake_offsets.py run --map g1 --level 3200 --tol 0.1 --w-push-max 140 --spin-to 0.5 --stop-on-target 3 --stop-tol 0.05
  --fast-handover --duration 300 --enable-outputs --c-assumed-by-motion 0.030,0.0 --ncc-min 0.62 --dir 1 --live` (`~/wt_alt` bdda0a7),
  launched 13:35:26 (FE GPS 1481068863), field off 13:36:18. Imaging beam on (LES_SUM 14.8). Data `2026-12-11/laser/test_L3200_cbm/` (worker2).
- Saw (M): on target after ~26 s of drive (last 3 turns 0.478, 0.496, 0.496 Hz); left coasting for Molly to show on the camera.
  Overhead camera view unchanged vs 12-06/12-07 (shift < 0.2 px).

### 2026-12-09/11 (local, EST) — Spin-up past 1 Hz: gate plan for a `y1rds`-only model change; G2 LES-angle check on existing data (Mac only, no hardware)

- Did: read the spin-up notes, the AWG/TRAMP notes and the 11-02 commutation draft. No runs, no hardware, no cymac1.
- Molly (chat 12-11): target ≥ 1 Hz; do it as a change to `y1rds` only, not the 16 Hz EPICS helper (that one would recompile `y1dmd` too). Not yet a DECISIONS row.
- Gate plan G0–G5 (proposal, Molly to edit): revision section at the top of `y1rds_model_change_commutation.md`.
- G2 (LES as the angle sensor; Mac, existing 12-04/05 night data; D, not reviewed, interpretation not approved): drive off, a trap-aware Kalman filter on LES tracks the angle to 1.4–2.1° rms (map up to 13 h old, same direction). Drive on, the drive-off map fails (R² < 0), and a clock refit (±1 s) doesn't recover it. `analysis/les_angle_20261211/README.md`.
- G0/G1 (Mac sim, post-knock plant, level 3200; D, not reviewed, interpretation not approved): an in-model push-map governor deciding every cycle takes 0.5 → 1 Hz in ~8 s and holds ±1 % (12/12) even with the angle at 8/s over EPICS. It fails at 0/12 if the angle's timing is wrong by ≥ 16 ms (any route). `analysis/spin1hz_g0g1_20261211/README.md`.
- Step 1 (12-11/12, Mac only; branch `cgov` 336ea84, pushed; D, not built, not run on hardware):
  - Built: `lab_utils/rcg/govern.c`, the governor as a `y1rds` C block (23 inputs, 9 outputs); `lab_utils/govern_feed.py`, the worker2 sender; `lab_utils/rcg/GOVERN_EDITS.md`, the Simulink edit list for Molly.
  - Independent review (12-12) found two build blockers, both fixed. RCG's input check counts only 25 inputs, and the C file is included inside the cycle function. The 34-input trap-model version described earlier on 12-12 is withdrawn: it brought no gain in the sim.
  - Sim through the compiled C and the 8 Hz EPICS path: 12/12 reach 1 Hz and hold ±1 % (band 0.994–1.008). LEAD 20–35 ms: 24/24 cells pass.
  - Tracker noise measured from the December logs: 0.05° typical, 0.11° near 1 Hz, rare jumps.
  - Open: write loss at 1/40 per channel trips the watchdog (the real rate is unmeasured; the GOV_NACC monitor will show it); the gcc nested-function compile check (step 0) has not run.
  - Results: `lab_utils/rcg/test_govern_result.txt`, `scan_govern_result.txt` on `cgov`.
- Step 2 (12-12): Molly approved the block as of `cgov` 336ea84 and the edit list `GOVERN_EDITS.md`. Step 0 passed on worker2 (12-12, `cgov` 336ea84, compile only, nothing live): `gcc -fsyntax-only -Wall` on the nested include printed no warnings and NESTED-OK with conda-forge gcc 15.3.0 and system gcc 10.2.1 (Debian). cymac1's build compiler was not checked; the build log is the real test. Next: the Simulink edits and the build (step 3).
- Rollback prep (12-14, worker2, Molly; read-only, nothing driven): running `y1rds.mdl` committed to `main` as `models/y1rds.mdl` (bca687a; byte-identical to the Dropbox 09-08 copy; `/opt/rtcds/userapps/mastqg` is not under git/svn). Settings snapshot `python3 ~/y1rds_snapshot.py save` -> worker2 `~/y1rds_snapshots/y1rds_20261212_185521.json`, 946/970 channels from autoBurt.req; V1-V4 SW1R 12, SW2R 768, OFFSET 0, LIMIT 12800 (M). Picture of the edit on `cgov` (bf75e09). Discussed (not decided): speed above 1 Hz and a direct USB DAC route. Handoff: `lab_utils/GOVERN_HANDOFF.md`.

### 2026-12-07 (local, EST) — Two long free coasts to rest: hs060 (electrostatic start), optical075 (laser start) (live, worker2, Molly's go)

- hs060: spin-up `brake_offsets.py run --map g1 --level 3200 ... --spin-to 0.6 --c-assumed-by-motion 0.030,0.0 --dir 1 --live`
  (`~/wt_alt` bdda0a7), 12:00:43–12:05:50 (FE GPS 1480717145–1480717455); 0.60 Hz not reached, stopped on duration at 0.537 Hz.
  Free coast, laser 0, ND2 in, to 12:43:02 (1480719686; 2232 s). Final brake level 1600, 300 s, to 12:48:09.
- optical075 (ND2 out, Molly): same spin-up to 0.5 Hz, on target in 46 s (field off 12:58:54, FE GPS 1480720642); then
  `optical_laser.py <outdir> 1300 0.75 3600 300` (laser 1300 until 0.75 Hz, 60 min, or rise < 0.005 Hz over 5 min). Laser
  12:58:55–13:25:44 (1480722252), stopped by the plateau rule at 0.669 Hz (0.75 not reached). Free coast to 14:19:47
  (1480725503; 3242 s). Final brake to 14:24:54. Imaging beam on for both (LES_SUM 11.6–17.0).
- Data Dropbox `spinup/2026-12-07/long_coast/{hs060,optical075}/`.
- Analysis (deceleration vs speed, the 0.669 Hz plateau): `analysis/linear_term_20261207/README.md`. Interpretations not approved.

### 2026-12-06/07 (local, EST) — Beam-off night at level 3200 (live, worker2, Molly's go)

- Ran (worker2 drive session): the 12-04/05 command unchanged (`alt-order` bdda0a7), imaging beam off (Molly; LES_SUM 2.3 vs 11.9),
  `--outdir ~/spinup/2026-12-06/laser/nd2_alt_420_L3200_cbm_beamoff`, launched 20:14:30, series ended 09:33:31, brake to 09:38:38
  (FE GPS 1480708719 at shutdown). Side cam `loop_20261206_beamoff`, 269 clips. No V1/CTR or bench work between the nights.
- Saw (M/D): 104/104 on target, 0 trips or flags; laser effect +5.31 ± 0.69 µHz, scatter 2.50 (method B); beam off − on: Δγ off
  −0.15 ± 0.70, laser effect −0.65 ± 1.00 µHz (no beam effect seen at ~1.4 µHz, 2σ); γ rose ~258.5 → 263.4 µHz over the night again.
- Analysis: `analysis/night_L3200_20261204/README.md`. Interpretations not approved.

### 2026-12-04/05 (local, EST) — Night run at level 3200, imaging beam on (live, worker2, Molly's go)

- Ran (worker2 drive session): `coast_series.py` 11-28 command + `--level 3200 --c-assumed-by-motion 0.030,0.0` (branch
  `alt-order` bdda0a7), 52 pairs, field-off 16:22:23 (FE GPS 1480473350) to 05:43:19 (1480521044). Data Dropbox
  `spinup/2026-12-04/laser/nd2_alt_420_L3200_cbm/` (rclone-checked; Basler AVI deleted locally). Side cam `loop_20261204_night`.
- Saw (M/D): 104/104 coasts on target, 0 trips or flags; laser effect +5.96 ± 0.72 µHz, pair scatter 2.61 µHz (method B at
  0.485 Hz); pair-mean γ rose ~257.7 → ~261.2 µHz over the night in both laser states (unexplained).
- Analysis: `analysis/night_L3200_20261204/README.md`. Interpretations not approved.

### 2026-12-04 (local, EST) — T0: vertical-resonance search in existing side-camera and LES data (no hardware, Mac + worker2 helper read-only)

- Did: side-cam plate edge vs screw spectra, 71 clips of 30 s at 425 fps (`analysis/t0_fz_20261204/fz_sidecam.py`, `fz_summary.py`;
  clips `loop_20261204_gateC` 0–1, `_gateC_c` 0–5, `_gateC_b` 19–81); LES line analysis by the worker2 charge-state helper (NDS only).
- Saw (M): one narrow line 5–200 Hz, ~33.5 Hz (33.2–33.9, wanders ~0.1 Hz per minute), ~4–20 µm per 30 s clip at the plate edge and
  in the tab tops, absent from the screw; same line in LES PIT/YAW/SUM, strongest in PIT, in every rotor state. Q not measured.
- Analysis: `analysis/t0_fz_20261204/README.md`. Interpretations not approved.

### 2026-12-04 (local, EST) — Gate C: spin-ups at level 3200 (live, worker2, Molly's typed go per try)

- Ran 00:08–10:31 (worker2 drive session): spin-ups at `--level 3200` from rest, same direction and reversal, c-assumed 0.0 / 0.030,
  then `--c-assumed-by-motion 0.030,0.0` (alt-order bdda0a7, committed on worker2, not pushed). Data `~/spinup/2026-12-04/gate_c/`;
  side camera `loop_20261204_gateC*` (night folder on Dropbox, rclone-checked, local deleted).
- Saw (M): fixed leads fail one direction each; lead by velocity sign passes all start types (reversals 41 s / 68 s); orbit centre
  0.08–0.11 px from the post-knock baseline; heights within 0.3 µm on clean same-direction pushes. Also from existing data: the 12-01
  17:33:51 knock reversed the free-coasting rotor +0.40 → −0.68 Hz.
- Analysis: `analysis/spinup_g2_20261203/README.md` (Gate C, knock), `charge_explainer.html`. Interpretations not approved.

### 2026-12-04 (local, EST) — V1 (centre electrode) DC steps 1600/3200/4800 counts, output on (live, worker2, Molly)

- Ran (worker2, Molly's terminal): `bash ~/wt_v1steps/lab_utils/charge_control/v1_steps.sh` (branch `v1-steps`
  0bb3176, first hardware run). Output on 13:52:07, steps 30 s on / 30 s at 0: 1600 @13:53:07, 3200 @13:54:07,
  4800 @13:55:08, 1600 @13:56:08, 3200 @13:57:08, 4800 @13:58:09; offset 0 and output off 13:59:12. Readbacks
  matched every write; final OFFSET 0, SW2R 768 (M). Log `~/wt_charge_out/v1_steps_20261204_135159.csv`; its FE GPS
  column is rounded by `caget -t` (1.48046e+09), so FE times come from `V1_OUT_DQ`.
- Saw (M, Molly): scope on the HV amp output shows V1 switching on and off with the steps; amplitude not recorded.
  Volts at the CTR not measured (screws inside the closed chamber); 0.0124 V/count assumed (≈ 20/40/60 V).
- Rotor swinging ~±30 deg. Overhead tracker restarted 13:54:43 (stopped ~13:53 to free the camera), so the first
  1600 step and the start of the first 3200 step have no angle data; CSV
  `~/spinup/2026-12-04/v1_steps/tracker/blob_live_gps1480445702.csv`.
- Saw (worker2 helper, read-only; M/D, not reviewed): tracker swing centre shifts −0.10 to −0.17 deg at each of the 4
  covered steps and returns at each return to 0 (control sd 0.015); period −9 to −29 ms; neither scales as V². LES: no
  change. Side camera (plate edge): no height change, 1 sd 0.36 µm. LES swing frequency (comb fit) faster at all six
  steps (period −9/−14/−27 ms at 1600/3200/4800, null 0.8 ms), agrees with the tracker; no new spectral lines at 4800;
  a ~33.5 Hz line present throughout (origin unknown). Live `DAQ-DC0_GPS` reads ~3 s behind DQ
  timestamps. Details: `analysis/charge_state_20261203/HANDOFF.md` (START HERE).

### 2026-12-03 (local, EST) — First V1 (centre electrode) writes: output switch by hand and student script at 400 counts (live, worker2)

- Ran (worker2; Molly by hand and the student's `lab_utils/charge_control/voltage_on_off.py`, branch `charge-control`,
  checkout `~/rds-code/Decay-Sail`, with Molly's local edit offset 0 -> 400): `V1_OFFSET` steps and `V1_SW2S` 768/1792.
  Times from NDS (`V1_OUT_DQ` 1024 Hz, `V1_SWSTAT` 16 Hz), collected read-only by the worker2 helper session; local
  times from series.csv host/FE pairs (±1 s). Shell history has no timestamps.
- V1 offset stretches (M; FE GPS start, level, V1 output switch): 1480379941 (14:27:28) 100 counts, 18 s, output off;
  1480385612 / 5649 / 5701 (16:01:54, 16:02:31, 16:03:23) 400, output off; 1480385870 / 5928 (16:06:11, 16:07:09) 400,
  output on; 1480388003 (16:41:43) and 1480388650 (16:52:29) 400, output on only during the step (script). Each 400
  step lasted 5.6 s.
- V1 output switch on (M, SWSTAT 44032 -> 48128): 16:05:07-16:18:48, 16:23:04-16:28:41, 16:39:54-16:40:00 (by hand,
  offset 0 except the two steps above), plus the two script steps. A 1 s SWSTAT bit-29 pulse accompanies every level
  change (TRAMP 1 s); meaning unconfirmed. At 17:33: V1_OFFSET 0, SW1R 12, SW2R 768, DRVON off (M).
- **Overlaps (M, times; no effect established):** the 14:27 100-count step fell in coast O08 of the beam-on pre-charge
  run (`~/spinup/2026-12-03/laser/nd2_alt_420_beam_on_pre`, 55-73 s after field off), output switch off; Molly by hand,
  showing the student the channels (no output toggle). OUT_DQ is upstream of the output switch (`voltage_steps.py` docstring), so with the output
  off nothing is expected at the electrode (D). The 16:05-16:07 V1 output-on and two 400-count steps coincide with the
  lighting_check free coast stopping on its own from ~0.23 Hz (16:05:27-16:07:27, per its run log); coincidence in
  time only, not examined. The 16:52 step fell inside the `spin_m1` spin-up (band miss, as this morning's dir -1
  spin-ups). V1 was written while another run was live at 14:27 (output off) and 16:52 (output on).
- Not measured: volts at the CTR screw (no meter on it), V1 V/count on the DC path, what else sums into the V1 input.
- Files: worker2 `~/wt_charge_out/v1_out_last4h_20261203.txt`, `v1_swstat_20261203.txt` (not uploaded). Plan:
  `analysis/charge_state_20261203/HANDOFF.md`.

### 2026-11-28 (local) — Laser set to 0; `alt-order` check; ND2 420 s run in alternating order (+ - - +) (live, worker2, Molly's typed go)

- Ran (worker2): 08:03:42 laser `LASER_OFFSET` 1000 -> 0 on Molly's go (FE GPS 1479924356, readback 0). `alt-order` live check 08:05 (result not relayed to the Mac). From 09:59:26 (FE GPS 1479931304) to 23:33:09 (final brake end, FE GPS ~1479980190): `coast_series.py --spin-fast --coast 420 --pairs 52 --order alt --laser-pattern off,on,on,off --laser-on 1000 --laser-off 0 --laser-settle 30 --ncc-min 0.62 --live` from `~/wt_alt` (branch `alt-order` e0dc3f9, on worker2 only, not pushed). ND2, imaging beam off, knobs X +27 Y +22, laser aim as re-aimed 11-27. Laser restored to 0 on exit; still 0 on 2026-11-29 07:55 EST (caget, PD 0.777).
- Pairs (D): coast order + - - + ...; pair k = coasts 2k-1, 2k, so odd pairs are + then -, even pairs - then +; dgamma = gamma(-) - gamma(+) either way. Laser state per pair in ABBA blocks of 4 pairs; 26 off pairs and 26 on pairs, 13 of each order in each state.
- Result (worker2, analysed 11-28 23:33-23:50; M = from data, D = derived): 52 pairs, 104/104 coasts on target, 0 band misses, 0 stops, tracker 0 dropped frames (ncc median 0.945). **Laser effect on dgamma, on - off: +6.63 +- 0.74 uHz** (D; error sqrt(sem_on^2 + sem_off^2)); ABBA 13 blocks +6.63 +- 0.60; linear drift fit +6.63 +- 0.71 (drift -2.69 uHz over the run). Expected +5.3 +- 0.5 (11-27: +4.92 +- 0.73). dgamma off -5.04 (sd 2.44), on +1.59 (sd 2.86); pair scatter 2.63 uHz; pair-mean gamma off 274.10, on 273.98, heating check -0.12 +- 0.38. By order: + - pairs +6.89 +- 0.90, - + pairs +6.36 +- 1.18; order difference laser off +0.48 +- 0.97, on +1.01 +- 1.13. Precision x sqrt(h) 2.7 (D, 13.6 h). PD coast-window means (M): on 7.016, off 0.282, step 6.734 (11-27 same method: 6.739).
- Flagged, not the headline (D): block 10 (pairs 37-40) ABBA value +0.8, both laser-on pairs negative (-7.0, -3.8), PD and tracking normal, long spin-ups (O76 75.8 s, O78 141.2 s); without it +7.11 +- 0.65, scatter 2.24 (48 pairs). Residual dgamma vs integrated temperature r +0.35 (p 0.011); vs total spin-up time r -0.30 (p 0.030, rho -0.03); before 17:00 +7.61 +- 0.63 (scatter 1.62, 27 pairs), after +5.44 +- 1.30 (scatter 3.16, 25 pairs). Unexplained.
- Frozen G3: FAIL (r +0.165, p 0.42, shift fraction 0.24 vs < 0.05). **Caveat:** `g3_hill.py` (line 58) takes coast direction from step parity, so on this alternating-order run it used only the 26 + - pairs and dropped the - + pairs; the frozen scripts were not edited. The G3 number is not a valid test for this run.
- Data: worker2 `~/spinup/2026-11-28/laser/nd2_alt_420/` (Dropbox `spinup/2026-11-28/laser`, rclone check 0 differences 23:43; AVIs deleted locally). Analysis files there: `laser_effect_summary.txt`, `pairs_summary.txt`, `tilt_log.csv`, `laser_pd_log.csv`, `temperature_vs_pairs.txt`, `spinup_residuals.txt`, `spinup_by_type.txt`, `analysis/g3_frozen_test_nd2_alt_420.json`. Interpretations not approved.

### 2026-11-27 (local) — Laser spot check and re-aim (beam was on the sail's bottom outer edge); PD lamp test; overnight ND2 420 s interleaved run launched (live, worker2, Molly's typed go each step)

- Ran (worker2): slow carry `stator_osc_drive.py hold --felec 0.16 --amp 6400 --duration 1800 --enable-outputs --live` 13:44:38-13:52:39 (FE GPS 1479858343-1479858809); 0.5 Hz governor hold `brake_offsets.py run ... --spin-to 0.5 --stop-on-target 0 --duration 1200 --live` from 13:53:19 (FE GPS 1479858849), ended 14:07 when lamps went off (ncc < 0.7, field off, not relaunched); side camera lights off `side_cam.py record -e 1 -t 60` 13:58-13:59. Overnight from 14:21:01: `coast_series.py --spin-fast --coast 420 --pairs 52 --laser-pattern off,on,on,off --laser-on 1000 --laser-off 0 --laser-settle 30 --ncc-min 0.62 --outdir ~/spinup/2026-11-27/laser/nd2_tuned_420_reaimed --live`, ND2, imaging beam off, knobs X +27 Y +22, end estimate 04:20-11:00.
- Saw (M = Molly by eye): before re-aim the beam hit the bottom outer edge of the sail (too low, too far left, her view); re-aimed up and right, beam then on the sail and fully on the PD. Rotor never made a full turn in the slow carry (agrees with 11-11). Side-cam spot after re-aim (477, 366) full-frame px vs 11-17 ND3 spot (470.7, 375.0) (M). PD at laser 1000: 7.2 -> 5.9 at 13:57:33, back to 7.22 at 14:12:10 when chamber lamp 2 came on; overhead lights and lamp 1 no step above sd 0.57 (M), so lamp 2 light on the PD, and the re-aim did not change the laser-on PD (last night 7.29). PD spikes to 70-880 at 14:07:10-14:08:09, cause not confirmed. Spot radius on the sail, interim (worker2): top view cannot isolate the laser (Basler never dark, no laser-off frames); side cam projected r ≈ 0.75 ± 0.15 mm (11-17: 1.34 mm), ASSUMING camera and axis unmoved since 11-17 (not verified), i.e. near the wing inner edge (0.88 mm) [withdrawn by Molly 2026-11-28: camera-unmoved assumption not verified; see the 2026-11-17 side-camera entry]; spot half-max ~0.3 × 0.65 mm. Re-run of the 11-17 lever-arm script after the run; needs a backlit side clip to re-measure the axis.
- Overnight result (M; 14:21-04:12, 52 pairs / 104 coasts all on target, 0 band misses, tracking rule clear on every coast, tracker 0 dropped): laser effect on dgamma = gamma(-) - gamma(+), on - off, +4.92 +- 0.73 uHz (ABBA 13 blocks +4.92 +- 0.80; expected +5.3; last night +1.48 +- 0.95); pair scatter 2.60 uHz (last night 4.73); dgamma off -3.39 (sd 2.77), on +1.53 (sd 2.48); pair-mean gamma 273.3, heating check +0.10 +- 0.51; precision x sqrt(h) 2.7 (11-24: 3.3; 11-18 ABBA without O39: 4.1). Frozen G3 FAIL (r -0.195, p 0.17, angle sd 0.038 deg). Off-state dgamma vs + spin-up duration pearson +0.43 (p 0.03), one of 14 tests, others |rho| < 0.35; none on 11-24. First 2 h vs rest across 5 nights: laser-off offset more negative early on 4 of 5 (scratch script, D). Laser left at 1000 after the run. Branch `alt-order` e0dc3f9 on worker2 (`--order alt`, + - - + ...), committed on Molly's go, not pushed; live check pending.
- Data: worker2 `~/spinup/2026-11-27/laser/spot_check/` (README.txt; on Dropbox), run in `~/spinup/2026-11-27/laser/nd2_tuned_420_reaimed/` (Dropbox, verified; AVIs deleted locally).

### 2026-11-24 (local) — Tilt tuning steps 11-21 (best X +27 Y +22, gamma ~272 uHz), beam-off test, laser check; overnight ND2 fast interleaved run launched (live, worker2, Molly's typed go each run)

- Ran (worker2 `~/wt_fh`, fast-handover 13349cb): steps 11-21 as `coast_series.py --spin-fast --coast 420 --pairs 1 --ncc-min 0.7 --outdir ~/spinup/2026-11-23/tilt/step_NN --live`, 11:09-17:10, tracker headless re-centred before each move. Laser check 17:15-17:17 (laser 0 -> 1000 -> 0, rotor at rest). Overnight from 17:22:31: `coast_series.py --spin-fast --coast 300 --pairs 60 --laser-pattern off,on,on,off --laser-on 1000 --laser-off 0 --laser-settle 30 --ncc-min 0.62 --outdir ~/spinup/2026-11-24/laser/nd2_fast_tuned --live`, ND2 in, imaging beam off, expected end ~05:00.
- Saw (M): gamma at 0.465 Hz 305.0 (+15/+15) -> 271.7 at X +27 Y +22 (step 16; -41 % vs 457.9 at X 0 Y 0); +/-3 holes from there worse by 3-4 uHz (steps 17, 18). Repeats at X +27 Y +22: 272.7, 272.7, and 273.1 with the imaging beam off (step 21); splits 3.7, -0.3, 12.8, 10.4 uHz. Knob return error 0.2 px. Second failed reversal (step 17, after Y -3; plateau at +0.2 Hz for ~240 s). No split correlate found in 18 pairs. PD at 1000 counts 7.31, off 0.42 (11-23: 7.37/0.58).
- Overnight result (M; 17:23-05:26, 60 pairs, 1 band miss excluded (pair 42, slow - reversal); tracking rule clear on all 120 coasts): laser effect on dgamma = gamma(-) - gamma(+), on - off, ABBA +1.48 +- 0.95 uHz (simple +1.77 +- 1.24; expected +5.3; 11-18 ABBA +5.19 +- 1.02); pair-mean gamma 273.6 (on - off +0.42 +- 0.91, no heating); pair scatter 4.73 uHz (11-22: 4.15); dgamma off -4.71 (X 0 Y 0 nights -5.1 to -5.6). Frozen G3 test FAIL (r +0.21, hill angle sd 0.030 deg, too little angle spread), air dT term no effect. Spin-ups + median 45 s, - 55 s, no failures. PD on 6.8-8.0 over the night.
- Data/analysis: worker2 `~/spinup/2026-11-23/tilt/`, `~/spinup/2026-11-24/laser/`; split table Dropbox `spinup/2026-11-23/tilt/split_scatter_check.csv`. `analysis/tilt_tuning_20261123/HANDOFF.md`.

### 2026-11-23 (evening, local) — Tilt tuning: 10 steps, gamma 457.85 -> 317.5 uHz (live, worker2, Molly's typed go each step)

- Ran (worker2, branch fast-handover 13349cb): per step `coast_series.py --spin-fast --coast 300|420 --pairs 1 --outdir ~/spinup/2026-11-23/tilt/step_NN --live`, laser 0, tracker headless; readout `analysis/tilt_tuning_20261123/tilt_readout.py`. Steps 01-10, 14:04-18:03 (worker2 clock). Molly turned the stage wheels between steps (X front corner, Y by the bellows, in holes from today's zero marks); tracker re-centred before steps 07-10 to a predicted pin.
- Saw (M): X 0 Y 0 reproducible (3 steps, gamma pair mean 457.8-457.9 uHz). X +3 -22.6, Y +3 -26.2, X -3 about +29 (+ coast only; that step's reversal stalled). Along the diagonal X=Y = +3/+6/+9/+12: 412.3 / 378.3 / 345.5 / 317.5 uHz (tau 36 -> 52-53 min), still falling, no minimum yet. Tilt slides the camera view ~0.6 px per hole; r_px swings and part of the probe-step hill changes were pin-offset artefacts (orbit radius 23.35 px throughout). Knobs left at X +12 Y +12. Table and next steps: `analysis/tilt_tuning_20261123/HANDOFF.md` (interpretations not approved).
- Long coast at X +12 Y +12 (`--coast 28800 --pairs 1 --no-final-brake`, outdir `~/spinup/2026-11-23/tilt/overnight_coast`), field off 18:09:58, ended early 20:48 by Molly (SIGINT, no field action). Saw (M): gamma at 0.465 Hz 322.4 +- 0.5 uHz (step 10 + dir: 321.2); rotor stopped after 775 turns (~70 min); gamma rises as speed falls (worker2 band fits: 319 at 0.475 Hz, 374 at 0.375, 607 at 0.275). Upload of `2026-11-23/` started 20:48.

### 2026-11-23 (local) — ND2 fast-cycle run (3 attempts, stopped for tilt tuning); drag timeline; tilt-tuning setup

- Ran (worker2, branch fast-handover 13349cb, Molly's typed go each time): `coast_series.py --spin-fast --coast 300 --pairs 50|45 --laser-pattern off,on,on,off --laser-on 1000 --laser-off 0 --laser-settle 30 --ncc-min 0.62 --outdir ~/spinup/2026-11-23/laser/nd2_fast --live`. ND2 in. Attempt 1 10:45–10:57 (worker2's watchdog tripped on laser ≠ 0 by design; replaced by one allowing {0, 1000}); attempt 2 10:59–11:52 (aborted at O10: an AnyDesk connect stalled the tracker's --show window, brake saw no fresh angle for 0.25 s); attempt 3 from 12:01 with the tracker headless (--snapshot), stopped by Molly for tilt tuning (final step count: worker2's report). Files of attempts 1–2 in `attempt1_aborted/`, `attempt2_stopped/`.
- Saw (M): all steps on target; reversals median 31.5 s (attempt 2), 38 s (attempt 3); PD at 1000 counts 7.37 mean on, 0.58 off (11-18 ND2: 7.30). TSP01B logger ran throughout (one probe, air).
- Analysis (M/D, not approved): drag timeline Sept–Nov, `analysis/drag_timeline_20261123/` — γ doubled between 10-11 and 11-12, the added part friction-like (γ = a + b/f). Tilt-tuning readout and plan: `analysis/tilt_tuning_20261123/HANDOFF.md` (stage: two corner wheels X front, Y by the bellows, 6 holes per turn, ~0.02° per hole assumed).

### 2026-11-22 (local) — 5-min coast run, 40 pairs, laser 0 (live, worker2, Molly's go)

- Ran: `coast_series.py --spin-fast --coast 300 --pairs 40 --live` (branch fast-handover 13349cb), 08:28:51–16:03:50; tracker gps1479389296; host−FE 315947301.3 (start). Laser 0 throughout, watchdog never tripped.
- Saw (M): 80/80 steps on target; spin-up from rest 51.7 s; reversals median 34.2 s (24.5–73.2, n 79); pair period 11.4 min; τ 36.4 min. Frozen G3 hill-angle test PASS (r +0.64); pair scatter 4.15 µHz. `analysis/laser_injection_20261116/HANDOFF.md`.
- Data: Dropbox `spinup/2026-11-22/fast_5min/` (rclone check 0 differences, local AVI deleted); TSP01B CSV re-uploaded to `spinup/2026-11-17/env/` (logger running since 11-17, never stopped).

### 2026-11-21 (local) — Laser damping run at 1300 counts; Phase B electrostatic spin-up/reversal (live, worker2, Molly's go)

- Lab state: ND2 removed (no ND in the laser path); 405 nm imaging beam back on (LES weak but present). Laser limit ≤ 1300 counts (Molly); LASER_OFFSET 0 except deliberate laser runs.
- Ran (damping_1300): `damping_laser.py 1300` on worker2, laser on 15:25:13–16:21:25 (FE ~1479348710 at laser-off; 1300 counts → PD 1740–1786, ~8.0 mW D), then free coast to 16:45:35 and a final brake (level 1600, 300 s). Tracker gps1479326928.
- Saw (M): laser plateau 0.605–0.606 Hz; coast 0.59 → 0.28 Hz; τ 39.9 min at 0.50–0.59 Hz (Sept 85.5), 33.9 at 0.40–0.47; wobble not lower at 0.5–0.6 Hz; torque noise while laser-held 3–9× the free coast. Analysis: `analysis/laser_injection_20261116/damping_1300.py`, HANDOFF.
- Ran (Phase B, laser 0 throughout, 1 Hz log): worker2 driver of `brake_offsets.py run --map g1 --enable-outputs --live --level 1600 --spin-to 0.5 --tol 0.1 --w-push-max 140 --stop-on-target 3 --stop-tol 0.01` (R7: `--stop-tol 0.1`), spin-up B1 + reversals R1–R7 with 5-min coasts, then final brake; FE GPS ~1479360380 to ~1479364517 (19:35–20:44). Settings from the Phase A simulation, `analysis/spinup_phaseA_20261121/README.md`.
- Saw (M): all 8 steps on target, no aborts. B1 61 s; reversals 82–149 s (3 of 6 ≤ 90 s); brake half 10–20 s, the spread is deadband hunting (overshoot to 0.53–0.55 Hz) before 3 turns within 1 %. R7 (stop-tol 0.1) 102 s, of which ~55 s a stall swinging after the brake, then 37 s to 0.5 Hz. Each 5-min coast lost 0.055–0.065 Hz. Rotor left swinging ±67°.
- Data: Dropbox `spinup/2026-11-21/laser/damping_1300/`, `spinup/2026-11-21/phaseB/` (table.txt; rclone check 0 differences; worker2 AVIs deleted). Also today (analysis): G1, Sept/Oct LES wobble, air temperature vs pair Δγ (reviewed), all in `analysis/laser_injection_20261116/HANDOFF.md`.

### 2026-11-18/19 (local) — Laser injection: ND2 interleaved run, 40 pairs (live, worker2, Molly's typed go)

- Ran: `coast_series.py --pairs 40 --laser-pattern off,on,on,off --laser-on 1000 --laser-off 0 --laser-settle 30 --ncc-min 0.62 --outdir ~/spinup/2026-11-18/laser/nd2_run --live` (worker2 `~/wt_li`, laser-interleave 60a4d3b), 11:51 11-18 to 04:16 11-19, FE GPS 1479072968 to ~1479132100 (last coast end 1479131790 + final brake). ND2 in; 405 nm imaging beam off. Tracker 18 h, 0 dropped frames, ncc ≥ 0.824; TSP01B logging.
- Saw (M): 80/80 coasts on target. Laser on − off Δγ, all 40 pairs = +7.4 ± 2.6 µHz (median-based +5.7 ± 1.8; +5.3 ± 1.6 without the O39 pair); expected +5.3 (D, PD step 6.77 counts = 30.5 µW). O39 (+, laser off, 19:34–19:44) ~9 % extra drag from ~19:38, cause unknown. Air probe dipped to 17.6 °C 23:50–00:15 with the internal sensor and humidity unchanged. Rotor left swinging ±51° after the final brake.
- Data: Dropbox `spinup/2026-11-18/laser/{nd2_run,pd_trend}` (rclone check 0 differences; worker2 AVI deleted). Analysis: `analysis/laser_injection_20261116/HANDOFF.md`, `nd2_checks.py`; PI notes https://claude.ai/artifact/GjDhtekFq9DRv4JHaZfYJJ.

### 2026-11-17/18 (local) — Laser injection: ND3 interleaved night, 24 pairs (live, worker2, Molly's typed go)

- Ran: `coast_series.py --pairs 24 --laser-pattern off,on,on,off --laser-on 1000 --laser-off 0 --laser-settle 30 --ncc-min 0.62 --outdir ~/spinup/2026-11-17/laser/nd3_night --live` (worker2 `~/wt_li`, laser-interleave 60a4d3b), 18:16 11-17 to 04:34 11-18, FE GPS 1479009564 to ~1479046700 (last coast end 1479046394 + final brake). ND3 in; 405 nm imaging beam off (Molly). Tracker 12 h, 0 dropped frames. TSP01B logging (`spinup/2026-11-17/env/`); pressure not logged (Edwards serial silent).
- Saw (M): 48/48 coasts, 44 on target (O08, O20, O26, O38 stopped on duration at 0.50–0.51 Hz, fit normally). Laser on − off Δγ = +2.05 ± 1.47 µHz, expected +0.63 (D, PD step 0.80 counts = 3.6 µW). Asymmetry +1.34 %. Pair scatter sd 3.3–3.9 µHz. Air near the table cycled ~150 mK at the pair period during the run only. PD light step +0.37 counts at 22:42 (cause unknown). Rotor left swinging ±44° after the final brake.
- Data: Dropbox `spinup/2026-11-17/laser/{nd3_night,pd_trend}`. Analysis: `analysis/laser_injection_20261116/HANDOFF.md` (ND3 section); PI notes https://claude.ai/artifact/VFEHy8w4Q99bQNoNwEJijz.

### 2026-11-17 (afternoon, local; entry backfilled 2026-11-30) — Side camera installed; laser spot on the sail and lever arm (worker2, Molly in lab)

- Camera (M): IDS UI-154xLE-M = Thorlabs DCC1545M, s/n 4103326806, mono 1280x1024, 5.2 um px, rolling shutter, USB 2.0; `ueye` conda env. Stable up to 35 MHz pixel clock (20 fps full frame); 43 MHz gives USB transfer errors. Code `camera_utils/side_cam.py` (`info`, `snap`, `live`, `record`; typical `side_cam.py record --pixel-clock 24 -e 1 -t 60 --tag TAG`, FFV1 AVI + CSV, GPS-stamped), branch `side-camera` on worker2 (`~/wt_sidecam`, head 3c12597, one commit on 4c426a3), pushed to origin 2026-11-30 ~16:10 on Molly's typed go, not merged. That commit carries its own copy of this entry: keep one when merging.
- First frame 12:50 (dark, lens not yet set). Molly mounted it at the chamber viewport with a backlight, aimed and focused it (~13:20), moved it closer (~13:35). Laser spot found ~14:00 at ND3 (M): fixed at (470.7, 376.6) full-frame px. Recordings while spinning 14:33-15:12 (ND3, then ND4); the Basler tracker ran alongside with 0 missing frames in 28,237.
- Result (D, scale from the backlit 1 ms recording assuming the logged sail geometry, wing tips r 1.88 mm, not re-measured): 9.3 ± 0.3 px/mm; rotor axis x 483.2 ± 0.2 px; **beam 1.34 ± 0.05 mm from the axis** (projected; true lever arm × cos of the unknown beam-to-camera angle, judged ≲10°); spot FWHM ≈ 0.35-0.55 mm radial × 0.55-0.75 mm tall; beam on a wing from −47° to +27° of face-on (geometric ±44.5°), twice per turn; no beam walk ND3 → ND4 (≤ 0.04 mm). Two faint side flashes at 5.5 / 3.4 mm from the axis, unexplained.
- Data: Dropbox `spinup/2026-11-17/side_camera/` (HANDOFF.md, review images `spot/review_1417/`), videos `videos/side_camera_2026-11-17/` (4.1 GB, rclone check 0 differences). Used later: light budget 11-19 (`analysis/laser_injection_20261116/HANDOFF.md`), re-aim spot check 11-27 (interim r ≈ 0.75 ± 0.15 mm, then 0.60 mm from an overlay, both assuming camera and axis unmoved; **withdrawn by Molly 11-28**, redo recipe in the branch's `camera_utils/side_camera/HANDOFF.md`, uncommitted on worker2).

### 2026-11-16 (evening, local) — Laser injection: blocked / ND1 pairs, interleave hardware check, overnight ND4 interleaved (live, worker2, Molly's typed go)

- Setup: 660 nm laser, `LASER_OFFSET` 1000 = 3.08 mW on the Ophir just before the chamber window (Molly); beam on one side of the sail. PD after the ND, before the chamber: 222 counts/mW (`analysis/calibration_history.md`). Tracker re-centred to (128.62, 176.54) from a rest clip (board shift vs 11-12 still); laser-on rest clip: no ncc change (scattered-light check).
- Runs (`coast_series.py`, voltage-steps 6e861aa, `--ncc-min 0.62`): off1 (1 pair, beam blocked before the chamber, FE GPS start 1478919846), on (1 pair, ND1 0.30 mW, from 1478921892, ended early by STOP). All four spin-ups on target, end states clean.
- Seen (M, `gamma_mid` at 0.435 Hz): off1 Δγ = +0.90 ± 0.27 µHz; ND1 Δγ = +53.11 ± 0.21 µHz (γ(+) −27, γ(−) +25 µHz; mean γ −0.9). Laser torque ~7.9e-16 N m, ~2.6e-15 N m/mW at the window (D, I ±10 %). off1 is +6.7 µHz from the 11-14/15 mean (−5.77, sd 2.12): unexplained. Lab busy from ~18:00 (logged).
- Interleave: `coast_series --laser-pattern` (branch laser-interleave 60a4d3b). Check A (offset 1000→0→1000 by hand): PD back within 1 % in ~10 s, steady within 0.3 %. Check B (stub brake, laser only): switching, logging and restore correct. PD at offset 0 reads ~1.1 counts above the covered-PD dark with ND1; this is room light, not laser leakage (corrected 2026-11-18: the off level does not fall with ND3/ND2, so leakage at offset 0 is consistent with 0).
- Overnight: ND4 in (~0.31 µW, ~0.7× recoil, ND4 transmission not yet measured), `--pairs 24 --laser-pattern off,on,on,off --live`, pid 752075, from 19:43 local (FE GPS 1478928294), outdir worker2 `~/spinup/2026-11-16/laser/night_nd4_il`.
- Data: Dropbox `spinup/2026-11-16/laser/`. Analysis: `analysis/laser_injection_20261116/` (HANDOFF, `coasts.py`, `pair_panels.py`).

### 2026-11-14 (night) — Overnight coast series: test pair, then 30 pairs launched (live, worker2, Molly's typed go)

- Code: voltage-steps 6e861aa (`lab_utils/coast_series.py`: pairs of spin-up +, 600 s coast, spin-up -, 600 s coast, then a final brake; brake_offsets settings as C1-C6; `brake_offsets.py` now turns the field off on SIGTERM/SIGHUP, Mac kill test); feedback-drive e3db19f (tracker `--video-every 10`: tracks all 50 fps, saves 5 fps, ~0.66 GB/h). Launched detached (`setsid nohup`; tmux does not work on worker2).
- Tracker (pid 586696, gps1478746563, centre 131.03,178.79): at rest 208.89 deg (11-12: 208.48), ncc 0.92 at rest (11-12: 0.95), dip to 0.73 at 300-345 deg while rotating (11-12: 0.78-0.84). Cause unknown.
- Test pair (`--pairs 1`, host 1794711504-1794713648): O01 (+1) from rest 270 s, on target (0.4965 Hz); O02 (-1) braked the + rotation in ~40 s, reversed, then held 0.46-0.485 Hz and stopped on the 360 s duration (not on target; coast from ~0.48 Hz). Coasts ~-0.013 Hz/min, as 11-12. Final brake 0.36 -> 0.04 Hz in 25 s. End state at rest. Data Dropbox `spinup/2026-11-14/overnight/test/`.
- Overnight: `coast_series.py --pairs 30 --ncc-min 0.62 --live` (ncc stop lowered from 0.70 for the 0.73 dip; a lost dot reads ~0.5), started 23:06 local (host ~1794715587), pid 589641, Folder worker2 `~/spinup/2026-11-14/overnight/series/`.
- End (11-15): "series ends: pairs done" 12:54:37, final brake 300 s, front end at rest (OFFSET 0, SW2R 768, OUTMON 0, caget 13:20). 49/60 on target (+1 29/30, −1 20/30; O04, O20, O56, O60 never over the top). Tracker stopped 13:24 (Molly's go): 2,785,195 frames, 0 dropped, ncc min 0.725. LES fetched FE GPS 1478767437–1478817856 (15 files, no gaps). All uploaded to Dropbox `spinup/2026-11-14/overnight/{les,series,tracker}` (rclone check 0 differences); tracker AVIs (9.4 GB) then deleted on worker2 (standing OK). Analysis: `analysis/overnight_20261114/README.md`.

### 2026-11-12 (night) — Rest angle after the camera move (worker2, read only, Molly's yes)

- Tracker only (`live_blob_track.py --centre 131.03,178.79 --duration 120`), no EPICS writes; front end at rest before and after (OFFSET 0, SW2R 768, OUTMON 0, DRVON OFF). Start host 1794538918.67, gps1478574136, 6001 frames, 0 dropped.
- Rotor still (p-p 0.82 deg, no drift). **Median 208.48 deg** (mean 208.479, sd 0.228; ncc median 0.948), matching 208.5 before the move: no angle offset at rest. Files: worker2 `~/spinup/2026-11-12/rest_angle/`, Dropbox `spinup/2026-11-12/rest_angle/` (rclone check 0 differences; the tracker always writes an AVI, 215 MB, kept).

### 2026-11-12 (evening) — Earlier tilt optimisation recorded (Molly, recalled; no runs)

- October 2025, **old rotor (no cutouts)**: Molly scanned tilt on both axes and minimised the first-mode (libration) frequency. Quadratic fits gave minima at x ≈ −0.53°, y ≈ 0.01° (f₀ ~0.10 and ~0.19 Hz). **Moving to the f₀ minimum made the damping worse.** Damping from Molly's slide (exponential fits to ln ω; old rotor):
  - pre tilt stage: γ ≈ 1.3e-3 /s, τ ≈ 15 min (SNR 0.22 in 1 s, 13 in 1 h);
  - after the tilt "improvement": γ ≈ 3.2e-3 /s, τ ≈ 5 min (fit 311 s; SNR 0.14 / 8);
  - after George, with the tilt stage: γ ≈ 2.4e-4 /s, τ ≈ 68 min (fit 4290 s = 71.5 min over +10 to +40 min; SNR 0.5 / 30).
  So the f₀-minimising tilt cost ~2.5× in damping; the later gain came from George's change, not tilt. Lesson: minimising f₀ does not minimise damping, so don't propose f₀-by-tilt as a damping fix. Old setup, so not a measurement of the current rotor. The tilt_check.py monitor (voltage-steps bcdf997, not pushed) was written before this was raised.

### 2026-11-12 (afternoon) — Coast pairs C1-C3; camera moved; tracker re-centred

- Coast pairs (`--spin-to 0.5 --stop-on-target 3 --stop-tol 0.01`, dad1a29; 600 s coasts, no writes): C1 (+1), C2 (-1) complete; C3 (+1) coast valid 0-336 s. First CW/CCW comparison: `analysis/coast_pairs_20261112/README.md`.
- Molly moved the camera during C3's coast (14:19:33 local, host 1794511172.9) and again ~14:55; series stopped (no writes after 14:13:56). Final view vs 11-11: +10, +16 px, -1.2 deg, scale -1.1 %. New tracker centre (131.03, 178.79), confirmed by Molly on a still; tracker locks (ncc 0.945). STATUS updated. Files Dropbox `camera_check/2026-11-12/` and `/2026-11-12b/`.

### 2026-11-12 (afternoon) — Reversal series U9-U20 at 0.5 Hz (live, worker2, Molly's go)

- `brake_offsets.py` c5a2afe (reversal: brake first if rotating against --dir), cap fix c1a86f5 from U19; `--level 800 --w-push-max 120 --spin-to 0.5 --duration 480 --ncc-min 0.70`. FE GPS 1478552676 (U9) to 1478560425 (final spin-down).
- 8 pass, 3 fail (+1 settling dips), 1 incomplete (U18: spurious speed-cap trip after a 150 ms tracker stall; fixed). All reversals turned along D (first turn 52-142 s). Combined with the morning series: - 9/10, + 6/10 (interpolated timing). Table: `lab_utils/SPINUP_HANDOFF.md`. Data Dropbox `spinup/2026-11-12/reversal/`.

### 2026-11-12 — worker2 disk: local video copies removed (Molly's OK)

- 11 tracker .avi files (32.7 GB) deleted on worker2 from `~/spinup/2026-11-11/{g2,spin}` and `~/spinup/2026-11-12/series` after a fresh `rclone check` showed each on Dropbox unchanged; CSVs, logs and consoles kept locally. Free space 24 -> 54 GB. Copies: Dropbox `spinup/...` (same paths).

### 2026-11-12 — Spin-up attempt series at 0.5 Hz, 4 per direction (live, worker2, one go from Molly)

- `brake_offsets.py` (voltage-steps e5c6495): U = `--map g1 --level 800 --w-push-max 120 --spin-to 0.5 --dir D --duration 540 --ncc-min 0.70`; D = spin-down `--level 1600 --w-push-max 120 --spin-to 0.001 --duration 300`. FE GPS 1478540331 (U1) to 1478549582 (D8).
- **6/8 passed at frame-resolution timing, 7/8 with interpolated crossings** (pass: first turn along D; within ±5 % of 0.5 Hz within 300 s; all turns of the next 300 s within ±5 %). U6 fails only at frame resolution (one turn at 0.527); U7 fails both ways (two turns at 0.471/0.474). Means 0.501-0.511 Hz (both directions run 1-2 % high). Spin-downs stopped rotation in 10-33 s (D1 failed with push limit 90, since fixed). No safety stops except D2's tracker stall during a concurrent upload. Table and files: `lab_utils/SPINUP_HANDOFF.md` (SERIES), Dropbox `spinup/2026-11-12/series/`.

### 2026-11-11 (night) — Spin-up by pumping over the top (live, worker2, Molly's go; DECISIONS 2026-11-11 amended rule)

- S1 `brake_offsets.py run --map g1 --level 1600 --spin-to 0.5 --dir 1 --duration 480 --enable-outputs --live` (voltage-steps 70ca56b), FE 1478503576-1478503921: **first full turn along +1 at 40 s after the field went on; ~130 turns at 0.43-0.47 Hz (mean ~0.45) over ~5 min**; 0.5 Hz not reached (the governor kept pushing; ceiling with pushes only below 90 deg/s). Peak 291 deg/s; tracker ncc min 0.82. Stopped at 338 s on the speed cap, which was spurious (two frames with the same host time; fixed in 18e3e0a). The rotor coasted with the field off: 0.42 Hz just after, 0.41 Hz ~2 min later. Data worker2 `~/spinup/2026-11-11/spin/`, Dropbox `spinup/2026-11-11/spin/` (tracker_S1 verified).
- Free coast after S1: 0.43 -> 0.27 Hz in 11 min, last full turn at +681 s, then a swing (±100 deg by ~40 min). Video timing of S1: 0.459 Hz. Full-circle trap and damping from the coast: `analysis/spinup_spin_20261111/README.md` (barrier at 60 deg, 6.5 rad^2/s^2; c = 3.8e-4 /s).
- 2026-11-12 S3, spin-up --dir -1 (18e3e0a). First try (FE 1478536186) stopped at 26 s on ncc < 0.8: the tracker match dips to ~0.78 at 320-330 deg (S1 0.82 at 342). Rerun with `--ncc-min 0.70` (Molly's go; no frame went below 0.78), FE 1478536726-217: **first full turn along -1 at 25.8 s from the ±98 deg swing; 212 turns; 0.45-0.49 Hz, hold 200-480 s mean 0.470 Hz (0.447-0.491)**; 0.5 Hz not reached. Peak 274 deg/s.
- S4, spin-down --dir -1 --spin-to 0.001 (FE 1478537267-572): rotation ended at 37 s; then braked the swing to ~±42 about 213.5 by 300 s. End states clean. Files Dropbox `spinup/2026-11-11/spin/`. S3 video timing (independent of the tracker): 10 turns in 1066 frames = 0.469 Hz. tracker_S3 copy verified (135001 frames, 0 dropped).

### 2026-11-11 (evening) — Spin-up G2: brake from a large swing, DC-coupled (live, worker2, Molly's go)

- `brake_offsets.py run --map g1` (voltage-steps 7f62942). Each repeat: kick A 2400 + `--pump-to`, then brake at 800 counts. Data Dropbox `spinup/2026-11-11/g2/`.
- Repeat 1 (FE 1478496197-): kick ±18.8 deg (G1 AC: ±18.2), pump to 36 in 2.7 s, brake from ±40.1 (peaks 256.9/176.6): < 10 deg in 3.3 s, final ±0.6. Pass.
- Repeat 2 (FE 1478497433-): kick only ±5.5 deg (same pull to 194.6 as repeat 1; released at a different point of the hold oscillation, not proven); pump to 32 overshot to ±42.4 about 216.9; first brake tripped the safe range (175.7 < 176) after 0.14 s. Brake rerun with `--safe 173,261` (Molly's go): **braked well (Molly); video kept** (FE 1478497989, 125 s; `--safe 173,261` this run only): ±40.4 about 216.8 -> first peak < 10 deg at +9.1 s (a 4-8 s plateau of +14..+21 deg peaks first), < 2 deg at +10.0 s, final ±1.2. Pass. Video tracker_2b/output_basler_gps1478481358.avi.
- Repeat 3 (FE 1478498249-; brake FE 1478498309, default safe 176-258): kick ~0 (released near the top of the hold oscillation), pump to 26 in 4.6 s, brake from ±35.4 about 215.9: first peak < 10 deg at +6.2 s, final ±0.2. Pass. Video in tracker_2b.
- All three brakes met the proposed G2 criteria (results `analysis/brake_g2_20261111/README.md`); the gate pass is Molly's call. Dropbox copy verified (rclone check, 0 differences; tracker_2b 1800 s, 90001 frames, 0 dropped, holds repeat 2's free swing and rerun and all of repeat 3). worker2 idle, front end at rest.

### 2026-11-11 — HV amp switched to DC coupling; carry simulation (Mac); G1 run recorded

- Molly moved the HV amp J1/J5 jumpers from the capacitor (AC) path to the direct path: outputs now DC-coupled (DECISIONS 2026-11-11). Cables were being reconnected afterwards. Nothing measured on the new path yet.
- Camera check after a Basler USB replug (worker2, camera only, no EPICS writes): USB3 5000M; settings as G1 (256x292, 15 ms, 50 fps, 0 dropped). View unchanged to <= 0.55 px and 0.02 deg (phase correlation and ECC against G1's first 300 frames). The rotor was at rest at 207.7 deg (±0.14), against 208.6 before G1: observed, not explained (the view shift is far too small to account for it). Files Dropbox `camera_check/2026-11-11/`.
- HV amp direct (DC) path, outputs off, offsets 0, scope DC-coupled with offsets reset: all three electrodes read ~0 V (Molly; V2 looked slightly high, centred on 0 when zoomed). So no output floor at 0 counts.
- DC check step 1 (worker2, Molly's go, outputs on): V2 0 -> 400 -> 0 counts, 3 s hold (`voltage_steps.py run --plan dc_step1.csv --live --enable-outputs`). First try: the scope triggered early (FE 1478489995-1478490005; OUT_DQ confirms the 400-count step). Repeat (FE 1478490325-334): CH2 +4.70 V above a +0.75 V baseline (0.01175 V/count), flat over 3 s (-0.9 mV/s), edge overshoot to 7.1 V; V3/V4 unchanged (baselines +0.245/+0.050 V at 0 counts). Rotor moved -0.4 to -0.5 deg during the hold and returned; the G1 map and trap slope predict about -2.4 to -3 deg (derived): observed, not explained. Data worker2 `~/dc_check/2026-11-11/`, Dropbox `dc_check/2026-11-11/`.
- DC check step 2 (worker2, Molly's go, outputs on; FE 1478490564-607): V2, V4, V3 each 400/800/1200/0 counts, 3 s per level (`voltage_steps.py run --plan dc_steps.csv --live --enable-outputs`). Baseline-subtracted fits: V2 0.01237, V4 0.01279, V3 0.01259 V/count (per-level V/count rises 0.0117-0.0121 at 400 to 0.0122-0.0126 at 1200; common intercept -0.28 V); sag <= 0.2 % per 3 s plateau; crosstalk <= 12 mV. Scope zero depends on V/div (0-count baselines V2 +1.89/+0.75 V at 5/2 V/div; S1's offsets were these). Rotor during the V2 holds: -0.3 / -1.4 / -3.0 deg at 400/800/1200 (from 208.28; grows faster than the level, observed, not explained); the release from 1200 left a +-5 deg swing that blurs the V4/V3 plateaus. Data worker2 `~/dc_check/2026-11-11/vsteps_1794438991`, scope `scope_1794439054_step2.npz`.
- Scope: S1's constant trace offsets (CH2 +1.9, CH3 +0.5, CH4 +0.1 V) were the scope's own channel offsets (Molly, GND coupling).
- Spin-up G1 (live on worker2, earlier 11-11, Molly's go): kick A 2400, pump to ±35° (`brake_offsets.py --pump-to 35`), then 50 pulses (`voltage_steps.py --plan analysis/spinup_g1_20261111/g1_plan.csv`), on the AC path. Data Dropbox `spinup/2026-11-11/g1/` (tracker file gps1478438744). Results `analysis/spinup_g1_20261111/README.md`.
- Stage-1 carry simulation (Mac, AC path, before the jumper change): `analysis/carry_sim_20261111/README.md`. Derived, not approved.

### 2026-11-10/11 — Brake gates B2 and B4 on worker2 (live)

- B2 push-map pulses (11-10, outputs on): `voltage_steps.py run --plan b2_plan.csv --live --enable-outputs` (45 pulses, 800 counts),
  FE start 1478415207 (host 1794363700–1794363917); results `analysis/brake_b2_20261110/`.
- B4 (`brake_offsets.py` on `voltage-steps`, live tracker from `feedback-drive`): stage 1 outputs off (11-10, FE 1478419559–629);
  stage 2 outputs on but the rotor was at rest (11-11, FE 1478448785–915); stage 2b kick then brake, outputs on (11-11, FE
  1478449691–831): ±19.5° braked to ±2.6° in 4–8 s. End states clean. Data Dropbox `brake/2026-11-10/`, `brake/2026-11-11/`.
  Results `analysis/brake_b4_20261111/README.md`.

### 2026-11-10 (evening) — Detent runs on worker2, outputs ON, video (live)

- Ran (worker2, `~/wt_detent`, branch `detent-test` at 1b10ddc, Molly's go, remote): `python3 stator_detent.py run --counts 3200
  --cycles 1 --on 8 --release 30 --gap 10 --enable-outputs --live`, then the same at 6400; Basler `--record --show`, 15 ms.
  FE GPS 1478408039–1478408390. End state: outputs off, offsets 0, TRAMP 1 (caget; the script's own end line read stale values).
- Data: Dropbox `Microspheres/TFINER/data/detent/2026-11-10/`.
- Saw: no snap into a detent; each switch-on kicked the rotor, and the swing grew to ±74° and stays (Q ≈ 4300). Results:
  `analysis/detent_20261110/README.md`; trap over the swing `analysis/brake_b1_20261110/`; model checks
  `analysis/f3_step2_20261110/README.md`.

### 2026-11-10 (afternoon) — Voltage steps S1 on worker2, outputs ON, scope + video (live)

- Ran (worker2, `~/wt_vs`, branch `voltage-steps` at 70cf217, Molly's go, Molly not at the bench):
  `python3 voltage_steps.py run --preset s1 --level 1200 --field-level 1200 --live --enable-outputs`, with the RTB2004
  armed by hand (SING) and read after; Basler `grab_basler.py --record --duration 420 --exposure 15`. FE GPS
  1478396766–1478396867. Offsets 0, outputs off and TRAMP 1.0 at the end.
- Scope set remotely before the run: 20 s/div, CH2–4 5 V/div (20 V/div refused with 1x BNC), offsets 0. Plain STOP/read
  at these timebases returned stale records (marker test); single acquisition worked.
- Data: Dropbox `Microspheres/TFINER/data/voltage_steps/2026-11-10/vsteps_1794345310/` (scope, OUT_DQ, video).
- Saw: every update reached the amplifier outputs, 8/s included, all three electrodes together; ~0.0124 V/count; τ ~5.6 s;
  rising edges overshoot ~35 % for ~1 ms. Results: `analysis/voltage_steps_20261110_s1/README.md`.

### 2026-11-10 — Clean 8/s field test on worker2, outputs off (live)

- Ran (worker2, `~/wt_vs`, branch `voltage-steps` at 96519e1, Molly's go): `python3 voltage_steps.py run --preset field8
  --live --outdir ~/voltage_steps_runs`, then `fetch`. FE GPS 1478386135–1478386519. Outputs never on. Offsets 0 and
  TRAMP 1.0 at the end.
- Data: Dropbox `Microspheres/TFINER/data/voltage_steps/2026-11-10/vsteps_1794334700/`.
- Saw: 1915/1920 random-direction updates at 8/s landed on all three electrodes; the 5 failures were all within ~1 ms of
  an intake. Results: `analysis/voltage_steps_20261110/README.md`.

### 2026-11-09 (late) — Voltage steps S0 on worker2, outputs off (live)

- Ran (worker2, `~/wt_vs`, branch `voltage-steps` at e5bf8d2, Molly's go): `python3 voltage_steps.py run --live --shape stair
  --outdir ~/voltage_steps_runs`, then `fetch`. FE GPS 1478304227–1478304642. Outputs never on. Offsets 0 and TRAMP 1.0 at
  the end.
- Data: Dropbox `Microspheres/TFINER/data/voltage_steps/2026-11-09/vsteps_1794252897/`.
- Saw: OFFSET writes applied at 8 Hz; OUT_DQ edges ring (assumed to be the recording filter). Results:
  `analysis/voltage_steps_20261109/README.md`.

### 2026-11-09 (evening) — Voltage-steps scripts built and mock-tested (Mac, no hardware)

- Branch `voltage-steps` (900a654): `lab_utils/voltage_steps.py` (plan / run / fetch) and `voltage_steps_score.py`.
- Tested against a mock front end only (16 Hz ticks; every tick, every 2nd tick, V3 a tick late). The scorer recovered
  each injected behaviour; details and what is untested are in `lab_utils/VOLTAGE_STEPS_HANDOFF.md` (Built).
- Next: worker2 dry run, then S0 with outputs off on Molly's go.

### 2026-11-09 — Drive briefing for the PI; voltage-steps plan; offset-path V/count from existing scope data (Mac, no hardware)

- Briefing for the PI (drives tried, why a faster field update is needed): https://claude.ai/artifact/G1gMdFrWZ5W9PVX1MRt7xD
- PI's plan (Molly): fast DC voltage steps on the electrodes through the offsets, no model change; then talk to Alma.
  Plan, stages and plots: `lab_utils/VOLTAGE_STEPS_HANDOFF.md` (not started).
- Ran `analysis/voltage_steps/offset_gain_refit.py` on the 11-03 W2 scope records.
  - Offset-path gain ≈ 0.0118–0.0122 V/count (derived).
  - That's 4–5 % below the AWG burst gain in the same records; unexplained, and S1 checks it.

### 2026-11-04 — Setup history 09-09 → 10-30 recorded (Molly, recalled; no runs)

- 09-09: chamber on the optical table, no tilt stage (the old stage broke ~August).
- 10-15: new tilt stage put on the table; chamber taken off the table. Rebuild: shims, screw stands removed, PCB and magnet centred, board grounded.
  The 10-21/22 centring was done in this period, off the table.
- 10-26: chamber put on the tilt stage, back on the optical table.
- f₀ measured: 0.310 Hz on 09-09 (stopwatch) and 0.311 Hz on 10-30 (video), so the same across the rebuild.
- `docs/STATUS.md` now gives both dates (stage on the table 10-15, chamber on it 10-26).

### 2026-11-06 — Rotor centring checked on video after the tilt-stage adjustment (Mac, analysis only)

- Between the pre-chirp video gps1478031606 (20:19Z) and this check, Molly moved the camera and adjusted the tilt stage (order not recorded). She then recorded `output_basler_gps1478037739.avi` on worker2 (`grab_basler.py --record`, 120 s, no drive).
- Ran `analysis/rotor_centering/basler_centre.py` on it and on gps1477678308 (11-02) and gps1477428272 (10-30): rotor rim vs spoke convergence in the same frames.
- Saw: the rim is centred to within ~1 px (~2 px uncertainty) today; the method does not show 11-02 further off. Numbers and caveats: `analysis/rotor_centering/README.md` (2026-11-06 section).
- Molly's click checks in `centre_overlay.py` on worker2 (frame 3000 of each video) agree within the ≈ 2 px uncertainty. Before → after: (+0.25, −0.58) → (+0.51, −2.04) px, so it was already centred to ≲ 2 px before. Same README.
- The F3 tracker centre (122.8, 179.6) is stale for the new camera framing.
- Molly then walked the tilt stage back towards its earlier setting, without moving the camera, and recorded `output_basler_gps1478039512.avi` (22:31:34Z, 120 s). Clicked and automatic rotor − board both changed by ≤ 1.2 px (≈ the click repeatability). Same README.
- One more stage adjustment, camera not moved; Molly stopped adjusting there. Clip `output_basler_gps1478040383.avi` (22:46:05Z, 120 s). Rotor − board: clicked (−0.23, −1.17) px, automatic (+2.1, +0.9) px. Through all four states the rotor stays within ≈ 2–2.5 px (≈ 50–100 µm) of the board centre, with no change resolved. Tracker centre for the new framing ≈ (117.5, 165.1) clicked; confirm by replay before use. Same README.

### 2026-11-06 — Rotor-centring overlay for the tilt stage (Mac, no hardware)

- New `camera_utils/centre_overlay.py`: click circles on a board feature and on the rotor (or its white dot's orbit) to read rotor-minus-board dx, dy. Reads snapshots/files only and never opens the camera.
- Tested headless on the Mac only, with a frame from gps1477678308 and a synthetic fit. Not yet run on worker2.

### 2026-11-06 — Oscillator chirp through f₀ from rest (worker2 agent, Molly's go): large swing, no over-the-top

- Branch `osc-chirp` (2ba3ad4), runbook `lab_utils/OSC_CHIRP_RUNBOOK.md`; worker2 worktree `~/wt_chirp`.
- G0, outputs off: `sweep --felec 0.40 --to-felec 0.15 --step 0.01 --dwell 4 --drvtramp 3.5 --amp 6400 --pedestal-ramp 10 --live`,
  FE 1478047513–658. `osc_chirp_check.py`: G0 PASS (phase continuous, glide 0.40 → 0.15 Hz).
- R1, the same with `--enable-outputs`, from rest (rest angle 229.6), FE 1478047773–918.
  - The swing grew to 137° (0.74 of the barrier) by ~45 s, then held 0.45–0.75 of the barrier to the end.
  - Left swinging −104/+130°.
- R2 skipped (Molly). Free swing, drive off, 10 min, FE 1478048134–734: 108° → 91°.
- Analysis (Mac): `analysis/osc_chirp/README.md`.
  - No lock: the swing stayed at ~0.25–0.30 Hz while the drive went down.
  - The linear part of the drive scales with amplitude to 6400; the 2× part is undetermined.
  - The trap is unchanged since 11-04 (0.15 rad²/s² rms).
  - Damping time τ ≈ 32–35 min (derived).
- Data: Dropbox `data/osc_chirp/2026-11-06/`.

### 2026-11-04 (late) — F3 simulator checked against brake 1 (Mac, analysis only, no hardware)

- Ran `analysis/f3_20261104/outdq_replay.py` and `f3_check.py repro` (branch `feedback-drive`, uncommitted).
- Measured from the saved data:
  - OUT_DQ and LES timestamps disagree by 3.3 s (brake 1) and 4.2 s (live 2);
  - about every second matrix write lands;
  - a per-hold coupling fit holds out on brake 1 (R² 0.38).
- The measured-field replay reproduces brake 1's pumping. Over the top negative at 5.4–6.0 s in 2–3 of 9 cells per coupling.
- The push angles are within 6% of optimal, so they are not the fault.
- The closed-loop sim reproduces the failure to brake, but not the tip-over time.
- Analysis: `analysis/f3_20261104/README.md` (simulator check).

### 2026-11-04 (evening) — F3 brake-only 1 (worker2 agent, Molly's go): brake failed again

- The rotor had fallen back to a large swing by 20:59:48Z (Molly). `run --f3 --brake-only --brake 120` (dea18f0), loop FE 1477876900–1477877024.
- It went over the top within ~5 s and was left turning −0.6 rev/s, drive off.
- Push angles measured from today's data: −54 / +170 at 0.10 s effective delay (R² 0.63); the angles in use have the right signs.
- Analysis: `analysis/f3_20261104/README.md`. Data: `data/feedback/f3/brake1/`.

### 2026-11-04 (evening) — F3 live 2 (worker2 agent, Molly's go): rotation at ~0.53 rev/s; brake failed

- Settings: tracker exposure 15 ms, second light adjusted, `--ncc-min 0.7`, rest 229.8. Loop FE 1477875691–1477875870.
- Over the top 4.6 s in. 33 turns at 0.52–0.55 rev/s in the "hold", **with the field off**, i.e. coasting.
- The brake reversed the rotor. It was left turning **−0.55 rev/s** with the drive off.
- The trap was measured over the full circle from the coasting.
- Analysis: `analysis/f3_20261104/README.md`. Brake fix on `feedback-drive`. Data: Dropbox `data/feedback/f3/live2/`.

### 2026-11-04 (afternoon) — F3 live 1 (worker2 agent, Molly's go): watchdog stop after 4 s

Branch `feedback-drive` fe5c17f.
- **Tracker setup:** new light (the old flashlight had dimmed: ncc 0.80), exposure 8 ms, centre (122.8, 179.6).
- **Run:** `feedback_drive.py run --f3 --amp 4000 --pedestal 6400 --mtramp 0.0625 --rest-deg 229.9 --enable-outputs --live`, loop FE 1477874241–1477874250.
- **Saw:**
  - From rest, the swing grew to ~±90° within ~4 s (the simulation needed ~40 s to go over the top).
  - Tracker ncc fell with angle away from rest, to 0.75 at 320–340°, which tripped the ncc < 0.8 watchdog. Clean ramp-down.
  - The rotor was left swinging ~±90° (period ~3.6 s).
- **Centre check (replay of this video):**
  - The derived centre (122.8, 179.6) gives a constant spot radius of 23.5–24.4 px over ±90° and ncc 0.951.
  - A circle fit to the spot's brightest pixels gave (125.0, 180.9) and is worse: ncc 0.892, radius 22.5–26.4 px. That fit is biased by the one-sided light.
  - Relative to the board (spoke convergence), the rotation centre is where it was in F2 to ~1 px. The camera moved, not the rotor.
- 60 s swing video for later fits: FE 1477874636–696.
- Data: Dropbox `data/feedback/f3/live1/`, `.../centre_fit/`. Runbook: `lab_utils/FEEDBACK_HANDOFF.md` (branch).

### 2026-11-04 — ND 0.5 back in the LES beam; light-push test (worker2 agent, read-only)

- **Camera moved slightly** (Molly, 2026-11-03), so the tracker's registration fails. Recalibrate before F3.
- **Shared table:** the rotor trembles when the lab mate's system on the table changes pressure. One change was
  reported at 16:37:06Z.
- **Run:** video `grab_basler.py --exposure 15 --record --duration 630`, FE 1477860791–1477861422, with the ND
  out/in/out/in. The ND stays in afterwards (Molly).
- **Saw:** ND 0.5 transmits 37%. No rest-position shift with the ND (step 0.05 ± 0.3 px). LES noise is electronic,
  so SNR drops ~2.5× with the ND. The "still" rotor moves ±2° at 0.735 Hz.
- Analysis: `analysis/nd_test_20261104/README.md`. Data: Dropbox `data/nd_test_2026-11-04/`.
- Lab mate's system pressure changed again at 18:19:15Z (Molly). No run in progress.
- F3 pre-flight (outputs OFF, fake rotor; Molly's go): `feedback_drive.py run --f3 --amp 4000 --pedestal 6400 --mtramp 0.0625 --rest-deg 227 --live`,
  FE 1477867154–1477867352. The matrix ramp smooths the steps, with outputs inside 2400–10400. At 10 writes/s the field held ~40% of the time;
  fixed to 20/s, plus field off when braked to rest (a77c6a3). Results: `lab_utils/FEEDBACK_HANDOFF.md` (branch `feedback-drive`).

### 2026-11-03 (evening) — Feedback drive, model-change prep (Mac only, no runs)

Branch `feedback-drive` (main merged in).
- `fake_rotor.py`: sends a known rotor angle (spin, swing, replay, profile) in the tracker's UDP format, so FE1 can run with no camera and no rotor.
- `fe1_check.py`: scores the front end's field angle, smoothness and size against that truth; selftest passes.
- **`commutate.c` change (Molly OK):** a new input `COMM_TFRAME` (the frame's timestamp, 13 inputs now), so the block predicts from the frame's true age, not the 16 Hz arrival time.
  - Simulation, with an assumed constant 3 ms transport: spinning-rotor field-angle error p95 ~69° → ~23°.
  - FE1 measures the real value. Clock steps recover (tested); worker2 pre-rolls 2 s before enabling.
- Build steps: `lab_utils/rcg/SIMULINK_EDITS.md`; spec `y1rds_model_change_commutation.md`.

### 2026-11-03 — Problem 1 (arbitrary waveforms): scope on USB; W0 AWG stream test, outputs off (worker2 agent; Molly approved)

Branch `waveform-test`. Split agreed with the PI (Molly): first show arbitrary signals on V2–V4 up to ~10 Hz,
verified on the scope; the model change is paused until then.
- Scope RTB2004 on worker2 USB-TMC `/dev/usbtmc1` (udev rule by Molly); `*IDN?` answered twice, but later queries
  wedged it twice (cause not found). CH1 LES YAW, CH2–4 = V2–V4. LAN: "no cable", unresolved.
- W0 `awg_waveform_drive.py --wave pulse --amp 5000 --pedestal 6400 --live` (outputs off), start FE 1477788806.
  Saw: front-end clock − worker2 clock = +15496.6 s; only the first 3.0 s of the waveform played; the stop hung
  ("awgsendwaveform RPC error = 5") and was killed, leaving the pedestal up (outputs off).
  Cleanup (Molly OK): `awg_reclaim.py` freed 4 slots, EXCMON 0, offsets ramped to 0, TRAMP 1; all resting.
- W1 (outputs off, AWG built-ins, FE clock): `awg_waveform_drive.py --wave bburst --amp 5000 --pedestal 6400 --live`,
  start FE 1477790462; `--wave bchirp` (0.1→12 Hz, 60 s), start FE 1477790695; `--wave bsine`, start FE 1477791083. All three PASS by the proposed mark; clean stops.
- W2 (outputs ON, electrodes connected, scope CH2–4 by BNC 1×): `--wave bburst --amp 500 --pedestal 1000 --outputs-on --scope --live`,
  start FE 1477793256 (two earlier attempts: scope stopped, then read too late). Bursts at the electrodes in order, aligned
  within 0.07 ms; ~0.0125 V/count; AC-coupling τ ≈ 5.6 s on V2/V4. Two unexplained 14 ms ±25 V spikes on all scope
  channels (21:42:49Z, 21:48:32Z), not in OUT_DQ.
- **Wiring change (Molly, ~22:05Z):** the ground after the DAQ output was floated on **V4**. All the other channels already
  had it floated; V4 was the only one that hadn't. Runs before this (including W2 `bburst_1793742522` and `bsine_1793742986`) had V4 grounded.
- W2 `bchirp` (V4 floated), start FE 1477794662: V2/V3 at the electrodes flat 0.3–10 Hz (±0.15% / ±0.4%), V3–V2 timing
  < 0.13 ms at 1–10 Hz; **V4 showed no signal at the scope** (OUT_DQ exact). Molly then **restored V4 to its previous
  grounding** (by ~22:20Z); a retry with a different BNC cable is planned for 2026-11-04.
- **Wiring change (Molly, by ~22:36Z, on her PI's advice):** V2 and V3 changed to **grounded** after the DAQ output, so all three
  electrodes are now grounded (the ground only needs floating for a direct DAQ-to-scope connection; here the DAQ feeds the HV amp).
- W2 grounded (all three): `bburst` start FE 1477796873 and `bchirp` start FE 1477797395 (`--scope`, triggered on the pedestal
  step). All three electrodes flat 0.3–10 Hz (V2 0.0124, V3 0.0127, V4 0.0127 V/count), within 0.33 ms of each other at 1–10 Hz;
  τ 5.4–5.7 s with clean fits; no spikes. PASS by the proposed mark.
- **Wiring change (Molly, by ~23:08Z):** V1 (centre electrode) also grounded after the DAQ output, so V1–V4 all match. No runs since.
- Results: `lab_utils/WAVEFORM_HANDOFF.md` (branch `waveform-test`). Data: Dropbox `data/feedback/waveform/`.

### 2026-11-03 — F2: first outputs-on feedback run; the rotor made full turns (worker2 agent, Molly watching)

Branch `feedback-drive` (4bb45fc). Live tracker gps1477756297 (0 dropped).
- Prep hold `stator_osc_drive.py hold --felec 0.1 --amp 6400 --duration 30 --enable-outputs --live`,
  FE 1477771975–2007, from rest → ±25.5°.
- Scan 1 `feedback_drive.py run --scan default --dwell 10 --amp 5000 --pedestal 6400 --rate 10 --live --enable-outputs`,
  loop FE 1477772541–625.
- Saw: from the −90 step on, full turns, up to 1.17 rev/s; −2.7 turns net over the scan. Molly: CCW turns, then a
  slip and the other way (11:04–11:05 local); the outputs looked boxy (16 Hz staircase).
- **Recorded outputs left 0–12800** (to −389 / 13198, 13–20 samples per channel). Unresolved whether real or the DQ filter.
- Scan 2 not run (swing ±155°, Molly); free swing recorded ~13 min afterwards.
- Analysis: `analysis/f2_20261103/README.md`. Data: Dropbox `data/feedback/f2/`.

### 2026-11-02 — Feedback drive F1 and F1b, outputs off (worker2 agent; Molly approved the --live runs)

Branch `feedback-drive`; replay tracker (video gps1477428272) publishing angles; nothing reached the chamber.
- Clean-start hold `stator_osc_drive.py hold --felec 0.1 --amp 6400 --duration 20 --live`, FE 1477701639–662:
  0.1000 Hz from the first second, AC 10→90% in 3.0 s. The 1.1 s fix was then merged to `main` (Molly OK).
- F1 `feedback_drive.py run --lead 45 --duration 60 --live` (every frame, unpaced): loop FE 1477701705–767.
- F1b same with `--rate 10` (paced, writes waited): loop FE 1477702657–720.
- Saw: the field follows the commanded steps, and every output step lands on a 1/16 s grid. The pedestals
  now ramp together. The outputs ring after each step. The latency is not measured.
  Analysis and verdict: `lab_utils/FEEDBACK_HANDOFF.md` (branch `feedback-drive`).
- Data: Dropbox `Microspheres/TFINER/data/feedback/` (F1) and `.../feedback/f1b/`, with the agent's raw reports.

### 2026-11-02 — Feedback drive F0 and clean-start fix (Mac, no hardware)

Did: `feedback-drive` branch: `lab_utils/feedback_drive.py` (it freezes the oscillator at FREQ 0
and points the field each camera frame through DRVMTRX column 2; no model change), the F1 scorer
`feedback_f1_check.py`, and `live_blob_track.py --publish`. Self-test (simulated rotor) and
stub-EPICS runs pass. Also `drive-gps-second`: the clean start now holds DRV_TRAMP 0 for 1.1 s
(RCG cdsOsc applies FREQ at the next GPS second; LIGO-T080135 §7.6.3); merged into
`feedback-drive`. Not run on worker2. Plan and F1 steps: `lab_utils/FEEDBACK_HANDOFF.md`
(on the branch); F1 approved by Molly for the next lab session.
Later (evening, Mac only):
- y1rds commutation model change approved (Molly builds; `docs/DECISIONS.md`).
- `lab_utils/rcg/commutate.c` (RCG cdsFunctionCall) with `test_commutate.py`, which passes.
- Simulink steps: `rcg/SIMULINK_EDITS.md`.
- `feedback_drive.py frontend` mode; `--pedestal` now separate from `--amp`; F2 scorer `feedback_f2_check.py`.
- Runbooks for F2 and for FE1 (after the model change), all on branch `feedback-drive`.
- Not built or run on hardware.

### 2026-11-02 — Free-swing recording after C2 (no drive; Molly, worker2 agent)

`live_blob_track.py` (camera only), video `output_basler_gps1477678308` (true GPS), 39.0 min,
0 dropped, NCC median 0.836. LES PIT/YAW fetched FE 1477685294–1477696028. FE − true GPS 15380.9 s, read
live; this morning's read was 15368.7 s, so the offset drifts ~3.9 s/h.
Saw: the swing went ±27° → ±24° and its frequency 0.354 → 0.319 Hz over the 39 min. Analysis: `analysis/ringdown_20261102/README.md`.

### 2026-11-02 — C2 drive holds: seven holds, no lock on the quick look (worker2 agent, Molly in lab)

Branch `drive-clean-start` (e466653), runbook in `lab_utils/DRIVE_LOCK_HANDOFF.md`. Both
lights on; rotor still at the start (tracker: 0.3° span over 40 s).
- Step 0, outputs off: `hold --felec 0.1 --amp 6400 --duration 20 --live`, FE 1477683385–407.
  Writes in order DRV_TRAMP←0, DRV_FREQ←0.1 (from 4), DRV_TRAMP←5, then gains: PASS.
  D1 matrix as recorded. L3 replay: p99 4.72 ms, 0 dropped: PASS.
- Live tracker: video `output_basler_gps1477668186` (true GPS), 88173 frames over 1763.5 s,
  0 BlockID gaps, p99 8.41 ms; centre (132.06, 180.33); NCC median 0.967 at the start.
  Run in the `ueye` conda env, which has pypylon.
- Holds, all `--amp 6400 --duration 150 --enable-outputs --live`, exit 0, outputs confirmed off
  after each; drive-off ≥ 65 s + ~12 s ramp-down between holds. FE start–end:
  1 0.1 fwd 1477683665–817 · 2 0.2 fwd 1477683911–4061 · 3 0.4 fwd 1477684155–305 ·
  4 0.1 rev 1477684399–549 · 5 0.2 rev 1477684643–793 · 6 0.4 rev 1477684887–5037 ·
  7 0.155 fwd 1477685131–282.
- Saw (live angles, quick look only, not `drive_coupling.py`): no speed near f/8 or f/4 in any
  hold. Angle range during each hold: 96°, 151°, 206°, 133°, 202°, 310°, 241°. Hold 1 started
  from rest. The rotor settled before hold 4 but was still swinging ±90° at the start of holds 5–7.
- FE − true GPS = 15368.7 s (read live 0.5 h after the video start).
- Data: `dropbox:Microspheres/TFINER/videos/{output_basler,blob_live}_gps1477668186.*`;
  `data/LES_video/` and `data/Electrodes/` `*_1477683254_1477685619.h5` (LES PIT/YAW,
  OUTS V1–V4).
- Analysis (Mac): `analysis/c2_20261102/README.md` (gate 7 PASS; no lock in any hold).

### 2026-11-01 — Drive clean start written; lab_utils stale-script list (Mac, no hardware)

`stator_osc_drive.py` on branch `drive-clean-start`: DRV_FREQ jumped at zero gain (no
start-up glide), refuses if gains are nonzero, optional `--pedestal-ramp`. Checked only
against a stub `epics` (38/38 ordering and Ctrl-C checks); not run on hardware; outputs-off test added
as runbook step 0 in `lab_utils/DRIVE_LOCK_HANDOFF.md`. Worker audit:
`lab_utils/STALE_SCRIPT_CANDIDATES.md` (flags only; nothing deleted).
Later: gate 7 scorer `camera_utils/tracking/gate7_check.py` (branch `live-blob-tracker`;
PASS on a replay of gps1477428272, fails four broken inputs; found and fixed the live CSV
rounding its centre to 0.01 px, which alone failed the gate). Drive direction vs camera
MEASURED from the board's via-radius pattern in the gps1477428272 median frame: + image
angle = C→B→A, so `−f8` = with the field sequence (reviewer AGREE; assumes the 08-24
channel map). `lab_utils/DRIVE_LOCK_HANDOFF.md` items 2–3.
Later: `lab_utils/stator_detent.py` written (branch `detent-test`; torque per phase from
the tracked angle; ~1° expected, derived from trap f₀ and design torque); old
`stator_epics_drive.py` deleted (Molly). Not run on hardware.
Later: stale-doc cleanup from a worker audit of all 33 `.md` files (Molly decided): deleted
`stator_flex/spinup_note.md` + `spinup_estimates.py` (side-post era) and
`lab_utils/detection_notes.md` (old-rotor sail detection); root `README.md` now points to
the current docs; trimmed the muxmatrix proposal body, the AWG section of
`lab_utils/README.md`, uEye/old-rotor lines in `camera_utils/`, and stator_flex's
pre-order open items (now in STATUS). Kept: `bill_of_goods.md`, laser-stepdown notes,
the 09-11 dataset note, `laser-cutting/`, `momentum-simulation/`.

### 2026-11-01 — Docs audit: DECISIONS and STATUS (no hardware)

Audited `docs/DECISIONS.md` row by row with Molly. Removed stale rows (09-14 comb/2, 2026-09
GPS, 10-09 laser calibration, 10-09 use-PIT); qualified the LES direction rule (sign must be
set against video; MEASURED re-count on gps1477428272: 25 s positive / 59 s negative above
0.3 rev/s); calibration constants now point to `analysis/calibration_history.md` with "ask
before use". DECISIONS header changed from append-only to replace-and-remove (Molly).
STATUS: LES channel choice, laser/PD re-calibration, `_OFFSET` volts-per-count reworded/added.
Remaining STATUS rows await Molly. Later: STATUS tracking/drive-lock updates and trap
f₀ ~ 0.31 Hz (DECISIONS row) from the tracking/drive session; CLAUDE.md worktree rule;
Alma (she/her) in `docs/reference/` and CLAUDE.md.

### 2026-10-30 — Gate 6: video angle vs LES (analysis only)

`camera_utils/tracking/les_compare.py` on gps1477428272. MEASURED: video and LES align at
front-end − true GPS = 15073.56 ± 0.05 s (R² 0.87 for both PIT and YAW, 0.08 elsewhere).
LES is mostly a 2× function of the rotor angle (R² 0.77 vs 0.09 for 1×), so ÷2 when
rotating; LES circulation gives the direction (97% of frames above 0.3 rev/s). Swinging ±105° at 0.275 Hz: LES peaks at 3.0× with a comb at
2–5×, reproduced by the angle model; no fixed divisor while swinging. Details:
`camera_utils/tracking/HANDOFF.md`.

### 2026-10-30 — LES PIT/YAW fetched for video gps1477428272 (read-only, worker2 agent)

Ran `lab_utils/fetch_les_for_video.py 1477428272` (cds conda env). MEASURED: front end
ahead of true GPS by **15096.4 s** (read live at true GPS 1477450592.6, 6.2 h after the
video). Fetched front-end GPS 1477443068–1477443939 (video true GPS 1477428272–1477428542
+ 300 s each side): `Y1:RDS-LES_PIT_IN1_DQ`, `LES_YAW_IN1_DQ`, 1024 Hz, full coverage, no
NaNs. Dropbox `Microspheres/TFINER/data/LES_video/`; frame timestamps
`videos/output_basler_gps1477428272.csv` (from worker2 `/home/controls/stator_detent/`).

### 2026-10-30 — Angle tracking gate 2: blob detector (analysis only, no hardware)

Ran `camera_utils/tracking/blob_track.py` on `output_basler_gps1477419607.avi` (polar
template match, 9 s). MEASURED: all 1957 frames tracked with no jumps (max step 6.9°);
loop-closure de-rotation is sharp on the dim half too; orbit centred 0.70 px from the
gate-1 centre (the earlier 4.6 px offset was a detector artefact); blob−sail 34.2° ± 1.8°.
Gate 2 passed (Molly, by eye). New-lighting video `output_basler_gps1477428272.avi`
(261 s): image moved +16.6 px in x; centre (132.3, 180.6) pending her check; tracks with
no jumps, NCC median 0.96 (was 0.77). Gate 3: Molly hand-labelled 200 frames
(`label_frames.py`), 20 repeated 5 h later: rms 1.12°, max 2.75° (passes). Labels vs tracker
0.96° rms, max 3.0°. Gate 4: `score_angles.py` passes its self-test (fails a 180° copy);
blob_track scores 100% within 5°, 0% wrong-feature, rms 1.01°. Details: `camera_utils/tracking/HANDOFF.md`.

### 2026-10-29 — stator drive: pump chirp, then forward sweep; rotor went round with slips

*Recovered 2026-11-01 from worker2's agent memory; not logged at the time.*
Ran `lab_utils/stator_osc_drive.py`, amp 6400, with the white-dot tracker
(`rotor_angle_loop.py`) alongside. Times are worker2 (true) GPS; front-end GPS not logged.

1. `sweep --felec 0.40 --to-felec 0.14`. Tracker 1477307610 + 300 s: 0% good frames,
   no usable angle (`cam_chirp.log`, session scratchpad; not kept).
2. `sweep --felec 0.20 --to-felec 2.4 --step 0.04 --dwell 4`. Tracker 1477311410–1477311826
   (420 s, 46% good). Molly saw the rotor go round with slips, then swing back
   (observed by eye; no tracked angle survives in the repo).

### 2026-10-28 — ACTUATOR IS FAST: matrix → DAC in under one 1024 Hz sample

> **Provenance.** MEASURED: everything below. The one INFERENCE is flagged in place.

**`DRVMTRX` reaches the DAC within a single 1024 Hz sample.** EPICS is not a
bottleneck and neither is the matrix.

Method: drive at `--felec 1.0 --amp 200` (torque 0.1% of amp 6400, negligible),
`DRVMTRX_TRAMP = 0`, step `SETTING_2_2` between +1 and −1 four times ~8 s apart,
then read `V2_OUT_DQ` at 1024 Hz from NDS.

| | |
|---|---|
| largest single-sample change at the step | **−283.8 counts** |
| median sample-to-sample change elsewhere | 0.63 counts |
| ratio | **453×**, inside one 1 ms sample |
| `caput` round-trip | 0.38–0.44 ms |

**Internal check:** the final transition, where `TRAMP` had been restored to 2.0,
took **1.48 s** — i.e. TRAMP does exactly what it says, while TRAMP = 0 steps
complete within one sample. The ramp machinery is not the slow thing; nothing is.

#### ⚠ CORRECTION — an earlier attempt the same day reported a "250 ms floor". It was wrong.

That attempt polled the **EPICS readback** `DRVMTRX_{r}_{c}` after `LOAD_MATRIX`
and saw ~250 ms regardless of TRAMP. **That is the readback scan rate, not the
actuator.** Measured on this front end from monitor callbacks: `LES_YAW_INMON`,
a continuously-changing channel, updates at **8.0 Hz (125 ms median interval)**.
The 250 ms "floor" is two of those.

> **EPICS readbacks cannot be used to measure front-end latency here.** Use a DAQ
> channel (`_OUT_DQ`, 1024 Hz) and a signal that is actually flowing.

Also note monitors fire on *change*: `DRVMTRX_2_2`, `V2_OUTMON` and `DRV_FREQ`
produced 0–1 callbacks in 12 s simply because they were static, which is not a
statement about their update rate.

#### Consequence for a feedback loop

| element | time |
|---|---|
| camera frame interval at 50 fps | **20 ms** |
| angle from a raw array | 0.14 ms (0.78 ms in `rotor_angle_loop.py`, larger box) |
| `caput` | 0.44 ms |
| matrix → DAC | < 1 ms |

The camera is the slowest element by ~20×. *(INFERRED, not tested: this supports
letting the front end synthesise the waveform at 16 kHz while Python writes
setpoints at camera rate. No loop has been closed.)*

#### New tool and a camera fact

`camera_utils/rotor_angle_loop.py` — in-process angle at frame rate, pypylon →
numpy → angle, no files and no JPEG. Measures only; commands nothing. Sustained
**50.0 fps, 0.78 ms/frame** live.

⚠ **The Basler is held EXCLUSIVELY.** One process at a time: `grab_basler.py` and
`rotor_angle_loop.py` cannot both run, and whichever opens first wins. The loop
writes `/dev/shm/rotor_angle_latest.jpg`, a *different* path from
`basler_latest.jpg`, so a viewer pointed at the usual file shows a frozen frame
rather than failing visibly.

#### Open, unexplained

- Live detection ran **31% good** where the same code on the 17:03 recording gives
  **83%**. Not the search box — two different boxes give identical results on the
  recording (centre 106.0,175.9, radius 29.8 px, 83%). Unexplained.
- An earlier claim in-session that the camera had moved further back was **wrong**;
  it came from reading an ill-conditioned circle fit as a measurement.
- A 3× harmonic carrying 25% of the orbit's radial variance. No candidate cause.

### 2026-10-21/22 — rotor centred on the board to 0.02–0.05 mm; board GND wired

- **Centring** (flight rotor on the rev G flex, top-down microscope, microscope
  straightened first). The rotor-edge circle fit, measured against the board centre
  (via ring + CTR disk, agreeing to 9 µm), gives |δ| = 19, 22, 48, 46 µm in four
  photos with different lighting. The spread between lighting setups is the
  systematic error. Torque factor J0(8δ/1 mm) ≥ 0.96, so no re-centring is needed.
  An earlier 0.09–0.12 mm reading with the microscope tilted was probably partly
  parallax. Details, script and the fit-window pitfall are in
  `analysis/rotor_centering/README.md`.
- **Board ground:** the 1/4" magnet only overlaps the bottom GND contact ring
  (r 2.95–3.40) by ~0.23 mm, so the ring never made contact. Fix: 22–24 AWG
  insulated wire soldered to a top GND pad (r 10.8 mm, az 60°/240°), crimped into an
  MB-R6 ring lug under a base screw. The magnet and base were already grounded.
- PEEK height is now set with the stainless shims **under the PEEK plate**, not
  under the pads (a metal shim under a pad shorts that phase to the bare GND around it).

### 2026-10-14 — stator drive: the rotor is DRIVEN at f_elec/8 but NOT carried round

> **Provenance.** MEASURED: all LES amplitudes/rms, the video coherence and centroid
> figures, the 6 h quiet baseline, both drive runs. DERIVED (Claude's arithmetic,
> unchecked by Molly): the 0.030 Hz mechanical frequency and `k_off`. Molly's direct
> visual observation is noted as such.

**Headline: the rotor is driven at f_elec/8 but is not carried around by the wave —
synchronised in frequency, not locked in the motor sense.**

Two runs of `stator_osc_drive.py hold --felec 0.08 --amp 6400 --duration 400 --live
--enable-outputs` (rotor 0.0100 Hz commanded), front-end GPS **1476056543–1476056950**
(from rest) and **1476057672–1476058080** (from leftover motion).

| | LES rms (cts) | line at 0.0200 Hz (f_e/8) | at 0.0400 Hz (f_e/4) |
|---|---|---|---|
| run 1 before | 15.6 | 2.6 | 1.6 |
| **run 1 during** | **304.9** | **150.6 (SNR 24)** | 56.4 |
| run 2 before | 287.8 | 22.6 | 18.4 |
| **run 2 during** | **325.2** | **65.7 (SNR 8.4)** | 39.7 |

- **Rotor was genuinely at rest first** — 6 h with no drive and no laser (V2 rms = 0 in
  all 72 five-min bins, PD = −1) showed **no libration line at all** in 0.03–2 Hz. Video
  coherence 1.000, centroid stable to 0.10 px. This is the Test A answer: *neither
  librating nor rotating*, which is why Test B's premise (a line to shift) did not hold.
- **Drive on ⇒ 19× rms jump**, line within one bin of the f_e/8 prediction, twice.
- **It did not go round.** Video `|⟨e^{2iθ}⟩|` = 0.670 / 0.658 during drive; four turns
  would give ≈0.04. Noise only reduces coherence, so this is a bound.
- **Starting from motion barely changed the driven state** (coherence 0.670 vs 0.658,
  centroid rms 3.21 vs 3.16 px) but halved the drive line — pre-existing motion competes
  with capture rather than helping it.
- **Molly observed directly:** sometimes forward motion with sudden backward slips,
  sometimes back-and-forth — consistent with a drive at its capture threshold.
- **Free oscillation at 0.0600 Hz** (117 cts, SNR 25.6) seen in run 2's pre-drive window,
  excited by run 1. This is the f_off that Test A could not measure on an unexcited rotor.
  The drive suppressed it, 117 → 27.5 cts.
- **Preliminary answer to the plan's open question:** the response sits at f_elec/8, not
  the backward f_elec/4 — the 0.0400 Hz line was smaller in both runs. One frequency, two
  runs; not conclusive.

⚠ **`--amp 6400` is the ceiling** (amp + pedestal = 12800 = `V{n}_LIMIT`, keeping the HV
amp input inside 0–2.1 V). No more drive torque is available in software, so the deficit
has to be closed by geometry — which is what the hardware change below is for.

#### ⚠ V² test ATTEMPTED and INCONCLUSIVE — do not read a scaling out of it

A third run at **`--amp 3200`** (FE GPS **1476062143–1476062550**) was taken to test
τ ∝ V². **It does not measure the scaling and must not be quoted as if it does.**

| run | amp | start state | 0.0200 Hz line during |
|---|---|---|---|
| 1 | 6400 | at rest | 150.6 cts |
| 2 | 6400 | in motion | 65.7 cts |
| 3 | 3200 | in motion | 95.1 cts |

Halving the amplitude *raised* the line (ratio 0.69 against the 4.00 that V² predicts),
but **the initial condition alone moves the answer by 2.3× at fixed amplitude** — runs 1
and 2, both at 6400. The systematic is bigger than the effect. The three runs also began
from genuinely different states: the 0.0200 Hz line *before* the drive was 2.6, 22.6 and
1.6 cts respectively.

**Why it failed, for whoever retries it:** the test needs both amplitudes started from the
*same* condition, and the only clean one is rest — which took hours to reach after a drive.
It cannot be done back-to-back in an evening. Either allow the rotor to settle fully
between points, or find a reproducible way to prepare the initial state.

Two observations that do stand, independent of the scaling question:
- **The drive still couples strongly at half amplitude** — 95.1 cts, SNR 16.4 at
  `--amp 3200`. It did not switch off.
- **The driven rms is the same in all three runs** — 304.9 / 325.2 / 320.0 cts —
  independent of both amplitude and starting state. **Unexplained.** For a mechanism that
  should go as V² this is worth noticing rather than explaining away.

**Still open:** how far from the capture threshold the drive is. That remains unmeasured. Also unresolved: rocking vs slipping, rotation direction, and
whether 0.0600 Hz is really the trap frequency.

**Camera note:** `grab_basler.py` default `--exposure 2.0` saturates ~19% of the frame and
destroys the sail-angle measurement; **0.5 ms** works. The `/dev/shm` snapshot is throttled
to 2 Hz by `--snapshot-every 0.5`, fine below ~0.5 Hz rotor but aliased at the 1 Hz target
— use `--record` for anything faster.

### 2026-10-09 — new pickoff + beam realignment: PD is good again, and the LES signal axis FLIPPED

> **Provenance of this entry — written by Claude, not yet reviewed by Molly.**
>
> **MEASURED** (raw readings, Molly's or read live off the front end):
> the Ophir power / PD table; the LES PIT-vs-YAW amplitudes, SNRs and kurtoses;
> the 150 s → 600 s window comparison; the x–y phase and correlation; the GPS
> offset; the harmonic amplitudes behind the divisor check.
>
> **DERIVED** (arithmetic on the above — each is an inference, not a reading):
> "PD linear to ±4%" and the 411 counts/mW scale; "11.10 µW/count above 764"
> (a fit to five points); the 814× ND ratio; "DIVISOR = 2" (an interpretation of
> the harmonic pattern, though it agrees with the independent 09-14 timing);
> the `T ≈ sqrt(1/|df/dt|) ≈ 100 s` coherence limit; the per-block PD standard
> error.
>
> **Nothing here has been cross-checked by a second method except the divisor.**
> Treat the derived items as working numbers to be re-established, not as facts.

**Front-end GPS offset re-measured: +12833 s** (9876 on 09-11, 10155 on 09-14). It wanders
and it is accelerating. Re-measure every session.

#### The pushing beam, the ND30, and the pickoff

The pushing beam was cleaned up and the pickoff replaced, and **an ND30 now sits upstream
of both the pickoff and the chamber**. Measured with the Ophir at the chamber:

| counts | mW | PD | | counts | mW | PD |
|---|---|---|---|---|---|---|
| 1300 | 5.94 | 2440 | | 1150 | 4.29 | 1750 |
| 1250 | 5.40 | 2225 | | 1100 | 3.72 | 1545 |
| 1200 | 4.87 | 1980 | | 1300 + ND30 | **0.0073** | **2.35** |
| | | | | 0 | — | −0.80 (−0.85 with PD blocked) |

- ✅ **The PD is LINEAR to ±4% across an 814× range** — 411 counts/mW at 5.94 mW, 408 from
  the high-power slope, **432 at 7.3 µW**. This **supersedes the 2026-09-15 warning** that
  the PD was misaligned and must not be used as the power axis. It is a good power axis
  again. Supersedes the 283 (07-28) and 203 (08-03) scales.
- **Commanded→power is now 11.10 µW/count above a 764-count threshold** (was 11.87 above
  735 — 6% apart, consistent).
- **The ND30 measures 814×, i.e. OD 2.91**, not the nominal OD 3. Measure a stack, never
  assume it.
- ⚠ **`LASER_OFFSET = 0` is a TRUE optical off**: PD reads −0.80 unblocked and −0.85
  blocked, a 0.05-count difference, so essentially no light. July's 15.9 µW sub-threshold
  leakage is killed by the ND (→ ~20 nW at the sail). Software chopping with
  `laser_on.py` / `laser_off.py` is therefore clean and needs no shutter.
- ⚠ **A PD reading of ~0 at `LASER_OFFSET = 1300` is EXPECTED with the ND in**, because the
  pickoff now sits downstream of it (7.3 µW → ~3 counts). Do **not** read it as the
  2026-10-06 loose-MOD-cable failure. The 3.15-count step above dark is still a usable
  monitor: at 1024 Hz over a 600 s block its standard error is ~0.02 counts, 0.6% of the
  step. Check the dark level at the start *and* end of a session — drift there is the only
  thing that breaks it.
- The ND being in the science path promotes the existing open item **"tilt the ND filter to
  break the air-gap etalon"**: an untilted ND's transmission drifts with temperature, which
  would masquerade as a slowly changing force. The pickoff sitting *downstream* of the ND
  means the PD sees that drift — that is the compensation for losing absolute power
  monitoring.

#### ⚠ The LES signal axis has FLIPPED — track `LES_PIT`, not `LES_YAW`

Measured live on a rotating rotor, 150 s window, electrodes off:

| axis | DC | line amp | SNR | rms | kurtosis |
|---|---|---|---|---|---|
| **PIT** | +1362 | **397 cts** | **511** | 341 | −0.77 |
| YAW | −7357 | 148 cts | 212 | 167 | −0.81 |

Reference, `noise_budget_20260911_clean` **on LES_YAW**: line amplitude 331–539 counts,
median SNR 622. So PIT is now within ~20% of that reference and YAW is 3× worse.
Frequency precision goes as 1/SNR, and σ_f *is* the measurement in every force estimate —
so **the beam does not need moving, but the channel does.** `settled_check.py`,
`monitor_libration.py`, `track_spindown.py` and both noise-budget notebooks all still
default to `LES_YAW`. `LES_SUM = 80` is low versus 240 on 09-11 but irrelevant: SNR, not
light level, is the limit.

**x–y is usable again.** Both axes now see the motion (amplitude ratio 2.75:1, against the
old 1000:1). At the dominant line the relative phase is +2.4° with corr(x, y) = +0.81 — a
**line, not an ellipse**, so no whirl and no handedness to read. Rotation direction still
needs the camera.

#### DIVISOR = 2 confirmed independently, from the comb rather than by timing

A genuine line sits at 0.3550 Hz (44 counts) under a dominant 0.7100 Hz (137 counts), with
4f at 28 counts and the odd harmonics suppressed (3f = 8, 5f = 7) — exactly a 2-fold sail.
So the dominant line is 2f and rotation = dominant/2. This is a **third** independent route
to the same answer as the 09-14 stopwatch re-timing, and it needs no video.

#### ⚠ Coherent FFT window limit ≈ 100 s on a coasting rotor

Widening the analysis window from 150 s to 600 s made the measurement **worse**: PIT SNR
511 → 114 and amplitude 397 → 137. A coasting rotor chirps, and at the measured −1.0e-4
Hz/s the line smears across ~37 bins in 600 s. The limit is `T ≈ sqrt(1/|df/dt|) ≈ 100 s`.
**Use 100–150 s windows, or demodulate** — which is why `noise_budget_20260911_clean` made
demodulation its primary estimator. Do not widen a window expecting finer resolution.

#### New tool

`lab_utils/track_drive.py` — live rotor-frequency tracker for the electrode run. Reports
f_elec, f_rot and the **slip ratio** once per poll, plus SNR and the rotating/librating
kurtosis. Reads NDS2 rather than `cdsutils.getdata` (which streams in real time and so
blocks for the full window). **Derives the fundamental from the comb, with no divisor
constant anywhere in the file.** Validated against the 09-11 record: returns 0.7489 /
0.7487 / 0.7492 Hz at +1 h / +2 h / +10 h, matching the notebook's 0.748876 Hz.

```
python3 lab_utils/track_drive.py --h5 scan_fwd.h5          # headless, for an overnight run
python3 lab_utils/track_drive.py --gui --h5 scan_fwd.h5    # + live plot (needs DISPLAY)
```

`--h5` appends and **flushes one row at a time**, so a kill, a dropped ssh session or a dead
X server costs at most the poll in flight; re-running against an existing file appends
rather than truncating. `--gui` plots f_rot against the commanded f_elec/8 (the gap is the
slip), SNR and kurtosis, and the accumulating **f_elec → rotor curve**, which is the
deliverable of the scan and is expected to be non-monotonic. Acquisition runs in a daemon
thread so a fetch never freezes the window, and both paths call the same `poll_once()`, so
the plot cannot drift from the validated CLI.

**The GUI works over `ssh -X`/`-Y`**, and is built not to abuse it: it repaints only when a
new estimate actually arrives, rather than on a fixed animation tick. `FuncAnimation` would
have redrawn the whole canvas every interval regardless — at 1 Hz against a 60 s data
cadence that is ~60× more repaints than there is new data, which is barely noticeable
locally and is exactly what makes a forwarded plot feel sluggish. `--gui-interval` (default
2 s) only sets how often it checks.

#### ⚠ Two drag laws are in the repo and they disagree — unresolved

> **Resolved 2026-10-30:** most of the gap was I (the comparison notebook used 1.88e-11).
> Re-run with I = 1.1e-11: γ = 2.07e-15 vs 2.30e-15. Linear model adopted; see DECISIONS.

| source | law | γ | τ₀ |
|---|---|---|---|
| `damping_law_comparison.ipynb`, this log | τ_drag = τ₀ + γω | 3.53e-15 N·m·s/rad | 8.06e-16 N·m |
| `noise_budget_20260911_clean` | linear, γ = I/τ_mech | **2.2974e-15** | none |

γ differs by 1.5× and the constant term vanishes entirely. Both are in active use. Which is
right changes every sensitivity estimate in the programme. **Do not silently adopt one** —
see `docs/STATUS.md`.

