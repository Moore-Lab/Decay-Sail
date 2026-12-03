# Coast length and early-coast checks (2026-11-30)

Questions (Molly, after the PI meeting): does scatter change with coast length, and does the spin-up / field-off
cause extra torque or scatter at the start of each coast? Data: Dropbox run folders (11-17 to 11-28). Labels: M measured,
D derived. Interpretations not approved.

| script | what | status |
|---|---|---|
| `truncation_fixed_f.py` → `truncation_fixed_f.csv` | keep the first T s of each coast, quadratic in ln f, gamma at a **fixed frequency** (0.485 / 0.465 Hz); scatter vs T | use this |
| `early_residuals.py` → `early_residuals.csv`, `plots/early_residuals.png` | gamma in 30 s windows minus each night's gamma-vs-speed curve, vs time since field off; first-60 s residual vs spin-up duration | use this |
| `early_coast.py` → `early_coast.csv` | gamma in 60 s windows vs time (no speed correction); run list used by the others | superseded by `early_residuals.py` |
| `readout_fixed_f.py RUN_DIR REPO_DIR [OUT_CSV]` → `coasts_<run>.csv` | per coast: linear ln f fit over the whole coast moved to 0.485 Hz with the night's dγ/df (method B), 10-block jackknife, t_mid; laser effect from the pair spread | use this |
| `handover_correlates.py RUN_DIR COASTS_CSV [TEMPS_CSV]` | per-coast γ residual (minus dir×laser means and quadratic drift) vs temperature, handover angle, position, tracking, start speed, PD | use this; 11-30 hill values unusable (tilt_log short-coast row shift) |
| `night_figure.py COASTS_CSV TEMPS_CSV\|- 'TITLE' OUT_PNG` | four-panel night figure (as `../nd2_compare_20261130/nd2_compare.py`) from a per-coast table: γ per coast, pair Δγ by laser state, pair residuals + rolling sd, air T per coast; prints effect, Hodges–Lehmann, scatter by half and clock hour | use this; figures `plots/night_11-30_180s.png`, `plots/night_11-28_420s_methodB.png` |
| `window_readout.py`, `scatter_vs_eval_time.py` (+ csv) | gamma at a **fixed time** after field off | **misleading**: start speeds differ by sd ~0.008 Hz, so a fixed time mixes in d gamma/df; kept to show why |

Results (D, 2026-11-30):
- No spin-up after-effect seen on the fast-spin-up nights (11-22/24/27/28): residual sd in the first 30-60 s 4.4-5.3 uHz vs
  3.9-6.5 later; direction-dependent offset within ±1.5 uHz in every window; first-60 s residual vs spin-up duration
  |rho| <= 0.31.
- Truncation at 0.485 Hz: scatter 180 s 3.5-4.5, 240 s 2.8-3.9, 300 s 2.5-3.7, 420 s 2.5-3.1 uHz; no gain from 300 to 420 s
  (T^-1.5 predicted -40 %). Subsets of 36-46 pairs (coasts that start below 0.485 Hz dropped).
- The logged 11-24 scatter 4.73 at 0.465 Hz reads gamma at the end of 300 s tuned coasts; at 0.485 Hz it is 3.2.
- Start-speed mismatch within a pair vs dgamma (standard readout, tilt_log): r +0.12 / +0.04 / +0.01 (11-24/27/28).

Coast-length runs (D, 2026-12-01; method B at 0.485 Hz):
- 11-30 nd2_alt_180 (180 s): laser +5.34 ± 0.77 uHz, scatter 4.07 (112 pairs, 56 on / 56 off); 11-28 nd2_alt_420 (420 s): +6.24 ± 0.62, scatter 2.24.
- Error: per-coast jackknife ~0.8 uHz vs per-coast offsets ~2.7 uHz, so the laser-effect error is taken from the pair spread.
- 11-30 per-coast residual vs temperature (`coast_temps_2026-11-30_nd2_alt_180.csv`, from worker2), handover angle, position,
  tracking, start speed, PD: no consistent correlation. The per-coast offsets are unexplained; z / tilt next (`../zmotion_20261201/`).

## 11-30 nd2_alt_180: 180 s coasts (notes, 2026-12-02; D unless marked, interpretations not approved)

Run: 224 coasts (112 pairs, 56 laser on / 56 off, alternating order), 14.0 h from 11-30 ~13:00 to 12-01 ~03:00.
Readout: method B at 0.485 Hz (`coasts_2026-11-30_nd2_alt_180.csv`), not tilt_log (short-coast row shift).
Temperature: per-coast TSP01B means from worker2 (`coast_temps_2026-11-30_nd2_alt_180.csv`); the Dropbox log stops 11-30 10:42.
Figure: `plots/night_11-30_180s.png`; 11-28 with the same readout for comparison: `plots/night_11-28_420s_methodB.png`.

