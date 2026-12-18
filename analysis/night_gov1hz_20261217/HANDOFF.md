# HANDOFF — 1 Hz governor night and follow-ups (written 2026-12-18 ~16:00 EST)

Read this, then the three READMEs below. Labels M/D/A as in CLAUDE.md. Nothing here is reviewed or approved.

## State
- Night 12-17/18 done: `coast_series.py` (branch `cgov` 5d68abf, pushed), governor to 1 Hz, 420 s coasts, laser off,on,on,off.
  Series b (27 coasts, false watchdog stop 04:05 from a 24 s tracker write stall under memory pressure) + resume c (28 coasts).
  Data on Dropbox `spinup/2026-12-17/laser/night_gov1hz{,_b,_c}`; LES/PD fetched for the 12-17 free coast (`coast_1hz/fe/`) and
  b O01-O04 (`night_gov1hz_b/fe/`).
- Hardware at rest, all outputs off. worker2 session (bridge "Nd2_alt_900 laser coast run") holds a prepared go set (upload 2 cited
  stator_detent videos, then delete 8 hash-verified old videos, 31 GB); waits for Molly's typed go there. worker2 62 GB free.
- Committed on main (not pushed): 44f1149 and the follow-up commit with this file (notes, `../bounce_vs_gamma_20261218/`,
  `../mode128_20261218/`, `../coast_1hz_20261217/`, `long_coast.py --fmax`). Ask Molly before pushing.

## Results (D)
1. **Drag peaks at f = 12.80 Hz / n** (n = 13-22; second smaller peak at ~12.93/n). Local γ up to 2.5× at each; fade below
   ~0.62 Hz. 1 Hz coasts cross n = 13 (0.985) and 14 (0.914) → that sets the 1 Hz scatter (pair 4.0 µHz = 3.8e-6 Hz/s vs 1.21e-6
   at 0.47 Hz). Quiet band 0.93-0.975 Hz only: laser effect +2.5 ± 0.9 µHz (expected 2.7), pair scatter 2.3 µHz = 2.2e-6 Hz/s
   (still ~1.8× worse than 0.47 Hz). Script `scratchpad band.py` logic not yet in the repo (fit ln f only where 0.93 < f < 0.975).
2. **12.8 Hz not seen in LES** during the free coast (no fixed line; harmonics passing 12.8 don't grow; ≤1.3× bump at 12.95-13.0).
   Open: rotor motion LES misses vs external ~12.8 Hz disturbance (local γ dips before several peaks). Molly doesn't know of a
   ~12.8 Hz (768 rpm) source.
3. **33.5 Hz bounce vs pair noise (12-04, only night with LES light):** pair Δγ residual vs bounce difference (−)−(+): r = −0.63;
   robust across halves/laser states; regressing out: scatter 2.61 → 2.05 µHz. Cause/direction unknown.
4. Laser: PD only monitors laser power (never sees the rotor). Where the beam hits the sail is not checked directly; effect size
   agrees with earlier nights within ±35 % (1 Hz) / ±10 % (0.47 Hz nights). Molly may look at the spot on camera.

## Corrections made this session (don't repeat)
- 2.1 Hz is a derived guess (33.5/16), not a measured resonance; if the bounce is driven like the 12.8 series, risk speeds are 33.5/n.
- PD is not a rotor sensor; PD wander is laser power / beam on the PD, not rotation aliasing.

## Next (proposed, Molly to choose)
- Reviewer re-check of result 3 before it goes to the PI; repeat on 11-27/11-28 (needs an LES fetch).
- Free coast from ~1.5 Hz (live, Molly's go on worker2) to map n = 9-13 bands and watch for 33.5/n effects; stay ≤ 1.5 Hz first.
- Quiet-band coasting plan (e.g. govern to ~0.972 Hz, use 0.93-0.97) vs staying at 0.47 Hz.
- Regenerate notes: `python3 analysis/night_gov1hz_20261217/notes.py analysis/night_gov1hz_20261217/notes_20261218.html`
  (needs `../bounce_vs_gamma_20261218/pairs1204.csv`; ~1 min).
