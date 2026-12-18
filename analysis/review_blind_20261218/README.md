# Blind re-derivation of 12-18 results 1 and 3 (2026-12-18)

Two `reviewer` agents re-derived HANDOFF results 1 (drag peaks at 12.8 Hz / n) and 3 (33.5 Hz bounce vs pair Δγ) from raw
Dropbox data (tracker CSVs, `series.csv`, `laser.csv`, LES h5) with their own code, without reading the earlier analysis
folders, readouts, logs or helpers. **Blindness caveat:** both had the commit subjects "drag peaks at f = 12.8 Hz / n" and
"33.5 Hz bounce vs pair Δγ (12-04, r −0.63)" in context; both say so. All D; interpretations not approved.

- `r1_drag_peaks/REPORT.md`: γ(f) on the 12-17 free coast (tracker and LES), night 12-17/18 per-coast γ and pairs.
- `r3_bounce/REPORT.md`: 12-04/05 per-coast γ from the tracker, LES lines, correlations.
- Scripts and small CSVs kept; intermediate caches (`*.npz`, `*.pkl`) and PNGs were not. Script paths were repointed from the
  scratchpad to their own folder; of those only `r1_drag_peaks/rule.py` was re-run (exit 0, reproduces `free_features_groups.csv`).
  R3's `edges.csv` came from an inline SWSTAT-edge run that was not saved; `step2a_edges.py` finds the last drive pulse
  instead, which is not field-off. So R3 cannot be re-run end to end as saved.

## How they were checked (supervisor)
- R1: per-coast whole-coast γ joined to `night_gov1hz_20261217/coasts.csv`: 54 coasts, r = 0.995, R1 − earlier = −1.1 ± 0.55
  µHz (R1 starts the fit at field-off + 20 s, earlier + 5 s). Clean-band pair numbers recomputed from `night_pairs.csv`
  (match); leave-one-pair-out effect +2.25 to +2.94 µHz, +2.46 without c pair 9 (c-O17).
- R3: pair table joined to `bounce_vs_gamma_20261218/pairs1204.csv`: line amplitude difference r = 0.992 (slope 1.04);
  earlier Δγ residual vs R3 speed-regressed residual r = 0.93 (sd 2.61 vs 2.68 µHz), vs R3 raw residual r = 0.69.
- Earlier pipeline's own 15-turn local γ (`notes.py` method) re-run for the peak maxima at each n (table below).
- Not done: re-running either reviewer end to end.

## Result 1: drag peaks