| | 11-30, 180 s | 11-28, 420 s (same readout) |
|---|---|---|
| laser effect (on − off) | +5.34 ± 0.77 µHz | +6.24 ± 0.62 |
| Hodges–Lehmann | +4.74 ± 0.80 | +6.09 ± 0.61 |
| Δγ laser off / on (sd) | −4.84 (3.80) / +0.50 (4.32) | −4.88 (1.94) / +1.36 (2.51) |
| pair scatter | 4.07 | 2.24 |
| per-coast jackknife (median) | 0.78 | 1.39 |
| error × √hours | 2.9 µHz√h | 2.3 µHz√h |
| air T per coast | 24.31 °C, p-p 0.25, sd 0.06 | 24.01 °C, p-p 0.46, sd 0.09 (`coast_temps_2026-11-28_nd2_alt_420.csv`, from the Dropbox TSP01B log) |

- Laser effect agrees with the expected +5.3 ± 0.5 (ND1 scaled) and with 11-28 (difference −0.9 ± 1.0).
- Scatter 4.07 is what 180 s coasts give on other nights: 11-28 cut to its first 180 s gives 3.69 (truncation table, 36 pairs) and
  the 180 s range over 11-22 to 11-28 is 3.5-4.5. So the extra scatter on 11-30 is explained by the short coasts (D); per hour of
  running, 420 s coasts are ~25 % more precise (2.3 vs 2.9 µHz√h).
- Within-coast noise (jackknife 0.8 µHz) is far below the pair scatter: the per-coast offsets dominate, as on the other nights.
- γ drifts down ~8 µHz over the night (≈265 → 257 µHz, all four types together, top panel); pair Δγ cancels it.
- Time of day: residual rms 7.6 µHz in the first hour (13 h, 7 pairs), 2.4-5.4 µHz afterwards; first half 4.55 vs second half 3.44.
  Same-type coasts ~20 min apart already differ by 2.9 µHz, rising to 4.9 at 12 h apart (`coast_structure.py`).
- Temperature: air T rose 0.2 °C over the night; pair residual vs T(−) − T(+) r = +0.02 (n = 112): no sign that the scatter follows
  temperature at this level. 11-28 (same readout): r = +0.30 (n = 52, p ≈ 0.03 single test; nd2_compare's readout gave +0.16).
  Opposite sign to the 11-18 result (r −0.76, −12 µHz/K, reviewed), when the air swung ~1 K; on 11-28/30 the per-coast air T moves
  ≤ 0.2 °C.

## 12-01/02 nd2_alt_900_night: 900 s coasts at night (2026-12-02; D, interpretations not approved)

Run 12-01 21:03 to 12-02 08:39, 20 pairs (10 on / 10 off), 37 of 40 coasts on target (O03, O07, O15 off target: same-direction
dir −1 spin-ups at the 300 s limit). `readout_curve.py` (60 s windows, night-wide quadratic γ(f), γ at 0.485 Hz) on the Dropbox run
folder; all 20 pairs unless marked. Day run 12-01 (`nd2_alt_900`, pair 17 dropped, O39/O40 cut, O41 removed) with the same readout.

| | night 900 s | day 900 s (12-01) | 11-28 420 s |
|---|---|---|---|
| whole coast: laser effect | +8.17 ± 1.41 µHz (without pairs 2, 4, 8: +8.27 ± 1.56) | +0.24 ± 2.05 | +6.24 ± 0.64 |
| whole coast: pair scatter | 3.15 | 4.41 | 2.30 |
| first 420 s | +6.78 ± 1.52, scatter 3.39 | −3.85 ± 2.75, 5.99 | |
| first 180 s | +5.14 ± 2.19, scatter 4.89 | −3.00 ± 5.63, 12.25 | +6.00 ± 0.81, 2.90 |
| 60 s window residual sd (from the γ(f) curve) | 5.16 | 11.94 | 2.65 |
| error × √hours | 4.8 µHz√h | | 2.3 µHz√h |

- Thirds of the night coasts: +7.80 ± 2.09, +6.91 ± 1.99, +8.07 ± 3.09; per-coast residual sd 3.58, 4.28, 5.49 (noisier at low speed);
  correlation of per-coast residuals between thirds r = +0.17, +0.31, +0.09: the offset is not set for the whole coast.
- Within-coast jitter (30 s windows, second difference, first 175 s), median by hour: night 3.6-8.0 µHz, day 2.6-11.5; overall
  night 5.6 vs weekday daytime 6.3. Short-time jitter is about the same day and night; the day run differs in the slower
  (minutes-scale) departures of γ from the curve within a coast (window residual 11.9 vs 5.2 µHz).
- Run session's standard readout (band 0.44-0.49 Hz, 17 pairs): +9.87 ± 1.95, scatter 3.88; pair 10 +12.9 µHz stands out.
