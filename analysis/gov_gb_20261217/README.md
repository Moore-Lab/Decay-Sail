# Governor G-b / G-b2 2026-12-17: push angles (outputs off)

Data: Dropbox `spinup/2026-12-17/gov_gb/` (17:54) and `gov_gb2/` (20:14, after the Demux1 rewire). Results per run in
`gb/`, `gb2/`. Scripts: `push_angles.py DATA OUT ROUGH` (FE↔host clock from the spin-up OFFSET writes vs OUT_DQ edges;
its shift scans were the first attempt, superseded), `phase_check.py DATA OUT TITLE [clockfile]` (m=16 phase of each
output vs the push map at the tracker angle; plot `push_vs_angle.png`), `thp_check.py DATA` (clock-free: block THP vs
tracker angle, both on worker2's clock), `spin_phase.py DATA OUT [clockfile]` (same phase for brake_offsets' spin-up pushes).

Clock: per-run fits gave drift 1.303 (G-b) and 1.210 ms/s (G-b2); the two runs' offsets 2.3 h apart give 1.2270 ms/s
(commutate.c: ~1.23). `clock_fixeddrift.txt` uses 1.2270 and gives sharper patterns (|z| 0.19-0.20 vs 0.13); used below.
Window residuals of the clock fit ±10-40 ms (≈ ±2-7° at 180°/s): the absolute phases carry that uncertainty (D).

Results (M unless marked):
- **Wiring.** G-b: V2 +6.5°, V4 −8.5°, V3 −1.1° after the map with A=V2, B=V4, C=V3, i.e. a common +7° plus the B/C swap
  (±7.5°, mod 22.5°). Saved y1rds.mdl (16:47) had Demux1 out 2 → Sum2 (V3), out 3 → Sum3 (V4). Molly rewired (mdl 19:49,
  md5 563a9308), rebuilt, restored (20:08). G-b2: V2 +7.39°, V4 +7.34°, V3 +7.40°: all three outputs now on the same
  pattern, so the swap is gone.
- **Timing: the block's pushes sit ~7.4° (≈41 ms at 181°/s) later in rotor angle than the map**, in both runs.
  Clock-free check (`thp_check.py`): THP − tracker angle at the same worker2 time = −6.6° (G-b) and −6.5° (G-b2),
  ≈ −37 ms, IQR ±5.5°; agrees in sign and size. Sector ambiguity (7.5° = one electrode) is resolved by this check (late,
  not 15° early).
- brake_offsets' spin-up pushes (the method that does spin it, `--c-assumed-by-motion 0.030`) sit ~5° *before* the map
  (G-b2: −4.8, −5.6, −4.9°; G-b −2.6…−7.3°; sparse pushes, |z| 0.002-0.004).
- So the block is ~12° (~70 ms) later than brake_offsets, with LEAD 0.03 s. The delay the block cannot see is then
  ~70 ms rather than the ~0 assumed by LEAD 0.03 (D). Where the 70 ms comes from is not established.
- OUT_DQ values outside 0..3200 (−1236…+4436): a few ms at each switch edge, DAQ downsampling-filter ringing; OUTMON shows only 0/3200.

## G-b3 (20:47, `--lead 0.10,0.10`, spin-up then feed, outputs off)
- Clock: G-b3's own fit agrees with G-b2's extrapolated at 1.227 ms/s to +3.1 ms (M).
- Clock-free THP − tracker angle: **+5.84°** (+33 ms), was −6.5° at lead 0.03. Change +12.3° ≈ 0.07 s × 182°/s (M).
- OUT_DQ m=16 phase: **−5.08°** on all three outputs (G-b2 +7.4°): now on the same side as brake_offsets' pushes (~−5°, G-b2
  spin-up). Per-window (60 s) phase drifts by ~+3-4° over the 10 min in both G-b2 and G-b3 (unexplained).
- **Spread doubled:** per-edge angle error IQR −8.0…+0.9° (G-b3) vs +4.2…+8.9° (G-b2); m=16 |z| 0.08 vs 0.20 (`edge_err.py`,
  `phase_windows.py`). Offline (`horizon_sim.py`, G-b3 frames): block-style prediction (quadratic fit of 8 frames,
  extrapolated linearly) has sd 0.9° at 0.09 s ahead, 1.8° at 0.16 s, 3.0° at 0.22 s: a longer lead costs precision.
  Longer fits are worse (lin 16 frames: 4.3° at 0.16 s), consistent with a non-uniform rotation rate. The measured
  spread is larger than the offline prediction error alone (D; the rest not identified).
- FMEAN within 1 % of the turn rate for 102/118 samples (max +2.7 %); G-b2 114/118, G-b 118/118 (worker2 session, M).

## G-c (21:14, lead 0.10, outputs ON) and G-c2 (22:13, lead 0.03, outputs ON)
- G-c: from 0.547 Hz the rotor reversed ~6 s after enable (~115 pulses), FMEAN < FMIN, outputs 0; FAIL (worker2, M).
- G-c2: 0.608, 0.750, 0.849, 0.927, 0.977, 0.995, 1.002 Hz on the first turns, then turns 7-237 mean 1.0018 Hz, sd 0.0010
  (0.9967-1.0056); no trips; PASS (worker2, M). The 0.72 Hz mode was crossed with no visible effect.
- Per-edge tracker angle vs map sector start (`edge_err.py`, clock checks +0.2 / +2.0 ms vs G-b2 extrapolated):
  G-c −1.2 / −0.1 / −2.0° (13-14 edges each, while braking), G-c2 −4.2 / −2.8 / −2.1° (164-229 edges), G-b2 ≈ +6°, G-b3 ≈ −3.4°.
  **This measure does not separate braking (G-c) from driving (G-c2): the tracker-angle push map is not a reliable predictor
  of torque sign here** (D). The earlier explanation (lead 0.10 = half a period wrong) is not supported by it; the working
  lead (0.03) is established only empirically. Why G-c braked is unexplained.
