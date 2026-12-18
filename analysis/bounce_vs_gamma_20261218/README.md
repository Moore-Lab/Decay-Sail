# Does the 33.5 Hz bounce track the γ noise? (12-04/05 night, 0.47 Hz)

Labels: M measured, D derived. **Not reviewed; interpretations not approved.**

Data (M): Dropbox `spinup/2026-12-04/laser/nd2_alt_420_L3200_cbm/` (`fe/` LES PIT/YAW/SUM, PD at 1024 Hz; per-coast γ from
`readout/nd2_alt_420_L3200_cbm_full.csv`, method B). 12-06/07 has no LES light (imaging beam off), so 12-04 only.
Script: `bounce.py RUN_DIR READOUT_CSV OUT_CSV` (per coast, field-off + 10 s to coast end − 5 s: Welch PSD, 1/16 Hz bins;
33.5 Hz line = power in 33.0-34.2 Hz above the 30-37 Hz median, as rms counts; same for 12.0-13.6 Hz). Output `b1204.csv`,
pair table `pairs1204.csv`.

## Result (D)
- The 33.5 Hz line is in every coast: LES PIT 1.5-7.2 counts rms (median 4.9), YAW similar, SUM ~0.1; peak 33.56-33.81 Hz.
  (The PD column in the tables is laser power, not a rotor sensor; ignore it.) No clear 12.8 Hz line at 0.47 Hz (band power ~0.3 counts, noise level).
- **Δγ here is method B (speed-corrected to 0.485 Hz).** Without that correction the pair scatter is 4.77 µHz, dominated by the
  pair speed difference (r = −0.83), and the bounce gives r = −0.30, not significant over 24 lines × channels (independent
  re-derivation, `../review_blind_20261218/README.md`).
- **Pair Δγ residual (method B, laser-state mean removed) vs bounce difference amp(−) − amp(+): Pearson r = −0.63 (p 6e-7, 52 pairs);**
  the same in PIT, YAW and SUM (−0.61, −0.62), in both halves of the night (−0.71, −0.49) and in both laser states (−0.65, −0.65).
  The coast with the larger bounce has the smaller γ.
- Slope −2.1 µHz per count. Regressing it out lowers the pair scatter from 2.61 to 2.05 µHz (variance −38 %; full budget 4.77 raw → 2.7 speed → 2.1-2.2
  speed + bounce, in-sample, one night); laser effect
  5.96 → 6.04 µHz (unchanged).
- Not a speed artefact: the bounce difference is uncorrelated with the pair's mean-speed difference (r −0.01). It does go with
  the bounce **frequency** difference within the pair (r −0.56): a bigger bounce comes with a lower line frequency.
- Per coast (not paired), the link is weak (ρ −0.20), because the slow night-long γ drift dominates there.

## Not established
Cause and direction: whether the bounce itself changes the drag, or both follow a third thing (rotor height, charge, or
something that sets f_z and the bounce). Whether it holds on other nights (needs LES light, e.g. 11-27/11-28 if fetched).
