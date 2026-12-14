# y1rds model change: Simulink edits for the push-map governor block (DRAFT for Molly, 2026-12-12: 23 inputs, 9 outputs)

Decision: `docs/DECISIONS.md` 2026-12-11. Plan and steps: `y1rds_model_change_commutation.md` (revision 2026-12-11).
- **C function:** `lab_utils/rcg/govern.c` (branch `cgov`); tests: `lab_utils/rcg/test_govern.py`, `scan_govern.py`
  (Mac). Worker2 side: `lab_utils/govern_feed.py` (writes the GOV_ channels; `selftest` drives the compiled block).
- **Model read from:** Dropbox `Microspheres/TFINER/data/models/y1rds.mdl` (the 2026-09-08 version; check it matches
  `/opt/rtcds/userapps/mastqg/y1rds.mdl` before editing).
- **Edit in:** MATLAB R2019a on worker2 (`/usr/local/MATLAB/R2019a/bin/matlab`), as for the 09-08 change.
- The November commutation block (`commutate.c`, `SIMULINK_EDITS.md`) is **not** built. This replaces it.
- No `cdsFunctionCall` has been built on this front end before (none in `y1rds` or `y1dmd`), so step 0 comes first.

## What changes, and what doesn't

Only inside the subsystem **`OUTS`**.
- A new block computes three electrode levels.
- They enter the existing input sums of V2, V4 and V3 as a **third input**.
- Everything after that is unchanged: each V{n} module's OFFSET, GAIN, `V{n}_LIMIT` 12800 and the SW2 output switch.
  So the levels are clamped and switched exactly like today's drive.
