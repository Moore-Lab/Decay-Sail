# Coast length and early-coast checks (2026-11-30)

Questions (Molly, after the PI meeting): does scatter change with coast length, and does the spin-up / field-off
cause extra torque or scatter at the start of each coast? Data: Dropbox run folders (11-17 to 11-28). Labels: M measured,
D derived. Interpretations not approved.

| script | what | status |
|---|---|---|
| `truncation_fixed_f.py` → `truncation_fixed_f.csv` | keep the first T s of each coast, quadratic in ln f, gamma at a **fixed frequency** (0.485 / 0.465 Hz); scatter vs T | use this |
| `early_residuals.py` → `early_residuals.csv`, `plots/early_residuals.png` | gamma in 30 s windows minus each night's gamma-vs-speed curve, vs time since field off; first-60 s residual vs spin-up duration | use this |
| `early_coast.py` → `early_coast.csv` | gamma in 60 s windows vs time (no speed correction); run list used by the others | superseded by `early_residuals.py` |
| `window_readout.py`, `scatter_vs_eval_time.py` (+ csv) | gamma at a **fixed time** after field off | **misleading**: start speeds differ by sd ~0.008 Hz, so a fixed time mixes in d gamma/df; kept to show why |

Results (D, 2026-11-30):
- No spin-up after-effect seen on the fast-spin-up nights (11-22/24/27/28): residual sd in the first 30-60 s 4.4-5.3 uHz vs
  3.9-6.5 later; direction-dependent offset within ±1.5 uHz in every window; first-60 s residual vs spin-up duration
  |rho| <= 0.31.
- Truncation at 0.485 Hz: scatter 180 s 3.5-4.5, 240 s 2.8-3.9, 300 s 2.5-3.7, 420 s 2.5-3.1 uHz; no gain from 300 to 420 s
  (T^-1.5 predicted -40 %). Subsets of 36-46 pairs (coasts that start below 0.485 Hz dropped).
- The logged 11-24 scatter 4.73 at 0.465 Hz reads gamma at the end of 300 s tuned coasts; at 0.485 Hz it is 3.2.
- Start-speed mismatch within a pair vs dgamma (standard readout, tilt_log): r +0.12 / +0.04 / +0.01 (11-24/27/28).
