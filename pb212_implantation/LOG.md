# Pb-212 gas line log

Dated record of what was run on the gas line (Baratron, MKS 1179C MFC, cRIO-9066).
New entries at the top, newest first. Dates UTC unless noted. Label claims as measured (M),
derived (D) or assumed (A).

## Decisions

Made by the operator; dated. Method baseline: Wang J., dissertation, sec. 3.6 (220Rn
flow-through source, Po-216+ collected on a biased pin, 1 Hz polarity-flipping bias).

- 2026-12-07: carrier gas **argon** (not N2 as in Wang), through the neon-calibrated MFC;
  true Ar flow = indicated x GCF_Ar/GCF_Ne (about 1.39/1.46 = 0.95, from memory of the MKS
  table, to check against the manual).
- 2026-12-07: **no butterfly valve**; fixed (needle) valve between chamber and pump, so
  chamber pressure is set by flow and valve opening together. Target Wang's 10-20 mbar at
  ~5 sccm (needs ~0.008 L/s conductance, derived).
- 2026-12-07: implantation target is **thin Kapton tape**.
- 2026-12-07: regulator delivery kept low (gauge needle on zero) so the downstream source
  cannot be over-pressurised.

## Entries

### 2026-12-16 (UTC) — Re-pumped, Ar flow restored; preparing a lower-voltage load (lab PC)

