# Pb-212 implantation efficiency: plan (draft for the operator to edit)

Status 2026-12-14: draft, not approved. Results go in `LOG.md`; this file holds the plan only.

## Where we are

- 2026-12-14 load (LOG.md): 237 min, +-1 kV, 1 Hz, 10 % positive, 20.3 mbar, 5.1 sccm Ar,
  ~40 kBq source. ~415 Bq Pb-212 on the tape (~2x, assumed GM efficiencies), ~80 % within a
  2 mm square over the wire. Collection ~4.5 % of Rn-220 decays (D).
- ~8x below Wang per 20 min; ~2x of that from source decay since his data (operator). ~4x unexplained.
- Black spot on the tape at the wire tip, cause unknown.

## Loss budget to test (all factors assumed)

| step | guess | test |
|---|---|---|
| Rn-220 decays in the chamber before being pumped out (residence V/Q vs 80 s mean life) | 10-30 % | G1 volumes, G2 flow |
| Po-216 not recoiling into a wall | 50-70 % | G2 pressure (later) |
| Po-216 charged | 50-90 % | not directly |
| field collection (10 % positive) | ~90 % | G4 duty (later) |
| Pb-212 stays in the tape after Po-216 decays there | 50-100 % | not directly |
| discharge at the tip | ? | G3 |

## Common protocol for every load

Same tape type, same wire position, same 2 mm cut. Note removal time; count the 2 mm square
(implanted side to the pancake, same position) at +15 min and +75 min; background first.
Compare loads as cpm at +75 min per minute of load, corrected with the Bateman fit
(Bi-chain/Pb weight 3.6, LOG 12-14). Loads of 30-60 min (thousands of cpm at 40 kBq, D).
Repeat one condition at least once to see run-to-run scatter before believing a <1.5x difference.

## Gates (pass criteria written before running)

**G0 Black spot.** Inspect the 12-14 tape (which side; pinhole against light; surface film vs
crater) and the wire tip (clean vs pitted). Then one load with flow but no HV, same time.
Pass: we can say whether the spot needs HV. No pass/fail on efficiency.

**G1 Volumes (no lab time).** Operator gives chamber volume and source-to-chamber line volume.
I compute the fraction of Rn-220 decaying in the chamber vs flow and pressure.
Pass: a predicted gain (or not) from lower flow, written here before G2.

**G2 Flow.** Two loads, equal length, 5 and ~2 sccm, pressure held near 20 mbar by the needle valve.
Pass criterion: if residence time dominates, 2 sccm gives >= the G1 prediction (expected up to ~2x).
If not, residence is not the limit.

**G3 Voltage.** Loads at 500, 750, 1000 V (same flow and time), with current monitor noted.
Pass criterion: loading rises ~linearly to 1 kV (Wang's Fig. 3.16a) -> breakdown not limiting.
Saturates or falls at 1 kV -> discharge suspected; look for spot dependence on voltage.

**G4 (later, only if G2/G3 leave a gap)** duty cycle 10 vs 20 %; pressure 20 vs 30 mbar;
in-chamber radon monitor (photodiode alpha detector as in Wang Fig. 3.13) to split
"radon not in chamber" from "ions not collected".

## Needed from the operator

1. Edits to this plan (order, criteria, what to drop).
2. Chamber volume and source-to-chamber line volume (G1).
3. G0 inspection results.
