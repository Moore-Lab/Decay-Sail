# CTR (V1) z-resonance runs S1 and S2, 2026-12-17

Data: Dropbox `spinup/2026-12-17/ctr_s1/`, `ctr_s2/` (fe h5, run + schedule csv, console, 5 s FE reads, ctr_excess tables).
Runs by the worker2 session on Molly's typed go; analysis rerun on the Mac (Claude).

## S1 (10:55-11:22 EST): 33.95-34.10 Hz, amp 200, V_dc 1200/4000 interleaved, 4 repeats
- ctr_excess pooled: PIT 1.8σ / 4.4σ, YAW 1.4σ / 3.9σ (V_dc 1200 / 4000). Pass mark (≥ 5σ) not met.
- Drove 0.45 Hz above the line: today's free line (M, Lorentz fit to welch PSD, `linefit.py`) is 33.545 ± 0.005 Hz
  before and 33.547 after, FWHM 0.15-0.16 Hz.
- Free line per V_dc (D, `shift.py`, 4 quarters): 4000 minus 1200 = −0.028 ± 0.005 Hz.
- Static shift per V_dc step 1200 → 4000 (D, paired segment means): PIT −5.9 ± 1.2 counts, SUM +0.095 ± 0.006.
- V1 output (`v1plot.py`, `v1_s1_20261217.png`): V1_OUT_DQ = OFFSET + 200.64-count sine to 1e-4 counts after each ramp.
  The flagged 5 s caget mismatches are read timing (166/167 within ±400). SW2R 9984 = 1792 + 8192 appears only 0-2 s after
  an OFFSET step (offset-ramping bit).

## S2 (13:02-13:40 EST): 33.40-33.80 Hz step 0.05, amp 800, V_dc 1200/4000 interleaved, 3 repeats up/down
- ctr_excess pooled: PIT 2.8σ / **6.0σ**, YAW 3.0σ / **6.0σ**, SUM 2.9σ / 6.0σ. Pass mark met at V_dc 4000 (Z is capped
  at N = 6 per cell, so 6σ is a floor). Tables: `s2_LES_*_IN1_DQ.txt`.
- Driven oscillator fit (`resfit.py`, `resplot.py`, `s2_resonance_20261217.png`), PIT:
  V_dc 4000 f0 33.528 ± 0.007 Hz, Q 350 ± 49, peak 0.0075 counts per V1 count, χ² 8.7/14;
  V_dc 1200 f0 33.575 ± 0.022 Hz, Q 331 ± 142, peak 0.0022, χ² 6.4/14. YAW and SUM agree.
- Peak ratio 1200/4000 = 0.29 (YAW 0.26), same phase: consistent with force ∝ V_dc and an effective rotor potential near
  0 V (within ~±2 V). A polarisation force scales the same way, so this is not yet a charge measurement.
- Peak driven motion at V_dc 4000 ≈ 6 PIT counts (amp 800). µm: not calibrated (≈ 5 µm/count from the 12-16 side cam, rough).
- Safety: no auto-stop (max watcher reading 6.78, limit 10); readback OFFSET 0, SW2R 768.

## S3 (14:21-14:57 EST): V_dc ladder 1000/1750/2500/3250/4000, 33.50-33.70 Hz, amp 800, 2 repeats up/down
- Output on 1481590970-1481592496. No auto-stop (max 5.08); readback OFFSET 0, SW2R 768. Data Dropbox `ctr_s3/`.
- ctr_excess (N 4 per cell): PIT 1.2/2.8/2.7/3.0/3.7σ, YAW 1.3/2.8/2.6/2.9/3.7σ (1000 ... 4000). Tables `s3_LES_*_IN1_DQ.txt`.
- Joint fit over all levels (`ladderfit.py`: amplitude ∝ (V_dc − V_r), f0 = f00 + b·V_dc², shared Q and phase), PIT / YAW:
  V_r = −81 ± 241 / −275 ± 249 counts (≈ −1.1 ± 3.2 / −3.7 ± 3.3 V at 0.0134 V/count, assumed for the DC path);
  b = −2.3 ± 0.4 / −2.4 ± 0.4 mHz per (1000 counts)²; f00 33.573 / 33.575 Hz; Q 274 ± 17 / 266 ± 15; χ² 31.8/44, 39.5/44.
- Per-level amplitude / V_dc is flat within errors (PIT 6.3-8.0e-6): the force is linear in V_dc and extrapolates to zero
  near 0 V. V_r is limited by the extrapolation from 1000-4000 counts (the amplifier is positive-only).
- Same fit on S2 (2 levels): V_r = −89 ± 299 (PIT), −246 ± 302 (YAW).

## LES DC step with V_dc: rotor, not pickup (12-17 evening)
- Outputs-off tests 10:35 and 10:45 (V1 output switch off, OFFSET stepped 1200/4000/1200): SUM step 4000 − mean(1200)
  −0.012 and +0.000, against +0.095 ± 0.006 with the output on (S1, per-pair sd 0.036). PIT too noisy with one pair each
  (−9.7, −5.1; S1 −5.9 ± 1.2). Data Dropbox `ctr_offtest/`. V1_OUT_DQ shows the offset with the switch off: it is taken
  before the output switch.
- Step-triggered average of low-passed (< 5 Hz) LES over S1's 63 V_dc steps (`s1_step_average.png`): level shift
  PIT −5.4 / +6.5, SUM +0.09 / −0.11 (up / down), plus a ~0.72 Hz oscillation (PIT ~6, SUM ~0.1 counts) that is still
  ringing at the next step 15 s later (Q ≳ 30). Pickup would not ring at a rotor frequency.
- Reading (not established): the steady pull acts mostly through the soft 0.72 Hz sideways/tilt mode (~2000× softer
  than z), which the LES sees like z.
