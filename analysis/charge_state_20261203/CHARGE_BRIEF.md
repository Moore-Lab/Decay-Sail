# Brief: `ctr_probe.py`, rotor charge readout on the centre electrode (V1)

For the student writing the code (from Molly and Claude, 2026-12-03). Physics and test plan: `HANDOFF.md` in this folder.
Read first: `CLAUDE.md` ("Hardware traps"), `lab_utils/README.md` (SW1/SW2 bit table).

## Goal

Measure the rotor's potential V_r (its charge, in volts) by modulating the centre electrode V1 and reading the rotor's
vertical motion. The vertical force goes as (V1 − V_r)², so with V1 = V_dc ± v the response at the modulation frequency
is proportional to (V_dc − V_r). Step V_dc through several levels, fit a straight line, and its zero is V_r.

## Where the code goes

- New branch `ctr-probe` from `main`, in its own git worktree (`git worktree add ../decay_sail_wt_ctr ctr-probe`).
  Nothing in `main` until tested on worker2. Commit on the branch, ask Molly before pushing.
- Start from `lab_utils/voltage_steps.py` on branch `voltage-steps` (`git show voltage-steps:lab_utils/voltage_steps.py`).
  Copy its structure: plan -> preflight -> run loop -> safe shutdown -> `selftest` with a mock front end. Use the same
  EPICS wrapper and logging style.

## What it drives

- **V1 only**, via `Y1:RDS-OUTS_V1_OFFSET` (counts). Never touch V2–V4, the oscillator (`DRVON`, `DRV_SINGAIN`,
  `DRV_COSGAIN`), `DRVMTRX`, or the laser.
- Square-wave modulation by writing `V1_OFFSET` alternately to V_dc + v and V_dc − v, with `V1_TRAMP` = 0 (set and read
  back after 1 s, at the start of every block: TRAMP resets between runs).
- EPICS writes take effect only every 125 ms (8 Hz), so the modulation must stay at **≤ 2 Hz** (default 1.5 Hz). Avoid
  multiples of 0.31 Hz (the libration).
- Counts to volts: ~0.0124 V/count (measured on V2–V4, AC path; **V1 on the DC path is not measured**). Record counts;
  convert only in the analysis.

## Modes

| mode | does | default |
|---|---|---|
| `steps` | DC levels 0 -> L -> 0 (calibration T1) | L = 1600, 3200, 4800 counts, 30 s each, 30 s at 0 between |
| `kelvin` | V_dc staircase up and down with fixed modulation ±v | V_dc 800, 1800, 2800, 4000, 2800, 1800, 800; v = 800 (peak 4800); 60 s per step |
| `monitor` | fixed V_dc ± v until Ctrl-C; keypresses log events ("u" UV on/off, "f" filament on/off, free text) | V_dc 3200, v 800 |

All levels are CLI options. A `plan` subcommand prints the full schedule, duration and peak counts without touching
anything.

## Safety (required; copy from voltage_steps.py)

- Nothing touches hardware without `--live`. Output switch stays off unless `--enable-outputs`.
- Preflight refuses if: any `V{1..4}_OFFSET` ≠ 0; the oscillator is on; `V1_SW1R` input bits (4, 8) not set;
  `V1_LIMIT` ≠ 12800; any level < 0 or > the cap.
- **Cap: 4800 counts (~60 V) until Molly raises it.** Enforce V_dc − v ≥ 0 (the amp only goes positive).
- Output bit: `sw2 | 1024` written to `V1_SW2S`. **Never write a whole SW2 word.** Restore the pre-run SW2 at the end.
- On exit and on Ctrl-C: TRAMP -> a few s, `V1_OFFSET` -> 0, wait out the ramp, restore TRAMP and SW2. A second Ctrl-C
  skips the wait.
- Before the first outputs-on run, also check what else sums into the V1 input (as LES/MON feed V2–V4; see
  `voltage_steps.py` preflight, lines ~300) and that it is isolated.

## What it logs (one run directory per run)

- `writes.csv`: every write, host time before/after, value, read-back.
- `blocks.csv`: front-end GPS (`Y1:DAQ-DC0_GPS`, read live; never a stored offset) and host time at each block edge.
- `events.csv`: keypress events with both times.
- `meta.json`: command line, all settings, pre-run state of every V1 channel, git commit.
- Later (not first version): UV LED (AFG-2225) and filament (PPX-1005) set and logged from the same script over USB.

## Analysis (separate script, `ctr_lockin.py`)

- Fetch from NDS for the run window: LES PIT, YAW, SUM and the V1 drive as stored in the front end (check that a V1
  OUT_DQ channel exists; if not, use writes.csv). Pad the window ±300 s (front-end clock drift).
- Demodulate each channel at f_mod and 2 f_mod, per step (drop the first few s after each V_dc change). Output a CSV:
  step, V_dc, amplitude and phase at 1f and 2f, with errors.
- Fit 1f (signed, using the phase) against V_dc: the zero crossing is V_r, with its error. Plot the fit.
- Write the result, with M/D/A labels, into `analysis/charge_state_20261203/`.

## Order of work

1. `plan` and `selftest` on the Mac (mock front end), including Ctrl-C mid-run.
2. On worker2, **only when Molly says the rotor is free**, outputs off (`--live` without `--enable-outputs`): check
   the writes land in the front end. Molly types the go.
3. Outputs on: only with Molly's typed go, `steps` first, rotor at rest, side camera running.

Do not run anything live while another session is driving the apparatus.