| quantity | earlier | R1 (blind) | note |
|---|---|---|---|
| peaks present | n = 13–22 | free coast n = 14–19 clear, n = 20 marginal (3.5σ), none below 0.63 Hz; n = 13 in night coasts and LES-derived rate | earlier 15-turn maxima at n = 21, 22 are 1.05× the local median: no peak. **Earlier claim of n = 21–22 not supported** |
| main series n·f | 12.79–12.81 (12.80) | 12.771 ± 0.004 (rms 0.6 mHz) | smoothing: the earlier pipeline's maxima (n = 14–19) are 12.79–12.81 at 15 turns, 12.78–12.79 at 9, 12.76–12.78 at 5 (supervisor re-run). The 12.80 is the 15-turn value |
| second series | ~12.93 | 12.911 ± 0.003 (n = 14–19, high-f side) | agree within the same bias |
| free n = 16 | 12.93 (larger peak of pair) | main peak 0.8071 Hz (12.91) | agree: at n = 16 the second series is the larger |
| peak height | "up to 2–2.5×" | 2.5× (n = 14) to 3.6× (n = 15), 8-turn windows | earlier pipeline vs median ±0.03 Hz: 1.2–2.9× at 15 turns, up to 4.3× at 5 |
| night n = 14 / n = 13 | 0.912–0.914 / 0.985 Hz | 0.91246, sd 0.00042 (50 coasts) / 0.98270, sd 0.00047 (51 coasts) | n = 13 is 0.983, not 0.985. Supervisor from `night_peaks_per_coast.csv`: 0.91246 sd 0.42 mHz (50), 0.98264 sd 0.61 mHz (53 within ±4 mHz) |
| locked to speed? | assumed | d f_peak / d f_start = −0.004 ± 0.013 (time-locked would be 1); both directions same f | new |
| LES cross-check | — | all 7 free-coast groups in the LES-derived rate (corr 0.995–0.997) | not a tracker artefact |
| 12.8 Hz line in LES | none; ≤1.3× bump 12.95–13.0 | none in 12.4–13.3 Hz (> ~0.06 counts rms would show); harmonics near 12.755 / 12.895 at 0.81–1.15× | agree |
| quiet-band γ | 210 ± 10 µHz (0.93–0.975) | 210.0 µHz (0.935–0.975) | agree |
| whole-coast scatter, c-O17 out | 4.03 µHz, 13/12 pairs | 4.33 µHz (c pair 9 dropped, 13/12) | agree within window difference |
| whole-coast, c-O17 kept | −0.28 ± 2.78, scatter 7.09 | +0.16 ± 2.78, scatter 7.09 | agree |
| quiet-band laser effect | +2.5 ± 0.9 µHz, scatter 2.3 (scratch script) | 0.935–0.975: +2.63 ± 0.87, scatter 2.21 µHz = 2.12e-6 Hz/s at 0.955 Hz; 0.935–0.965: +2.87 ± 1.02; median-based +1.7 to +2.3; c-O17 **kept** | agree. But c-O17's early dip is out of R1's fit only because 8-turn smoothing lifts it above 0.975 Hz; with every in-band turn (`notes.py`) +1.86 ± 1.09, with the last-pass rule +2.68 ± 0.88 (c-O17 γ 207.1 vs R1 207.2) |
| whole-coast γ vs start f | not mentioned ("no speed correction") | r = −0.52, slope −345 ± 80 µHz/Hz; clean windows show none | supervisor: vs f at field-off + 20 s, earlier γ (c-O17, c-O20 out, 53) r = −0.47; R1 γ with c-O17 in (54) r = −0.27, clean-B r = −0.05. New: whole-coast 1 Hz numbers are not speed-corrected |
| skip means 222/226/233 µHz | — | not re-derived | — |

## Result 3: 33.5 Hz bounce vs pair Δγ (12-04/05)

| quantity | earlier | R3 (blind) | note |
|---|---|---|---|
| line | 33.56–33.81 Hz, PIT 1.5–7.2 counts (median 4.9) | 33.53–33.76 Hz (mean 33.61), PIT 1.2–7.0 (mean 4.4); sidebands ±1, ±2 f_rot; 67.2 Hz | agree |
| Δγ vs line difference | r = −0.63 (p 6e-7) | **−0.30 raw** (not significant over 24 tests, family-wise p 0.14); −0.61 after regressing out pair speed difference | **earlier Δγ is method B (speed-corrected); that is not stated in the write-up** |
| pair speed difference | not discussed | r = −0.83 with raw Δγ, 68 % of pair variance | the dominant term |
| halves / laser states | −0.71, −0.49 / −0.65, −0.65 | −0.73, −0.45 / −0.66, −0.61 (speed-regressed) | agree |
| scatter budget | 2.61 → 2.05 µHz | 4.77 raw → 2.71 (speed) → 2.16 (speed + line), in-sample | agree once the speed step is shown |
| laser effect | 5.96 → 6.04 | 5.91 → 5.87 | agree |
| line vs speed difference | −0.01 | −0.05 | agree |
| line amplitude vs line frequency | −0.56 | −0.59 | agree |
| earlier Δγ vs speed difference | — | r = −0.20 (supervisor, from the joined tables) | method B may leave a little speed dependence; not tested |