- Chamber pumped, then Ar flow restored. Needle valve **5 turns open** (operator, M). At 14:27:59 UTC: 20.2 mbar, 5.09 sccm (setpoint 0.2626 V) (M, `data/2026-12-11/gas_gui_log.csv`).
- Plan: lower-voltage load (1 Hz, 10 % positive) to test whether the black spot from the 12-14 load at ±1 kV goes away. Scaling Wang's 1.2 kV in N2 by the Ar/N2 Paschen breakdown ratio at the same p·d (D, textbook constants: N2 A=12, B=342, γ=0.01; Ar A=12, B=180, γ=0.1): ratio 0.36–0.45 for p·d 1.5–15 Torr·cm (20 mbar, 1 mm–1 cm gap), giving **~430–540 V, ~500 V** in Ar. Tip-under-Kapton geometry not modelled.
- Implantation 3 started ~09:31 EST (14:31 UTC), time of the operator's report: **5 Vpp** on the Trek input (±500 V, D from 200 V/V), 1 Hz, 10 % positive; 20.2 mbar, 5.11 sccm Ar (M); same source as 12-14; pressure kept at 20 mbar so only the voltage changes.
- Stopped ~14:23 EST (19:23 UTC, time of the operator's report): voltage off, source closed. Load **~292 min**. Over the load 19.96 ± 0.07 mbar, 5.115 ± 0.012 sccm (mean ± sd, n = 34,583, M). Drift watch (alert outside 19.2–21.2 mbar or 4.8–5.4 sccm, or stale log) raised no alert.
- If the collection efficiency equals 12-14 (D, Pb-212 ingrowth 4.17 vs 3.49 h-equivalent, ×1.20): 2 mm square ~13k cpm at +15 min, ~14k at +75 min.
- Count 2 mm square, reported 14:43 EST (≤ +20 min after stop): **~400 cpm** gross (operator, M), ~380 net of 20 cpm background. That is **~3 %** of the ~13k expected at equal efficiency (D): ~30× lower. Cause not established.
- Operator reports a probable **open in the wiring** to the pin (M, how it was found not recorded). If that holds, this load is **not** a ±500 V test. It is roughly an unbiased (floating pin) baseline: ~3 % of the 12-14 biased collection, i.e. bias gives ≥ ~30× (D). Compare Wang 0 % vs 10 % positive: ~150 vs ~2,550 cpm (~6 %). The ±500 V black-spot test still needs to be repeated once the wiring is fixed.

### 2026-12-14 (UTC) — Source swapped to the intended source; pump-down; rate of rise (lab PC)

- GUI (PID 17196, started 12-11) logged continuously over the weekend: 0.146 mbar at 14:28 UTC, MFC 0 V (M).
- Vent: Baratron over range 14:30:21-14:42:12 UTC; operator swapped the old 10 kBq Rn-220 source for the intended source (activity and reference date not yet recorded). Pump-down from 134 mbar at 14:42:12; source line opened up to the MFC at 14:53:10 (step to 23.4 mbar); 4.0 mbar at 14:55:40, 0.72 at 15:00:46, 0.33 at 15:15, 0.242 mbar at 15:47, no upward steps (M). (12-09 after re-making connections: 0.258 mbar after ~5.5 h.)
- Rate of rise: needle valve closed ~15:49:00, reopened 15:56:09 UTC (from the data; 425 s), base 0.2416 mbar, peak 0.4485 mbar. Fits: 0-100 s 0.614 +- 0.004, 100-200 s 0.478 +- 0.002, 200-300 s 0.434 +- 0.002, 300-385 s 0.412 +- 0.003 ubar/s (M). 12-10 (source open, after overnight pumping), same windows: 0.668, 0.588, 0.549, 0.535. Today is 8-23 % lower in every window after ~1 h of pumping; rate still falling, so leak and outgassing not separated (D). No sign of a new leak from the swap (D).
- Second vent to place the Kapton tape: over range 16:19:54-16:34:26 UTC. Tape **fully covers the wire tip** (operator). Pump-down: 13.8 mbar at 16:35:24, 1.39 at 16:38:27 (M).
- Flow: setpoint 5 sccm Ar (0.2626 V) at 16:39:14; brief higher setpoints to fill faster, 50 sccm (2.6259 V) 16:40:34-16:40:46 and 10 sccm (0.5252 V) 16:41:25-16:41:46; back to 5 sccm from 16:41:46 (M). Pressure 20.55 +- 0.47 mbar over the 2 min to 16:44, still settling; flow 5.10 sccm Ar indicated (M).
- **Needle valve: about 5 turns open for ~20 mbar at 5 sccm Ar** (operator), vs about 3.5 turns on 12-10; reason not known.
- **Implantation 2 (new source).** Same recipe as 12-11: Trek 2220, 1 Hz, 10 % positive / 90 % negative, stepped to 10 Vpp in = +-1 kV, 1 MOhm series. Stepping started 11:47 EST (operator, corrected); full voltage reported at 16:47:33 UTC (lab PC clock). Load start taken as **~16:47 UTC**. No sign of arcing at full voltage (operator). Load length set by the operator's meetings; goal is a ballpark comparison with Wang's ~3800 cpm per 20 min at 1 kV.
- HV off and source closed ~20:44 UTC (operator; PC clock 20:43:50 at the message): **load ~3 h 57 min at +-1 kV**. Over 16:47-20:44: pressure 20.27 +- 0.15 mbar (20.17-20.72), flow 5.114 +- 0.012 sccm Ar indicated (M). A watch on the GUI log (pressure 15-25 mbar, flow > 4.5 sccm, log live) raised no alert.
- Count (operator): **~13,000 cpm**, GM pancake right at the tape, before the tab was cut off; tape removed 15:45 EST = 20:45 UTC, whole tape counted 15:55 EST (+10 min) (operator); background ~20 cpm (12-11). Per 20 min of load: 13,000 / 0.882 (4 h saturation) / 11.85 = **~1240 cpm** (D). At removal Bi-212/Pb-212 activity is 0.67 after this load vs 0.25 for the 53 min 12-11 load and 0.11 for a 20 min load (Bateman, constant production; D), so an early count of a long load reads high: relative to a 20 min load counted at once, by 1.5x (equal GM efficiency for both betas) to 6x (Bi-212 chain only). Wang-comparable ~200-800 cpm per 20 min vs his ~3800 at 1 kV (his count timing unknown) (D). vs 12-11 (~90 per 20 min, count geometry not recorded): ~5-10x more loading after the same correction (D).
- Tape cut to a **2 mm square over the wire: ~10,500 cpm** (operator, same pancake), i.e. ~80 % of the whole-tape count within ~4 mm^2 (D; ingrowth between the two counts changes this by <= 2 %; change in counting efficiency with source size/position on the window not corrected). Remainder not counted separately. Implanted side faced the pancake (operator). Activity estimate with typical pancake 4pi efficiencies (A: Pb-212 beta ~15 %, Bi-212/Tl-208 beta ~30-35 %, 6-9 MeV alpha ~20 %): ~0.52 counts per Pb-212 decay at +15 min, so **Pb-212 ~415 Bq on the whole tape, ~340 Bq in the 2 mm square** at removal, uncertain by ~2x (D). Implies ~1800 Pb-212 atoms/s collected (saturation activity, D). 2 mm count ~16:00 EST (+15 min after removal) (operator).
- Recount plan for the 2 mm square (same position and duration): +2 h (17:45 EST) and next morning (+~18 h). Expected from 10.5k at +15 min (Bateman, D): +2 h 12.5k cpm if the pancake counts mainly the Bi-212 chain, 10.7k if Pb-212 and Bi-212 betas count equally; +18 h 5.0k vs 4.0k.
- Source (operator): 100 kBq Rn-220 (Th-228) source bought May 2024, **~40 kBq now** (Th-228 decay, 1.91 y: 39 kBq, D, consistent). Operator: Wang's loading data were taken with this source when it was ~2x stronger (73-80 kBq if early 2025, D); his dissertation text quotes a 10 kBq (2023-01-01) source for the setup. Collection efficiency ~1800 Pb-212/s / 40,000 Rn-220/s = **~4.5 %** (D). After the ~2x source decay, ~4x below Wang remains unexplained. Alternative (operator 12-14, "probably"): Wang's Fig. 3.16 used the 10 kBq source (~7-9 kBq when measured, D). Then his 3800 cpm/20 min with our counting efficiency and an immediate count would imply ~180 % collection (D), i.e. impossible; it only fits if his count rate per Bq was several times ours (later counting with Bi-212 ingrown: up to ~3.6x; a more efficient counter or geometry), so absolute comparison needs his count timing and counter efficiency. Efficiency plan: `efficiency_plan.md`.
- Recount 2 mm square 17:00 EST (+1.25 h): **~11,500 cpm** (operator). Ratio to the +15 min count 1.095 (+-0.015 if both were 1 min counts, A); Bateman predicts 1.029 for equal Pb/Bi-chain efficiency and 1.155 for Bi-chain only. Fit: Bi-chain counts per decay / Pb-212 counts per decay = **3.6 (2.6-5.3)** (D), consistent with the assumed efficiencies (0.51/0.15 = 3.4), so the ~415 Bq estimate stands (absolute scale still assumed). With this weighting an early count of the 237 min load reads 2.6x high relative to a 20 min load counted at once: **~480 cpm per 20 min Wang-equivalent, ~8x below his ~3800** (D; his count timing unknown). Predicted (same fit): 17:45 EST ~11.6k, next day 09:45 EST ~4.5k cpm.
- Recount 2 mm square 17:46 EST (+2.0 h): **~11,500 cpm** (operator), vs 11.6k predicted (M vs D): consistent with Bi-212 at equilibrium (flat).
- 12-15 recount missed. Recount 2 mm square 2026-12-16 ~09:00 EST (+39.2 h after the 17:46 count; time taken as the time of the report): **~850 cpm** (operator, M). Predicted from 11,500 with the 10.64 h Pb-212 half-life and ~20 cpm background: ~910 cpm (D). Measured/predicted 0.93; the implied half-life is 10.35 h (D, no count uncertainty or timing error included). Consistent with Pb-212 carrying the activity; no long-lived contaminant visible at this level.

### 2026-12-11 (UTC) — Pressure found at 30 mbar; needle valve opened fully to pump down; GUI restarted (lab PC)

- Overnight 12-10 -> 11 log (`gas_gui_log_1209.csv`, scratch) ends 05:29:07 UTC at 0.554 mbar, still pumping down; GUI stopped with the previous session again. No log 05:29-20:11 UTC (M).
- GUI restarted read-only, detached so it survives the session (`gas_gui.py --gas Ar --csv data/2026-12-11/gas_gui_log.csv`, PID 17196), 20:11:08 UTC. Chamber at 30.08 mbar, flow at zero offset (0.92 sccm), setpoint 0 V (M). Cause of the rise from 0.55 mbar not recorded.
- Pressure fell to 26.3 mbar by 20:12:40, then rose ~0.05 mbar/s to 26.75 at 20:13:17 (unexplained). Operator opened the needle valve fully; pressure falling from 20:13:18 (21.2 mbar at 20:13:34, 9.2 mbar at 20:14:18) (M).
- **Needle valve setting for 20 mbar at 5 sccm Ar (12-10): about 3.5 turns open** (operator; to be refined). The valve is now fully open, so this setting has to be re-found before flowing.
- **First implantation attempt (ballpark check, operator).** MFC 5 sccm Ar (0.2626 V) from ~20:30 UTC; pressure 19.4-20.7 mbar in 2 min samples 20:33-20:44, flow 5.08-5.11 sccm Ar indicated (vs 4.87 on 12-10 at the same setpoint, unexplained) (M). Pin bias: Trek 2220 (200 V/V), 1 Hz square, 10 % positive / 90 % negative, stepped up to 10 Vpp in = +-1 kV, 1 MOhm in series; full voltage reached 15:45 EST = **20:45 UTC** (operator). No discharge or other issue seen (operator). Target: Kapton tape. Planned ~1 h load, then Geiger count for a ballpark.
- Load stopped ~21:38 UTC (operator; setpoint 0 V by 21:38:41): **~53 min at +-1 kV**. Over 20:45-21:38: pressure 21.19 +- 0.31 mbar (range 20.35-21.48), rising slowly 20.6 -> 21.5 mbar; flow 5.10 sccm Ar indicated (M). Source in line: the **older 10 kBq Rn-220 source**, not the one intended for implantation (operator). If this is the 10 kBq (2023-01-01) Pylon TH-1025 of Wang sec. 3.6, Th-228 decay (1.91 y) puts it at ~2.4 kBq now (D; reference date assumed). Geometry (operator): lid with a 1" Kapton disk with the pin wire in it, surrounded by grounded aluminium at the same height. First Geiger count shortly after removal, on the tape: **~250 cpm** (operator); background with no tape **~20 cpm** (operator), so net ~230 cpm, ~12x background. Count time, counter model and time of count not yet recorded. No recounts (operator left); by next week Pb-212 is down to ~1 %, so this tape cannot be recounted (D).
- Next (operator, next week): swap in the intended (stronger) source, pump down, same recipe; count at ~0, 1, 2, 4 h after removal with removal time noted. If the new source is ~20x the old one's activity, expect ~20x the loading (D; assumes the same radon transport and enough surface neutralisation at 10 % positive, else try 20 %). Open: new source activity and reference date; wire tip bare or under tape and stack thickness; counter model; required spot size (decides whether to simulate the field).
- Left running: GUI (PID 17196) logging to `data/2026-12-11/gas_gui_log.csv`; MFC 0 V. Gas-line valve state at departure not recorded. Wang's Fig. 3.16a fit scaled to 53 min gives ~10,000 cpm with his counter and geometry (D); not directly comparable.

### 2026-12-10 (UTC, afternoon) — First 5 sccm Ar flow through the source; needle valve set for 20 mbar; 5.5 h steady (lab PC, operator's go)

- Valves open (operator: needle valve, MFC-to-cylinder shutoff, cylinder). MFC setpoint 5 sccm Ar = 0.2626 V written 14:57:36 UTC from a separate nifpga session (read back 0.2626 V). Flow rose 4-5 s later (0.90 -> 4.58 sccm Ar at 14:57:42) and settled at 4.81-4.84 (M).
- `gas_gui.py`: y axes now scale to the plotted data (relim had included the target band and the full-scale line). GUI restarted 14:59:46-48 by force-stopping the old process (skips the 0 V close handler); setpoint held at 0.2626 V, flow unchanged, 2.6 s log gap (M).
- Operator target: 20 mbar at 5 sccm. Needle valve adjustments ~16:20:30, ~16:22:55 and half a turn open ~16:25:40 UTC (from the data and operator); needle valve left at this setting from then on (operator: this is the setting to keep).
- Steady state 16:40-22:11 UTC (5.5 h): pressure 20.19 mbar, sd 0.04 (min 20.05, max 20.25), drifting up 20.06 -> 20.24 mbar hourly means; flow 4.873 +- 0.011 sccm Ar indicated (M). Indicated flow 2.5 % below the 5 sccm setpoint, unexplained (zero offset ~0.9 sccm Ar and low-setpoint accuracy both unverified).
- Stop: operator closed the shutoff before the MFC (~22:11:30: flow reading jumped 4.43-5.61 sccm for ~10 s), then set the MFC to 0 V in the GUI at 22:12:10; flow to zero offset in 2 s, chamber pumping down (19.74 mbar at 22:12:27) (M). Between 22:11:38 and 22:12:10, with the shutoff closed and the needle valve untouched, pressure rose linearly 20.24 -> 20.74 mbar (~16 ubar/s) while the MFC still read 4.86 sccm; unexplained.
- Left overnight 12-10 -> 11 (operator): pumping down, MFC 0 V and shutoff before the MFC closed, needle valve at the 20 mbar setting, GUI logging. Plan (operator) for 12-11: remove the chamber bottom, load Kapton tape, start loading tests.
- Data: `data/2026-12-10/gas_gui_log_1209-1211.csv` (continuous 12-09 16:52 to 12-11 05:29 UTC).

### 2026-12-10 (UTC) — Overnight pump-down with source open; rate of rise with source open (lab PC)

- Overnight (source open both sides, MFC-to-cylinder valve closed, MFC 0 V), GUI logged without gaps (max 1.7 s): 0.259 mbar at 22:20, 0.235 at 04:20, 0.225 mbar at 14:19 UTC (M).
- Rate of rise: needle valve closed 14:19:24 UTC (from the data; `plot_leak.py --after "2026-12-10 14:19" --until "2026-12-10 14:25:45"`), base 0.2248 mbar. 0.229 -> 0.451 mbar in 380 s; 100 s fits 0.668, 0.588, 0.549, then 0.535 +- 0.002 ubar/s (300-385 s) (M). About 2.4x the 100 s rate with the source closed on 12-09 (0.27) at the same point after closure; the pumped volume is larger now and not measured, so the gas-load ratio is larger than 2.4 (D). Rate still falling, more slowly than the 12-08 curve; leak vs outgassing not separated (D).
- If all of the 0.535 ubar/s were air: air/Ar at 5 sccm (84 ubar L/s) <= ~0.6 % x V[L] (D; V unknown).
- Judgement (operator, 2026-12-10): gas load with the source open is well below the planned flow; no volume measurement or further leak testing needed.
- Plot: `data/2026-12-10/ror_1210.png`.

### 2026-12-09 (UTC) — Rate of rise after re-making connections; source opened and pumped; left pumping overnight (lab PC)

- Overnight 12-08 -> 09 (source valve closed, MFC 0 V): 4.5 mbar at 22:10, 0.27 at 23:10, 0.173 mbar at 05:29 UTC, when the GUI stopped logging (no error recorded; likely the previous Claude session ending). No log 05:29-16:52 UTC (M).
- Operator re-made connections, then GUI restarted read-only (`gas_gui.py --gas Ar --csv <scratch>/gas_gui_log_1209.csv`) at 16:52:35 UTC; 0.156 mbar.
- Short rate of rise: needle valve closed ~16:52:50 UTC (from the data). Fit 16:52:55-16:54:36 (101 s): 0.274 +- 0.002 ubar/s; first 50 s 0.300 +- 0.006, next 51 s 0.255 +- 0.006; residual sd 0.9 ubar (gauge noise) (M). Comparable to or below 12-08 (0.40 ubar/s at closure); still falling, so 100 s does not separate leak from outgassing (D). Needle valve reopened ~16:54:40.
- Operator opened the source at 16:55:16 (step to 1.00 mbar), then the back of the source at 16:55:32, pumping the air in the line up to the closed MFC-to-cylinder valve: peak 31.4 mbar at 16:55:35 (M).
- Pump-down: 10.4 mbar at 16:56:26, 1.95 at 16:59:08, 0.425 at 17:26, 0.321 at 18:27, 0.272 at 20:29, 0.258 mbar at 22:22 UTC; no upward steps; ~0.01 mbar/h decline at the end (M). Flow at zero offset (0.93 sccm) throughout, setpoint 0 V.
- Left overnight (operator): pump on, needle valve open, source open both sides, MFC-to-cylinder valve closed, cylinder closed, MFC 0 V, GUI logging. Plan: rate of rise with the source open, then 5 sccm Ar and tune needle valve to 10-20 mbar.

### 2026-12-08 (UTC, evening) — Source plumbed in; pump-down to the closed source valve, left overnight (lab PC)

- MFC setpoint set to 0 V at 20:23:07 (was 5 V from the overnight pump-out) before any cylinder opening. Operator plumbed in the Rn-220 source (chamber vented, Baratron over range at 22:29). Pump-down from ~22:29:40: 55 mbar at 22:30:10, 11.2 at 22:31:10, 2.9 at 22:33:11, 1.05 mbar at 22:36:12 and falling (M).
- Left overnight: pump on, needle valve open, **source valve closed** (chamber pumped up to the source valve), MFC at 0 V, cylinder closed, GUI logging to scratch `gas_gui_log_ar2.csv`. Next (planned): open the source, zero flow, 5 sccm Ar, tune needle valve to 10-20 mbar.

### 2026-12-08 (UTC) — Overnight base pressure; rate-of-rise test (lab PC, operator closed the needle valve)

- Overnight (MFC fully open, cylinder closed, needle valve open): Baratron 0.355 mbar at 23:57, 0.199 at 08:32, 0.181 mbar at 13:27 (13.6 mV; zero offset not separated from real pressure), still creeping down; noise sd 0.9 ubar at 2 Hz (M).
- Rate of rise: needle valve closed 13:27:52 UTC (from the data), MFC open (gas line included), cylinder closed; held 6.9 h to 20:19:44. 0.18 -> 3.99 mbar. Rise rate (60 s sliding fit) 0.40 ubar/s at closure, ~0.10 after ~2 h, 0.08-0.10 ubar/s in the last hour (M). Two temporary dips at ~15:33 and ~16:53 UTC (to 0.06 ubar/s), unexplained. Falling rate = mostly outgassing; a leak at a few mbar would be constant, so ~0.09 ubar/s bounds the leak from above (D).
- Air fraction at 5 sccm Ar (84 ubar L/s), if all of the late rise were air: <= ~0.1 % x V[L] (D; chamber + line volume not yet given).
- Judgement (operator, 2026-12-08): leak negligible for the purpose; the 5 sccm flow is to flush radon out of the source and dominates any small leak. No further leak testing planned.
- Data and plots: `data/2026-12-08/overnight_pumpout_gui_log.csv`, `leak_rate.png` (`plot_leak.py`), `rate_of_rise.png` (first 11 min).

### 2026-12-07 (UTC, evening) — First pump-down; MFC left fully open overnight to pump out the gas line (lab PC, operator's go)

- GUI (`gas_gui.py --gas Ar`, now mbar display, 10-20 mbar band, Ar units, Zero flow button) used for 50 and 100 sccm-Ne setpoints at 20:18:49 and 22:11:41 (operator). Both channels dropped to ~0 V at 22:31:49 (Baratron 10.40 -> 0.0002 V, flow 0.00002 V) and were back by 22:40:49; cause not recorded (looked like power, not confirmed).
- Pump on 22:41:33 (GPS 1480718511), needle valve fully open, MFC closed: 117 mbar at 22:41:35, 61 at 22:41:47, 28 at 22:42:09, 2.95 mbar at 22:44:59 (M). Pressure fell by less each 3 s step as it went (84 %, 85 %, 86 % of the previous sample...).
- Cylinder valve closed (operator). MFC setpoint 5.000 V (full scale) at 22:44:58 (GPS 1480718716), written by a separate nifpga session; GUI kept running and reads it back. Trapped line gas: flow peak 82 sccm Ar at 22:45:03, chamber peak 11.68 mbar at 22:45:11, back to 6.27 mbar at 22:45:58 and falling; flow reading ~1.0 sccm Ar (zero offset ~0.92, not zeroed) (M).
- Left overnight: pump on, needle valve open, MFC fully open, cylinder closed, GUI logging at 2 Hz to lab PC scratch `gas_gui_log_ar2.csv`. Next (planned): base pressure, then rate-of-rise leak test (MFC to 0, isolate pump, watch rise).

### 2026-12-07 (UTC) — Pb-212 gas line: first cRIO readout and MKS 1179C flow test at 100 sccm Ne; live GUI (lab PC, operator's go)

- Ran (lab Windows PC, branch `pb212-gas-control`, `pb212_implantation/crio_gas.py`): first attempt by hostname failed (RpcConnectionError; `NI-cRIO-9066-01c7bdc7` now resolves to stale campus IP 10.66.189.247, no reply); cRIO is on the PC's direct Ethernet at 169.254.0.1 (NI MAC 00-80-2F-17-2A-0F), now the default resource. Baseline `crio_gas.py --resource rio://169.254.0.1/RIO0 -n 3` 20:09:07-20:09:11 (GPS 1480709365-369). Run 1 `--setpoint-sccm 100 -n 30` 20:10:26-20:10:57 (GPS 1480709444-475); read-only check 20:11:04 (GPS 1480709482). Regulator turned up, run 2 same command 20:14:34-20:15:10 (GPS 1480709692-728). Setpoint returned to 0 V after each. GPS from the PC clock (cymac1 not involved).
- Saw (M, MFC flow-out scaled 0-5 V = 0-100 sccm Ne): at setpoint 0, flow 0.90-0.96 sccm (within the < 1 % FS closed-valve spec or an output offset). Run 1: 95.0 sccm peak at 2 s, then decayed to 10.7 sccm at 29 s, halving times 11, 8, 7 s. Run 2: 99.9 sccm within 1 s, then 99.34-100.14 sccm for 29 s. Regulator delivery gauge needle on zero for both runs, so delivery pressure is below gauge resolution and not measured; the run-1 decay is consistent with a supply limit (A, not tested otherwise). Low delivery pressure kept on purpose so the downstream source cannot be over-pressurised (operator's choice). Baratron (AI0) 10.40 V throughout = over range (> 100 Torr FS), chamber not pumped (pump off), as expected.
- Added `pb212_implantation/gas_gui.py` (live readouts + strip charts + clamped setpoint, writes 0 V on close); starts and polls at 2 Hz, Apply/close not yet exercised on hardware. Commit 99373bb.
- Data: lab PC scratch CSVs `mfc_max_test.csv`, `mfc_max_test2.csv` (not archived).
