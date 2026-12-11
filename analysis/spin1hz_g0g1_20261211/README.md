# G0/G1: can an in-model (C) push-map governor reach and hold 1 Hz? (simulation, 2026-12-11)

Plan: `y1rds_model_change_commutation.md`, revision 2026-12-11 (gates G0, G1). Mac only, no hardware. All results are
**D (simulation)**, **not reviewed**, interpretations **not approved**.

## Setup
- **Plant:** `../spinup_g2_20261203/sim_g2.py` (post-knock trap M4 or M12, g2 push map scaled ×k×(level/1600)², per-electrode
  ×(1 + 0.1 N), damping 3.5e-4 /s). Level 3200 is extrapolated by V² (A).
- **Cells:** 12 per setting = 2 directions × 3 plants (trap M4 k 0.7; M12 k 0.5; M4 k 1.0) × 2 seeds.
- **Start:** free coast along d at 0.5 Hz. Pump-up from rest is not simulated; it works live with the current governor.
- **Governor:** the C-block version. Each 2 ms step it computes the mean rate over the last turn of the estimated angle
  (crossing interpolated), then picks the electrode with the most push along d (or against the motion to brake) at the
  estimated angle. 'prop': push ∝ rate error, full level at 12 % error ('bang' = on/off with a ±0.5 % deadband).
- **Pass (written before running):** 1 Hz reached (3 turns within 1 %) by 300 s, then every turn of the next 300 s
  within ±1 %, true angle, turn-timed; gate pass at ≥ 8/12.
- **Script:** `sim_cgov.py g0|g1`, `timing_scan.py`. Outputs: `g0_summary.txt`, `g1_summary.txt`, `g0g1_timing_summary.txt`,
  `*_cells.json`.

## Results
- **With a perfect angle:**
  - 0.5 → 1 Hz in 7–9 s.
  - Every turn within ±0.07 % for 300 s, 12/12.
  - Peak 390–420°/s, so the live w-cap of 500°/s is not hit.
- **Gain matters.** At full push for 2 % error, the per-turn rate alternates 0.969 / 1.034 Hz: overcorrection on a one-turn-late
  measurement. 6 %, 12 % and 25 % all pass with a perfect angle. The on/off governor fails the ±1 % hold (1/12).
- **G0, random angle error** (50 ms correlated, no lag): 3° rms passes 12/12. 6° rms reaches 1 Hz but fails ±1 %
  (89 % of turns within 1 %). 12° fails.
- **G0, uncompensated lag** (perfect angle, delayed): 4, 8, 12 ms pass 12/12; **16 ms fails 0/12** (does not reach 1 Hz);
  25–100 ms fail. At 1 Hz, 12 ms ≈ 4° of rotor, or ~70° of the push map's dominant m = 16 term (22.5° period).
- **G1, the real angle paths** (50 fps tracker, 0.3° noise, quadratic over 8 frames, 25 ms processing):

| route | timing | passed | angle error rms / p95 |
|---|---|---|---|
| EPICS 8/s, block predicts with trap + own-push model | exact, or 0–30 ms random latency (frame timestamped) | 12/12, 12/12 | 1.2–1.3° / 2.5–2.7° |
| same | frame timestamp off ±5 or ±10 ms | 12/12 each | |
| same | timestamp off ±20 ms | 0/12 | |
| EPICS 8/s, quadratic prediction only | exact / jitter | 12/12, 12/12 | 2.3–2.7° / 4.9–5.6° |
| LabJack → ADC 50/s | exact / jitter | 12/12, 12/12 | 0.5–0.7° / 1.0–1.3° |
| any route | timestamp off ±20 ms | 0/12 | |

## What this says (interpretation, not approved)
- With the decision made in the model every cycle, **8 updates/s over EPICS is enough in this model**. The update rate
  stops being the limit.
- **The limit becomes timing calibration.** The block must know how old the angle is to within ~±10 ms (about ±4° at
  1 Hz). Random latency is fine as long as each frame carries its timestamp; a constant unknown offset is not. A faster
  angle path (LabJack) does not remove this.
- **Related live evidence:** the current governor already needed a direction-dependent lead (`--c-assumed-by-motion
  0.030,0.0`, 12-04). That is a 30 ms difference, larger than this budget, so the lead must be calibrated per direction,
  e.g. a live lead scan (acceleration vs lead), as in the F2 plan.
- **Also inside the budget:** the push-map phase. g2 vs g1 differ by 0.9–2° (`../spinup_g2_20261203/README.md`), which is
  3–6 ms at 1 Hz. Not scanned separately.

## Not modelled
- Real tracker failures: dropped frames, ncc dips at 320–330°.
- worker2 stalls longer than 30 ms.
- Learning the clock offset (assumed known to the tfbias value); the FE clock gains 1.23 ms/s, so it must be tracked
  continuously, as `commutate.c` does.
- Knocks and the rotor's charge changes.
- Trap shape at 1 Hz (the trap is measured at ≤ 0.5 Hz).
- Drag rising with speed.
- The pump-up from rest and the handover from the current governor.
