# Pair scatter vs fit-window length, 0.47 Hz nights (W1, 2026-12-18)

Measured (script `window_scatter.py`, tracker data read in place). Not reviewed. Plot: `scatter_vs_window.png`; all numbers: `results.csv`.

Method: per-turn rate F(T), gamma = -slope of ln F vs T (µHz), over a window of length L (s) after field-off+5 s; full = field-off+5 s to coast end-2 s (~413 s). Pair dgamma = gamma(dir -1) - gamma(dir +1). Scatter = pooled sd of dgamma about laser-state means (dof n-2), error = bootstrap over pairs (1000, stratified by laser state). Method B: gamma + s*(0.485 - f_mean), s refitted per window set (gamma = a[+]+b[-]+s f_mean). All 104 coasts / 52 pairs (26 on, 26 off; no coast excluded) per night.

## Table (scatter in µHz; B = method B; effect = mean dgamma(on) - mean dgamma(off), method B)

| night | L (s) | place | f_mean (Hz) | n pairs | scatter raw | scatter B | laser effect B |
|---|---|---|---|---|---|---|---|
| 12-04/05 | full | full | 0.469 | 52 | 4.9 ± 0.5 | 2.6 ± 0.2 | 6.0 ± 0.7 |
| 12-04/05 | 60 | start | 0.491 | 52 | 7.2 ± 0.6 | 5.6 ± 0.6 | 4.6 ± 1.6 |
| 12-04/05 | 60 | middle | 0.469 | 52 | 6.4 ± 0.6 | 5.0 ± 0.4 | 7.5 ± 1.4 |
| 12-04/05 | 60 | end | 0.447 | 52 | 22.9 ± 10.6 | 20.1 ± 9.6 | 12.7 ± 5.6 |
| 12-04/05 | 120 | start | 0.487 | 52 | 6.0 ± 0.4 | 5.0 ± 0.4 | 5.8 ± 1.4 |
| 12-04/05 | 120 | middle | 0.469 | 52 | 5.3 ± 0.5 | 3.9 ± 0.4 | 6.8 ± 1.1 |
| 12-04/05 | 120 | end | 0.451 | 52 | 10.4 ± 3.0 | 7.5 ± 2.6 | 7.4 ± 2.1 |
| 12-04/05 | 190 | start | 0.483 | 52 | 5.4 ± 0.4 | 4.0 ± 0.3 | 5.8 ± 1.1 |
| 12-04/05 | 190 | middle | 0.469 | 52 | 5.0 ± 0.5 | 3.4 ± 0.3 | 6.3 ± 0.9 |
| 12-04/05 | 190 | end | 0.455 | 52 | 7.2 ± 1.3 | 4.6 ± 0.9 | 5.9 ± 1.3 |
| 12-04/05 | 250 | start | 0.479 | 52 | 5.0 ± 0.4 | 3.3 ± 0.3 | 6.0 ± 0.9 |
| 12-04/05 | 250 | middle | 0.469 | 52 | 4.8 ± 0.4 | 3.0 ± 0.3 | 6.0 ± 0.8 |
| 12-04/05 | 250 | end | 0.459 | 52 | 6.1 ± 0.8 | 3.7 ± 0.4 | 6.0 ± 1.0 |
| 12-04/05 | 300 | start | 0.476 | 52 | 4.7 ± 0.4 | 2.9 ± 0.2 | 6.0 ± 0.8 |
| 12-04/05 | 300 | middle | 0.469 | 52 | 4.7 ± 0.5 | 2.8 ± 0.2 | 5.9 ± 0.8 |
| 12-04/05 | 300 | end | 0.462 | 52 | 5.6 ± 0.6 | 3.2 ± 0.3 | 6.0 ± 0.9 |
| 12-06/07 | full | full | 0.470 | 52 | 5.0 ± 0.8 | 2.5 ± 0.2 | 5.3 ± 0.7 |
| 12-06/07 | 60 | start | 0.491 | 52 | 6.0 ± 0.5 | 5.2 ± 0.5 | 3.0 ± 1.4 |
| 12-06/07 | 60 | middle | 0.469 | 52 | 5.0 ± 0.4 | 4.2 ± 0.4 | 4.5 ± 1.2 |
| 12-06/07 | 60 | end | 0.447 | 52 | 7.0 ± 1.1 | 4.0 ± 0.4 | 7.4 ± 1.1 |
| 12-06/07 | 120 | start | 0.488 | 52 | 5.7 ± 0.6 | 4.5 ± 0.5 | 3.0 ± 1.3 |
| 12-06/07 | 120 | middle | 0.469 | 52 | 4.7 ± 0.7 | 3.1 ± 0.3 | 4.2 ± 0.9 |
| 12-06/07 | 120 | end | 0.451 | 52 | 6.4 ± 1.0 | 3.6 ± 0.3 | 6.5 ± 1.0 |
| 12-06/07 | 190 | start | 0.483 | 52 | 5.5 ± 0.6 | 3.9 ± 0.4 | 4.0 ± 1.1 |
| 12-06/07 | 190 | middle | 0.469 | 52 | 4.8 ± 0.8 | 2.7 ± 0.3 | 4.9 ± 0.7 |
| 12-06/07 | 190 | end | 0.456 | 52 | 6.2 ± 1.1 | 3.1 ± 0.3 | 7.1 ± 0.9 |
| 12-06/07 | 250 | start | 0.479 | 52 | 5.0 ± 0.6 | 3.2 ± 0.3 | 4.1 ± 0.9 |
| 12-06/07 | 250 | middle | 0.469 | 52 | 5.0 ± 0.7 | 2.6 ± 0.2 | 5.3 ± 0.7 |
| 12-06/07 | 250 | end | 0.459 | 52 | 5.6 ± 1.0 | 2.8 ± 0.3 | 6.5 ± 0.8 |
| 12-06/07 | 300 | start | 0.476 | 52 | 4.8 ± 0.6 | 2.8 ± 0.2 | 4.4 ± 0.8 |
| 12-06/07 | 300 | middle | 0.470 | 52 | 5.0 ± 0.7 | 2.6 ± 0.2 | 5.4 ± 0.7 |
| 12-06/07 | 300 | end | 0.463 | 52 | 5.3 ± 1.0 | 2.5 ± 0.2 | 6.0 ± 0.7 |

