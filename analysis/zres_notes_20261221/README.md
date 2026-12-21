# z resonance at 33.5 Hz: evidence collected for a notes page (2026-12-21)

Labels: M measured, D derived, A assumed. **Not reviewed; interpretations not approved.** Existing data only, no actuation.
Script: `zres_figs.py OUTDIR [SIDECAM_PSD]` (figures z1-z4; prints the numbers below). Side-cam PSD from
`../t0_fz_20261204/fz_sidecam.py OUT <gateC clips 0000-0001>` (still rotor, 12-04 00:08). Page text: `../notes_20261221/build_pages.py`.

## New observations (M)
- LES at rest, 12-04, FE GPS 1480468629-1480473266 (77 min, ends 60 s before the first spin_start), 60-s Welch: the 33.60 Hz line is
  622× / 488× / 351× the running median (241 bins) in PIT / YAW / SUM power. **Sidebands at ±0.62 Hz (32.97-32.98 and 34.22 Hz,
  14-21×) at rest**; the 12-16 survey lists sidebands only when rotating. Not explained.
- **Weak line at 12.85 Hz in YAW only, at rest (4.6×)**, not in PIT or SUM above 3×. Not identified; near the 12.77-12.93 Hz
  drag-peak series; one window checked only.
- Others above 3×: SUM mains 59.9 Hz (34×) and harmonics (≤ 10×).
- 5-min peak of the line at rest: 33.52-33.63 Hz.
- S2/S3 fits reproduce `../ctr_s2_20261217/README.md`. S3 per-level f0 (shape fixed from the joint fit): 33.606 ± 0.022 (1000),
  33.569 ± 0.006 (1750), 33.559 ± 0.004 (2500), 33.542 ± 0.010 (3250), 33.537 ± 0.004 (4000) Hz.

## Size checks (D, with A: m = 7 mg from the 7e-5 N weight, gap 0.37 mm design value, CTR disc r 0.58 mm, 0.0134 V/count on the DC path)
- k_z = m ω² = 0.31 N/m; thermal amplitude sqrt(kT/k) = 0.11 nm.
- Electrostatic softening, parallel plate, dk = −ε0 A V² / gap³: −1.8 mHz per (1000 counts)² (gap 0.34 mm: −2.3) vs measured
  −2.3 ± 0.4. Same sign and V² dependence; size within ~30 %, resting on the assumed inputs and a rough formula for a disc not much
  wider than the gap.
- Driven amplitude: F = C′ V_dc v = 3.9e-8 N (V_dc 4000, amp 800); Q F / k = 44 µm (Q 350); measured ~6 PIT counts ≈ 30 µm with the
  rough 5 µm/count (12-16 side cam).
- Diamagnetic levitation: ω_z² = g (B²)″ / (−(B²)′), independent of mass and susceptibility; 33.55 Hz needs L = g/ω² = 0.22 mm.
  Not checked against a field model of the magnet.
