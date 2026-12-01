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
- 11-30 nd2_alt_180 (180 s): laser +5.34 ± 0.77 uHz, scatter 4.07 (56 pairs); 11-28 nd2_alt_420 (420 s): +6.24 ± 0.62, scatter 2.24.
- Error: per-coast jackknife ~0.8 uHz vs per-coast offsets ~2.7 uHz, so the laser-effect error is taken from the pair spread.
- 11-30 per-coast residual vs temperature (`coast_temps_2026-11-30_nd2_alt_180.csv`, from worker2), handover angle, position,
  tracking, start speed, PD: no consistent correlation. The per-coast offsets are unexplained; z / tilt next (`../zmotion_20261201/`).
