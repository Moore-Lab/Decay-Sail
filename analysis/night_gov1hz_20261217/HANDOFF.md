# HANDOFF — 1 Hz governor night and follow-ups (written 2026-12-18 ~16:00 EST)

Read this, then the three READMEs below. Labels M/D/A as in CLAUDE.md. Nothing here is reviewed or approved.

## State
- Night 12-17/18 done: `coast_series.py` (branch `cgov` 5d68abf, pushed), governor to 1 Hz, 420 s coasts, laser off,on,on,off.
  Series b (27 coasts, false watchdog stop 04:05 from a 24 s tracker write stall under memory pressure) + resume c (28 coasts).
  Data on Dropbox `spinup/2026-12-17/laser/night_gov1hz{,_b,_c}`; LES/PD fetched for the 12-17 free coast (`coast_1hz/fe/`); 12-18
  16:34 worker2 fetched LES + OUTS V1-V4 OUT_DQ/SWSTAT + PD + LASER for all of b (FE 1481623500-1481640200, incl. series a) and c
  (FE 1481650000-1481667000), and LES for 11-27 and 11-28 (into each run's `fe/`; `fetch_log_les_20261218.txt`). Not analysed yet.
- Hardware at rest, all outputs off. worker2 session (bridge "Nd2_alt_900 laser coast run") holds a prepared go set (upload 2 cited
  stator_detent videos, then delete 8 hash-verified old videos, 31 GB); waits for Molly's typed go there. worker2 60 GB free.
- Pushed to origin/main through 48e7262 (12-18 review). Later edits to these notes: see `git log`.

## Results (D; 1 and 3 re-derived independently 12-18, `../review_blind_20261218/README.md`)
1. **Drag peaks at f ≈ 12.77 Hz / n** (free coast n = 14-19, n = 20 marginal, none at n ≥ 21; second series ~12.91/n). Local γ up
   to 2.9× (15-turn) / 4.3× (5-turn). 1 Hz coasts cross n = 13 (0.983) and 14 (0.912); fits avoiding them cut the pair scatter 2-3×.
   **Headline (Molly 12-18): between the peaks, last pass through 0.935-0.975 Hz: laser effect +2.68 ± 0.88 µHz** (expected 2.7), pair
   scatter 2.25 µHz = 2.1e-6 Hz/s (1.8× 0.47 Hz). Computed in `notes.py` (BANDS). Last-pass rule keeps c-O17's early dip out
   (every in-band turn: +1.86 ± 1.09); chosen for lowest scatter after seeing c-O17.
2. **12.8 Hz not seen in LES** during the free coast (no fixed line; harmonics passing 12.8 don't grow; ≤1.3× bump at 12.95-13.0).
   Open: rotor motion LES misses vs external ~12.8 Hz disturbance (local γ dips before several peaks). Molly doesn't know of a
   ~12.8 Hz (768 rpm) source.
3. **33.5 Hz bounce vs pair noise (12-04, only night with LES light):** on speed-corrected (method B) Δγ, r = −0.63; raw r = −0.30
   (pair speed difference r = −0.83 dominates). Budget 4.77 raw → 2.7 speed → 2.1-2.2 µHz speed + bounce. Cause/direction unknown.
4. Laser: PD only monitors laser power (never sees the rotor). Where the beam hits the sail is not checked directly; effect size
   agrees with earlier nights within ±35 % (1 Hz) / ±10 % (0.47 Hz nights). Molly may look at the spot on camera.

## Corrections made this session (don't repeat)
- 2.1 Hz is a derived guess (33.5/16), not a measured resonance; if the bounce is driven like the 12.8 series, risk speeds are 33.5/n.
- PD is not a rotor sensor; PD wander is laser power / beam on the PD, not rotation aliasing.

## Next (proposed, Molly to choose)
- Result 3 re-checked 12-18; repeat on 11-27/11-28 (needs an LES fetch).
- Free coast from ~1.5 Hz (live, Molly's go on worker2) to map n = 9-13 bands and watch for 33.5/n effects; stay ≤ 1.5 Hz first.
- Quiet-band coasting plan (e.g. govern to ~0.972 Hz, use 0.93-0.97) vs staying at 0.47 Hz.
- Regenerate notes: `python3 analysis/night_gov1hz_20261217/notes.py analysis/night_gov1hz_20261217/notes_20261218.html`
  (needs `../bounce_vs_gamma_20261218/pairs1204.csv`; ~1 min).
