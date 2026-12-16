# Pb-212 implantation: measurements so far (Dec 2026), for comparison with a field simulation

Raw entries, times and data paths: `LOG.md` (2026-12-11, 2026-12-14). Test plan:
`efficiency_plan.md`. Labels: **M** measured, **D** derived, **A** assumed.

## 1. Geometry (what a simulation needs)

| item | value | status |
|---|---|---|
| Pin | wire, end flush in a 1" (25.4 mm) Kapton disk on the lid | operator description; wire diameter, material and tip shape not recorded |
| Ground | aluminium surrounding the Kapton disk, same height (flush) | operator; inner radius taken as 12.7 mm (A) |
| Target | Kapton tape on top of the disk, **fully covering the wire tip** (12-14) | M; tape thickness and adhesive not recorded |
| Gap between tip and target surface | disk-flush tip + tape thickness | tape thickness needed |
| Chamber | dimensions, height above the disk, inlet/outlet positions | **not recorded**; needed |
| Line source -> chamber | volume, length | **not recorded** |
| Reference | Wang dissertation Fig. 3.12: pin flush in Delrin, grounded Al spacer, glass coverslip (~0.15 mm) over the pin, field-line simulation at -1 kV | literature |

## 2. Operating conditions

| | 2026-12-11 | 2026-12-14 |
|---|---|---|
| Source | old Rn-220 source, nominal 10 kBq (2023-01-01), ~2.4 kBq now (D) | 100 kBq (May 2024), **~40 kBq now** (D, operator) |
| Gas | Ar, 5.10 sccm indicated (M) | Ar, 5.114 +- 0.012 sccm (M) |
| Pressure | 21.2 +- 0.3 mbar (M) | 20.27 +- 0.15 mbar (M) |
| Bias | Trek 2220, 1 Hz square, 10 % at +1 kV / 90 % at -1 kV, 1 MOhm series (M settings) | same |
| Load | 20:45-21:38 UTC, **53 min** | 16:47-20:44 UTC, **237 min** |
| Discharge | none seen (operator) | none seen on current monitor (operator); see black spot below |

## 3. Counts (GM pancake, implanted side to the window)

| run | what | time after removal | gross cpm | notes |
|---|---|---|---|---|
| 12-11 | tape | "shortly after" | ~250 | background ~20 (M); geometry not recorded |
| 12-14 | whole tape (with tab) | +10 min | ~13,000 | M |
| 12-14 | 2 mm square over the wire | +15 min | ~10,500 | M |
| 12-14 | 2 mm square | +75 min | ~11,500 | M |
| 12-14 | 2 mm square | +2.0 h | ~11,500 | M; 11.6k predicted |
| 12-14 | 2 mm square | +41.3 h (12-16 ~09:00 EST) | ~850 | M; ~910 predicted (Pb-212 decay + 20 cpm bkg); implied T½ 10.35 h |

Black spot on the 12-14 tape at the wire tip, about tip-sized (M); cause not known
(discharge, tip material, deposit; see `efficiency_plan.md` G0).

## 4. Derived quantities

**Counting weight.** Rise +15 -> +75 min (ratio 1.095) fitted with Bateman ingrowth for a
237 min load: Bi-212 chain counts per decay / Pb-212 counts per decay = **3.6 (2.6-5.3)** (D).
Matches typical pancake efficiencies (A: Pb-212 beta ~15 %, Bi-212/Tl-208 beta 30-35 %,
6-9 MeV alpha ~20 %): 0.52 counts per Pb-212 decay at +15 min.

**Activity at removal (12-14)** (D; absolute scale ~2x from the assumed efficiencies):

| | Pb-212 | at saturation (/0.227) |
|---|---|---|
| whole tape | ~415 Bq | ~1.8 kBq |
| 2 mm square | ~340 Bq | ~1.5 kBq |

**Spatial concentration.** 2 mm square / whole tape = **~80 %** (D; ingrowth between counts
<= 2 %; GM response vs source size/position not corrected, likely biases this up slightly).
Wang's slit scan (Fig. 3.15b): ~1 mm wide peak with flipping, broader with DC.

**Collection efficiency.** ~1800 Pb-212 atoms/s collected (saturation activity) /
40,000 Rn-220 decays/s = **~4.5 %** (D; x2).

**vs 12-11.** Per minute of load, Bi-corrected: 12-14 is ~5-10x 12-11 for a ~17x stronger
source (D; 12-11 count geometry unrecorded).

**vs Wang (Fig. 3.16a, ~3800 cpm per 20 min at 1 kV).** Ours, Bi-corrected to a 20 min load
counted at once: ~480 cpm per 20 min (D).
- If he used this source at ~73-80 kBq: ~4x per kBq unexplained.
- If he used the 10 kBq source (~7-9 kBq then): ~35-45x per kBq, implying >100 % collection
  with our counting efficiency, so his counts per Bq must have been higher (later counting,
  counter). Needs his source, count timing and counter.

## 5. Loss budget (all A) and what a field simulation can test

| step | guess | simulation? |
|---|---|---|
| Rn-220 decays in the chamber before being pumped out (V/Q vs 80 s mean life; 5 sccm at 20 mbar = 4.2 cm^3/s) | 10-30 % | no (needs volumes; flow model) |
| Po-216 not recoiling into a wall (4-9 mm range) | 50-70 % | geometry only |
| Po-216 charged | 50-90 % | no |
| Field collection: fraction of chamber volume whose field lines end on the target, at 10 % positive duty | ~90 % in ideal electrostatics | **yes** |
| Fraction landing within 2 mm of the tip | measured ~80 % | **yes** |
| Pb-212 retained (half of Po-216 decays recoil out of the surface) | 50-100 % | partly (re-collection of recoils) |

Physics notes for the model (D):
- With the pin the only non-grounded electrode, every field line in the gas runs from a
  grounded surface to the pin/dielectric, so in clean electrostatics essentially all ions are
  collected; the ring mainly shapes where they land. Departures come from surface charge on
  the Kapton, gas flow, diffusion and the positive phase.
- Ion drift (Po+ in Ar at 20 mbar, mobility ~100 cm^2/Vs, A): ~1 ms per cm at 10-100 V/cm,
  so drift time is short against the 900 ms negative phase; gas flow velocity near
  inlet/outlet may compete in weak-field regions.
- Surface charge: ion-pair production from alphas (~1e4 pairs per decay in the gas, D)
  far exceeds the Po+ flux; positive charge on the Kapton repels further ions unless
  neutralised in the positive phase. Wang: pure DC negative loads ~15x less than 5-20 %
  positive.

What a simulation should output, to compare with the numbers above:
1. Fraction of the gas volume (weighted by where Rn decays, ideally) whose field lines end on
   the target, vs on the ring or walls.
2. Landing distribution on the target: fraction within 1 mm and 2 mm of the tip
   (compare 80 % in a 2 mm square).
3. Field at the tip and in gas gaps near it, against Paschen breakdown in Ar at 20 mbar
   (minimum ~140 V near 0.6 mm gaps, A), to judge the black spot.
4. Sensitivity to ring radius/height, tape thickness, tip recess.

## 6. Open inputs

Chamber dimensions and port positions; line volume; wire diameter and tip shape; tape
thickness; GM probe model (for calibration); Wang's source, count timing and counter;
cause of the black spot.
