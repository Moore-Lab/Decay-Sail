# charge_source: filament (NGE102) and UV LED (AFG-2225) remote control

Branch `charge-source`. Code only; nothing was sent to any instrument (not reachable from the Mac).
Labels: M measured, D derived from a manual, A assumed.

## Built
`lab_utils/charge_source/`: `usbtmc.py` (os.open transport, pyserial transport, FakeTransport), `nge102.py` and
`afg2225.py` (pure command builders + hard limits), `plan.py` (timed plans, `blocks_schedule()`), `session.py`
(runner, dry-run, 1 s CSV log, cleanup, signal handlers), `cli.py`, `test_charge_source.py`.
Run as `python3 -m lab_utils.charge_source.cli ...` from the repo root (or `lab_utils`'s parent).

- Dry-run unless `--live`. `status` is also dry unless `--live` (then it sends queries only, plus `INST:NSEL n`).
- `on --source filament|uv|both` needs `--hold-s N` (stays on, then ramps off) or an explicit `--leave-on`
  (prints SYST:LOC and leaves the outputs on). `off` ramps down from `--from-current` (default `--current`).
- `blocks --on-s --off-s --cycles --baseline-s [--start-at-fe-gps G] [--log f.csv]`: baseline OFF, then ON/OFF
  cycles. ON starts the ramp-up (setpoint reached `--ramp-s` later); OFF starts the ramp-down. Log columns:
  host_iso, host_unix, source (filament/bias/uv), state (OFF/RAMP_UP/ON/RAMP_DOWN), set_v, set_i, meas_v, meas_i,
  every 1 s. UV has no readback (set only). `--start-at-fe-gps` reads the front-end GPS once with
  `caget -t Y1:DAQ-DC0_GPS` and converts to host time (not run).
- `plan.blocks_schedule(baseline_s, on_s, off_s, cycles, t0)` returns `[(t, 'ON'|'OFF')]` for ctr_probe alignment.
- Limits (code refuses with exit 2, nothing sent): heater I <= 1.9 A, ceiling <= 0.65 V (Molly's lab operating point, 12-22), ramp >= 10 steps and
  first step >= 1 mA; bias |V| <= 30 V, limit <= 20 mA; UV level+1 mV <= 9.0 V, level-1 mV >= 0.
  Bias sign is set by wiring (NGE output is 0..+32 V): `--bias-v -10` is accepted and sent as 10.000 V.
- Cleanup (finally + SIGINT/SIGTERM): UV OUTP1 OFF; bias OFF; heater current limit stepped down over 2 s (5 steps)
  then OFF; `OUTP:GEN OFF`; `SYST:LOC` on both. Only outputs touched are switched; the master `OUTP:GEN` is
  turned off whenever the heater or bias was touched (so a hand-set channel is also stopped).

## SCPI used and sources
NGE102: R&S NGE100 User Manual 5601.1314.02 v04 (fetched 2026-12-22), ch. 6.6: `INST:NSEL n` (p.84),
`VOLT`, `CURR` (p.93), `OUTP:SEL`, `OUTP:GEN` (p.85-86), `MEAS:VOLT?`, `MEAS:CURR?` (p.92), `SYST:LOC` (p.80), `*IDN?` (p.79).
AFG-2225: User Manual (Farnell 2344129), command appendix: `OUTP1 ON|OFF`, `OUTP1:LOAD INF` (p.213), `SOUR1:FUNC SIN`
(p.206), `SOUR1:FREQ` (p.207), `SOUR1:AMPL <x>VPP` (p.209), `SOUR1:DCO` (p.210), `SOUR1:APPL?` (p.205),
`SYST:ERR?`, `*IDN?` (p.193), `SYST:LOC` (p.199).

## Findings that change the design (D)
1. **AFG-2225 has no DC function** (FUNCtion list: SIN SQU RAMP PULS NOIS USER; no APPLy:DC). The "DC" level is a
   sine at 2 mVpp (minimum into High Z) plus `DCO` offset; the LED sees level +- 1 mV. Level limit and the
   never-negative rule include that 1 mV. A front-panel DC mode, if any, has no documented command.
2. `APPLy` turns the output ON by itself (manual p.200), so it is not used; `OUTP1 ON` is sent only after
   load, amplitude and offset are set and read back (the run refuses and cleans up if the readback disagrees).
3. Changing load 50 ohm <-> High Z doubles/halves amplitude and offset (p.209-214), hence load first, then values.
4. NGE: in CV the current limit only bites when below the actual current, so the early part of a ramp-down may not
   change the current. Output goes through both `OUTP:SEL` (channel) and `OUTP:GEN` (master).

## UNVERIFIED
- The manual is the **NGE100** v04, not the NGE100B; the unit (0aad:0197) may be either. `INST:NSEL`/`OUTP:SEL`/`OUTP:GEN` are
  believed the same on both. The NGE100B manual fetch returned 404.
- Whether remote commands lock the NGE front panel without `SYST:REM` (not sent, so Molly's panel stays usable); `SYST:LOC` is sent on exit anyway.
- Message terminator `\n` on the AFG serial port (manual: LF or LF CR; CDC-ACM baud ignored). Reply line ending unchecked.
- AFG 2 mVpp minimum into High Z and offset rule |Voff| < Vmax - Vpp/2 are from the manual, not measured.
- The 1 kHz sine (any frequency) on the LED, and whether 1 mV ripple matters: D, not measured.
- `caget` on the host and `/dev/usbtmc2`, `/dev/ttyACM1` numbering: as given in the brief (not rechecked).
- Whether the NGE accepts `CURR` below ~10 mA steps cleanly and whether 0.65 V ceiling = 10 mV step is exact: untested.

## Tests
`python3 -m pytest lab_utils/charge_source -q` -> 31 passed (Mac, fake transport): ramp shape (ceiling first, >=10
monotonic steps, enable once), ramp-down ends OFF, bias order, AFG never enabled before prepare / no APPLy, limits
refused (13 cases, nothing sent), AFG readback mismatch refuses ON, dry-run sends nothing, status read-only,
on/hold/off, `--leave-on`, cleanup on exception / SIGTERM / mid-ramp failure (<= 3 s, bias first, local),
blocks schedule, ramp-too-long refusal, blocks CSV rows and states, `--start-at-fe-gps` wait.
Skipped: any real instrument, real USB-TMC / pyserial transports (untested on the Mac), real `caget`,
timing accuracy on a loaded machine.

## First commands on worker2 (from the repo root, `cds` env). Each is a proposal for Molly; run only with her go.
1. Dry first, then status only (queries, read-only):
   `python3 -m lab_utils.charge_source.cli status` then `python3 -m lab_utils.charge_source.cli --live status`
   Check `*IDN?` replies, that `OUTP:GEN?` is 0, CH1/CH2 outputs 0, AFG `OUTP1:LOAD?`, `SYST:ERR?`.
2. Cold filament, 0.2 A, ceiling 0.65 V, bias off, 20 s ramp, hold 10 s:
   `python3 -m lab_utils.charge_source.cli --live on --source filament --current 0.2 --ceiling 0.65 --hold-s 10`
   (dry-run it without `--live` first and read the sequence). Watch the supply: expect CC at 0.2 A, ~0.04 V cold.
3. LED 6.5 V for 5 s (I ~ 4 mA by (6.5-5.8)/170 ohm, D):
   `python3 -m lab_utils.charge_source.cli --live on --source uv --level 6.5 --hold-s 5`
   Check by eye it lights; afterwards `status` should show OUTP1 0.