- DRV, DRVON, DRVMTRX and the LES/MON paths are untouched.
- The governor's levels share each sum with LES/MON (`In2`–`In4`) and the DRVMTRX row. The V{n} **INPUT** switch
  (SW1 bit 4) gates the whole sum (`y1rds_model_change_muxmatrix.md`), so it must be on (resting `SW1R` 12, which
  `voltage_steps.py`'s preflight already requires). LES/MON must be isolated at their own source switch (SW2R 512), and
  DRVON off, as for today's offset drive.
- After the restart every new channel is 0. With `GOV_ENABLE` 0 the block outputs 0, and with `GOV_WDOG_S`, `GOV_WCAP`,
  `GOV_FMIN` or `GOV_FTARGET` at 0 it refuses to drive even if enabled. So **the model behaves exactly as today**, and the
  worker2 governor (V{n}_OFFSET) works as before.

### Today (read from `y1rds.mdl`)
```
In2 (LES/MON) ─► Sum1 (in1) ┐                        Sum1 ─► V2 ─► Out2 (DAC 14)
Demux port 2  ─► Sum1 (in2) ┘                        Sum3 ─► V4 ─► Out4 (DAC 16)
(likewise In4 + Demux 4 ─► Sum3 ─► V4,  In3 + Demux 3 ─► Sum2 ─► V3)
```

### After

Picture of the edit, drawn from the running model (grey) with what you add (blue): `lab_utils/rcg/govern_simulink_edit.png`.

```
GOV_THETA … GOV_SHIFT_C (23 cdsEpicsIn) ─► GOV_MUX (23) ─► GOV (cdsFunctionCall) ─► GOV_DEMUX (9)
   GOV_DEMUX 1 (LVL_A) ─► Sum1 in3 (V2)        GOV_DEMUX 4 ─► GOV_THP   (cdsEpicsOutput)
   GOV_DEMUX 2 (LVL_B) ─► Sum3 in3 (V4)        GOV_DEMUX 5 ─► GOV_FMEAN (cdsEpicsOutput)
   GOV_DEMUX 3 (LVL_C) ─► Sum2 in3 (V3)        GOV_DEMUX 6 ─► GOV_STATE (cdsEpicsOutput)
                                               GOV_DEMUX 7 ─► GOV_GAIN  (cdsEpicsOutput)
                                               GOV_DEMUX 8 ─► GOV_NACC  (cdsEpicsOutput)
                                               GOV_DEMUX 9 ─► GOV_AGE   (cdsEpicsOutput)
```
**Mapping check:** A, B, C = V2, V4, V3 (CLAUDE.md, DECISIONS electrode map), so LVL_B goes to **Sum3** (V4) and LVL_C
to **Sum2** (V3). This crossing is deliberate (checked against `y1rds.mdl` by the 12-12 review).

## Before you edit: make going back one checkout

Nothing is driving during any of this. On worker2:
1. **Is the model under version control?** `cd /opt/rtcds/userapps/mastqg && git status` (and, if that says "not a git
   repository", `svn info`).
   - **If git:** `git add y1rds.mdl && git commit -m "y1rds as running before the GOV block"`. Note the hash.
   - **If neither:** copy it into the decay_sail repo on `main` once, as the record of the running model:
     `cp /opt/rtcds/userapps/mastqg/y1rds.mdl <decay_sail>/models/y1rds.mdl`, then `git add models/y1rds.mdl`,
     commit and push. Later model versions are committed over it, so git holds every version.
2. **Settings snapshot** (reads only): `python3 lab_utils/y1rds_snapshot.py find` (says which channel list it found),
   then `python3 lab_utils/y1rds_snapshot.py save`. Keep the file name it prints. Take it again just before the restart
   if time has passed.

## If you need to go back

Only needed if the new model is broken (won't start, or disturbs LES/DAQ). A failed build changes nothing on the
running front end, and a model that builds but doesn't spin the rotor can stay in, unused (all `GOV_*` at 0 → output 0).
1. Put the old model back: `git checkout <hash> -- y1rds.mdl` in userapps, or copy `models/y1rds.mdl` from the repo.
2. Build, install and restart `y1rds` as before.
3. `python3 lab_utils/y1rds_snapshot.py compare <snapshot file>`: it lists every setting that changed and prints the
   `caput` to restore each (switches by bit). It writes nothing; run the lines you want.
4. Check: `caget Y1:RDS-OUTS_GOV_STATE` fails (channel gone), V1–V4 `SW1R` 12 and `SW2R` 768, LES/MON `SW2R` 512.

Every restart, forward or back, interrupts LES, DAQ and any drive: do it with no run going.

## Steps

0. **Compile check on worker2, before touching the model** (2 min). RCG pastes the C file inside the model's cycle code,
   so the function becomes a GCC "nested function"; the Mac tests (clang) cannot check that. On worker2, in a `cgov`
   checkout:
   ```
   cd lab_utils/rcg && printf '#define FE_RATE 2048\nvoid sincos(double, double *, double *);\nvoid feCode(void)\n{\n  double in[23], out[9];\n  {\n#include "govern.c"\n  GOVERN(in, 23, out, 9);\n  }\n}\n' > /tmp/nest.c && gcc -fsyntax-only -Wall -I. /tmp/nest.c && echo NESTED-OK
   ```
   Expect `NESTED-OK` and no errors (warnings about unused `nargin`/`nargout` are fine). Paste the output to Claude.
1. **Put the C file where the build looks:** `cp lab_utils/rcg/govern.c /opt/rtcds/userapps/mastqg/src/govern.c`
   (make `src/` if needed). `/opt/rtcds` on worker2 is cymac1's share.
2. **Open the model:** start MATLAB, run `open_system('y1rds')`, then double-click **`OUTS`**.
3. **Add the 23 inputs, in this order** (the order is `argin[0..22]`). Use **`cdsEpicsIn`** from CDS_PARTS, named exactly:
   `GOV_THETA, GOV_OMEGA, GOV_SEQ, GOV_TFRAME, GOV_ENABLE, GOV_DIR, GOV_FTARGET, GOV_LEVEL, GOV_PBAND, GOV_LEADP,
   GOV_LEADN, GOV_WDOG_S, GOV_FMIN, GOV_WCAP, GOV_MINPUSH, GOV_MAP_K0, GOV_MAP_C8, GOV_MAP_S8, GOV_MAP_C16, GOV_MAP_S16,
   GOV_SHIFT_A, GOV_SHIFT_B, GOV_SHIFT_C`.
   They become `Y1:RDS-OUTS_GOV_THETA` and so on.
4. **Mux:** a Simulink **Mux** `GOV_MUX`, **Number of inputs = 23**. Wire the 23 inputs to ports 1–23 in the order above.
5. **Function block:** a **`cdsFunctionCall`** named `GOV`. Right-click → Properties → **Description**:
   `inline GOVERN /opt/rtcds/userapps/mastqg/src/govern.c` (exactly three fields). Wire `GOV_MUX` → `GOV`.
6. **Demux:** a Simulink **Demux** `GOV_DEMUX`, **Number of outputs = 9**. Wire `GOV` → `GOV_DEMUX`.
7. **Sums:** open `Sum1`, `Sum2`, `Sum3`. Their **List of signs** reads `|++`; change it to `|+++`, so each has a third
   input.
   - `GOV_DEMUX` 1 → `Sum1` in3 (V2)
   - `GOV_DEMUX` 2 → `Sum3` in3 (V4)
   - `GOV_DEMUX` 3 → `Sum2` in3 (V3)

   Leave `Sum` (V1, centre) at two inputs: the governor never drives V1.
8. **Monitors:** six **`cdsEpicsOutput`**: `GOV_THP` ← port 4, `GOV_FMEAN` ← 5, `GOV_STATE` ← 6, `GOV_GAIN` ← 7,
   `GOV_NACC` ← 8, `GOV_AGE` ← 9.
9. **DAQ (optional, recommended):** add the levels and THP to the `#DAQ Channels` list so step 4 can compare them with
   the tracker at full rate. Check the exact channel names RCG gives the Demux outputs before adding; ask Claude.
10. **Check:** Ctrl+D (Update Diagram) shows no unconnected ports. Count again: 23 inputs into the Mux, 9 Demux outputs.
    (RCG's own input-count check reads only up to 25 inputs, and reports a mismatch between the Mux and the C.)
11. **Build, install and restart `y1rds`** on cymac1 as for the 2026-09-08 DRVMTRX change.
    - "wrong number of inputs/outputs" means the Mux or Demux size, or the input order, doesn't match the C.
    - "needs three fields in Description" means check step 5.
    - A C compile error mentioning `govern.c`: stop and send it to Claude (step 0 should have caught it).

## After the restart (step 3 of the plan: nothing driven)
- `python3 lab_utils/y1rds_snapshot.py compare <snapshot file>`. Expected: the new `GOV_*` channels listed as new (all
  0, so not shown), possibly TRAMP reset; anything else (e.g. SW1R 8, as on 09-08) restore from its printed line.
- `caget` a few new channels: all 0. With everything 0, `GOV_STATE` reads **48** (16 below FMIN + 32 no TFRAME yet;
  ENABLE 0 so nothing trips), `GOV_GAIN` 0, `GOV_NACC` 0.
- **Precision check:** `caput Y1:RDS-OUTS_GOV_THETA 123456.789012` then `caget -g 15` it back. It must return all the
  decimals (a double record). `govern_feed.py` sends TFRAME as seconds since its start + 1000, and SEQ as the checksum
  TFRAME + THETA + OMEGA, which the block matches to 1e-3. Single-precision records would break more than the checksum:
  the unwrapped THETA (about 1.3 million deg per hour at 1 Hz) would lose 0.1° within about 40 min. Tell Claude what comes
  back.

## Settings (`govern_feed.py run` writes them at start, reads them back before ENABLE; prints them without `--live`)
| channel | value | note |
|---|---|---|
| `GOV_MAP_K0, C8, S8, C16, S16` | 0.0022, 0.085, −0.0898, −0.58, 0.0043 | g2 map (12-03), g1 normalisation (`pushmap_g2.json`) |
| `GOV_SHIFT_A, B, C` | 0, −15, 15 | g2 shifts |
| `GOV_LEVEL` | 3200 | as the night runs; the block caps at 6400 |
| `GOV_PBAND` | 0.12 | sim: 0.06–0.25 pass; 0.02 oscillates |
| `GOV_FTARGET` | 1.0 | |
| `GOV_FMIN` | 0.4 | below this the block is off (pump-up stays with worker2) |
| `GOV_WCAP` | 500 | deg/s; the sim peaks at ~390–400 at 1 Hz |
| `GOV_WDOG_S` | 0.5 | |
| `GOV_MINPUSH` | 0.15 | as live |
| `GOV_LEADP`, `GOV_LEADN` | 0.03 to start; calibrate (plan step 5) | sim window: `scan_govern_result.txt` |