![scatter vs window](scatter_vs_window.png)

## Observations

- Scatter (method B) grows as L shrinks, roughly as a power law L^-p fitted over L = 60-300 s (log-log, weighted by bootstrap errors, 5 points per placement): middle placement p = 0.36 ± 0.07 (12-04/05) and 0.31 ± 0.06 (12-06/07); all placements pooled p = 0.38 ± 0.05 and 0.32 ± 0.04. The error is statistical only; the shape is not cleanly a power law (steeper at L = 60-120 s).
- Full coast: 2.6 ± 0.2 (12-04/05) and 2.5 ± 0.2 (12-06/07) µHz (method B); raw 4.9 and 5.0. At L = 190 s, method B: 12-04/05 start 4.0 ± 0.3, middle 3.4 ± 0.3, end 4.6 ± 0.9; 12-06/07 start 3.9 ± 0.4, middle 2.7 ± 0.3, end 3.1 ± 0.3. So 190 s is 1.1-1.8x the full-coast scatter depending on placement. Raw (uncorrected) at 190 s: 5.0-7.2 (12-04/05), 4.8-6.2 (12-06/07), i.e. 1.0-1.5x the full-coast raw value; the raw scatter is much flatter because it is dominated by the f_mean spread of the pairs, which the correction removes.
- Placement: middle is lowest or tied at every L >= 120 s on both nights. Start windows (f_mean ~0.48-0.49, fast part) are worse than middle at L <= 250 s on both nights. End windows (f_mean ~0.45-0.46) differ between nights: on 12-04/05 end is the worst (60 s: 20 ± 10, dominated by a few outlier coasts; 190 s: 4.6) while on 12-06/07 end at L >= 190 s is close to the full-coast value. Placement is confounded with f_mean (window mean rate), so it is not separated from speed here.
- Laser effect (method B) stays within about 3-8 µHz across windows with errors growing from ~0.7 (full) to ~1-1.5 (L <= 120 s); the windows are not independent of each other or of the full fit, so these are not independent confirmations.
- Torque units (scatter x f_mean, right panel of the plot): f_mean varies only 0.44-0.49 Hz here, so the picture is the same as the left panel.

## Checks

Ran: script end-to-end; 52 pairs per night in every row (none dropped for NaN); full-coast scatter is consistent with the notes.py 12-06 method B value in kind (not numerically cross-checked against notes.py output). Skipped: independent re-derivation, outlier inspection of individual coasts (12-04/05 end L=60 inflated), reviewer.
