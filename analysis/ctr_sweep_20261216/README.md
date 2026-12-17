# ctr_sweep 2026-12-16: z resonance and rotor-potential probe (stepped sine on V1)

> **Superseded 12-16 by `REVIEW.md`:** G1 is not a detection (the peak is the free line; compare `free_amp` at the peak frequency, not the off-line floor), G2 is not measured. Read REVIEW.md first.

## Question
Does a drive on the centre electrode V1 (40 counts AC on V_dc 1200 then 4000, 32->35->32 Hz, 0.05 Hz steps, 15 s) show the
z resonance (G1), and does the response flip phase between the two V_dc blocks (G2: V_r between 1200 and 4000)?

## Data
Dropbox .../data/spinup/2026-12-16/ctr_sweep/ : fe/*.h5 (1024 Hz, FE GPS 1481509556-1481513857, no gaps), schedule CSV (244
segments), run log. output_on 1481509856, output_off 1481513557 (from the coordinator). Signal LES_PIT (also YAW, SUM).
Code: decay_sail_wt_ctr/lab_utils/charge_control/ctr_lockin.py (branch ctr-probe, uncommitted). Scripts here: g0*.py (timing),
g1.py (all channels), g2_sens.py (timing sensitivity), g0_plot.py. Outputs: lockin_{PIT,YAW,SUM}.csv/.png, edge_alignment.png.

## Method
Demodulate signal and V1_OUT_DQ at each segment frequency (Hann window, 12 s after 3 s settle), tf = sig/ref. Fit each leg
(block, direction) with A/(f0^2-f^2+i f f0/Q) + complex constant, weights from the 300 s no-drive baselines before output_on
and after output_off plus off-bin noise, inflated where 3-segment coherence is low. Blocks compared at each leg's fitted peak;
errors from the fit covariance (Monte Carlo). Pass marks fixed in advance (brief).

## G0 timing: PASS (M)
- V1_OUT_DQ AC on, gap start, gap end, AC off all within +0.05 s of the schedule (4 edges, scatter <0.1 s). ref_amp median
  40.1 counts (all segments). V2, V3, V4 OUT_DQ identically 0 (min = max = 0). Output_off V_dc ramp ends ~1481513556.
- LES vs OUT_DQ offset: the AC edges are NOT visible in PIT (significance ~1, response small at 32 Hz). The V_dc ramps are
  visible in LES_SUM: half-level of SUM relative to V1_OUT_DQ: -0.03 s (gap ramp), -0.35 s (output_off ramp); step/noise 25-30.
  Applied: LES - OUT_DQ = -0.19 s (uncertainty ~0.3 s; the ramp is 2 s long, SUM response lag unknown). PIT/YAW ramps are
  swamped by the slow drift, so PIT timing is assumed equal to SUM (A). The 3.3-4.2 s offset of STATUS is NOT seen here.
  Figure: edge_alignment.png.

## G1 resonance: PASS on the pass marks, with caveats (M)
LES_PIT, 4 legs, resonance peak at 34.1-34.3 Hz, not the 33.6 Hz free line (M; visible in lockin_PIT.png):
| leg | f0 (Hz) | Q | peak |tf| (PIT counts per V1 count) | peak / baseline free-line amp |
|---|---|---|---|---|
| 1200 down | 34.090 +- 0.015 | 500 (bound) | 0.0205 +- 0.0073 | 7.7 |
| 1200 up | 34.311 +- 0.036 | 190 (+-38%) | 0.0109 +- 0.0027 | 4.1 |
| 4000 down | 34.163 +- 0.018 | 436 (+-47%) | 0.0175 +- 0.0081 | 6.5 |
| 4000 up | 34.172 +- 0.015 | 500 (bound) | 0.0211 +- 0.0086 | 7.9 |
Baseline free-line amplitude in PIT at these frequencies is 0.108 counts rms (0.0027 per V1 count). Pass: >=5x in 3 of 4 legs
(7.7, 6.5, 7.9; the 1200 up leg is 4.1); up/down f0 differ by 0.22 Hz (1200) and 0.01 Hz (4000), both < 0.3.
Caveats: the formal f0 errors understate the leg-to-leg scatter (0.22 Hz); Q is at the 500 bound in two legs and unconstrained
(quote f0 and phase, not Q); the peak amplitude errors are 25-45%. YAW is a poorer fit (f0 32.0-34.3, scatter; not used). SUM
shows no usable peak (peak/baseline 1.7-6, amplitude ~2e-4, Q at bound).
2f (M): max |sig| at 2f over the 61 bins per leg is 0.14-0.20 counts in PIT, vs baseline free-line rms 0.086 and off-bin rms
0.083 (ratio 1.7-2.4, as expected for the maximum of ~60 noise bins); no 2f feature. Upper limit ~0.2 counts per 40-count drive
(<0.005 per V1 count), against the fundamental ~0.02 per V1 count.

## G2 charge: FAIL / unresolved (M, D)
PIT phase(V_dc 4000) - phase(V_dc 1200) at the fitted peaks, delta = -0.19 s:
up -133 +- 26 deg, down -96 +- 25 deg. Neither is within 180+-30 nor 0+-30, and up and down differ by 37 deg (not a robust
flip). Implied V_r 2155 +- 272 (up), 2712 +- 337 (down) counts if a flip is assumed: not quoted as a result. YAW: +168 +- 29 /
+99 +- 40; SUM: -51 +- 32 / +49 +- 22 (SUM peak not significant).
Timing sensitivity (g2_sens.py, PIT, up/down phase difference): delta -0.5 s: -166/-179; -0.19 s: -133/-96; +0.1 s: -111/-6;
+3.7 s (STATUS value): +119/+161. The result moves by 80+ deg over the plausible 0.3 s timing range, because each leg
has a different f0 and the fit does not constrain the phase slope. At delta = -0.5 s both legs would read ~180 deg, at +0.1 s the
down leg reads ~0 deg: the data cannot decide until the LES-OUT_DQ offset is known to ~0.1 s. Not tuned further (pass marks
fixed). Skipped: a joint fit with delay as a nuisance parameter; a direct LES vs OUT_DQ timestamp check on the front end.

## Checks done / skipped
Done: edge timing, ref amplitude, V2-V4 zero, 4-leg fits in 3 channels, 2f, timing sensitivity, plots inspected (PIT, YAW).
Skipped: independent re-check; relation to the earlier z-line survey; a fit with Q shared between legs.
