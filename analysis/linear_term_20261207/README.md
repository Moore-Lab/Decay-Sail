# Exponential vs constant-torque spindown in the current coasts (2026-12-07)

Question (Molly, 12-07): the Sep/Oct runs looked exponential when spun fast and exponential + linear when slow; is there a
linear (constant-torque) term now, and could it be the per-coast scatter? Labels M/D/A. **Not reviewed; interpretations not approved.**
Model: df/dt = −a f − b, so γ = −d ln f/dt = a + b/f. Pure exponential: γ flat in f. Pure constant torque: −df/dt = γ f flat in f,
dγ/df = −γ/f.

| script | what |
|---|---|
| `identifiability.py` | synthetic: can one coast separate a from b? |
| `gamma_vs_f.py RUN_DIR REPO_DIR` | γ in 60 s windows; slope dγ/df across coasts (per start type × dir), within coasts (coast means removed), jointly with time since field-off; γ and γ·f in speed bins |

Data: Dropbox `spinup/<date>/laser/<run>/` tracker CSVs (full size confirmed after download), turns as `readout_fixed_f.py`.

## Results
- **Per coast, a and b cannot be separated (D, synthetic):** a 420 s coast spans 0.50 → 0.45 Hz; with white turn noise matched to
  the 1.5 µHz jackknife, b/f at 0.485 Hz comes out ± ~100 µHz (900 s: ± ~45), corr(a, b) = −1.00. The per-coast scatter is
  2.7 µHz, so "is the scatter in a or in b" is not answerable coast by coast. Night averages are fine.
- **γ rises at lower speed, robustly (M/D):**

| night | within-coast dγ/df (µHz/Hz) | across coasts | joint s_f; time term | −γ/f (pure const. torque) |
|---|---|---|---|---|
| 11-28 420 s | −368 ± 11 | −419 ± 27 | −413 ± 24; −0.35 ± 0.20 µHz/min | −559 |
| 12-04 L3200 420 s | −387 ± 14 | −344 ± 52 | −324 ± 55; +0.47 ± 0.42 | −546 |
| 12-06 L3200 420 s | −373 ± 13 | −413 ± 61 | −385 ± 53; −0.09 ± 0.40 | −551 |
| 12-01 900 s (f 0.37-0.44) | −719 ± 27 | −925 ± 76 | −927 ± 77; −1.54 ± 0.54 | −601 at 0.485, −728 at 0.40 |

  Within-coast and across-coast slopes agree and hold in every start type × dir subgroup (11-28: −394 to −461), so the slope is
  not a selection effect of spin-up type. A time-since-field-off term is small on the 420 s nights (f and t correlate −0.85 to −0.90
  within windows; separation comes from the f_start spread). Errors: bootstrap over coasts.
- **Deceleration −df/dt = γ f by speed bin (M; pooled windows):**
  900 s night 123.6, 122.2, 121.7, 123.1 (×1e-6 Hz/s) at 0.36-0.39, 0.39-0.42, 0.42-0.45, 0.45-0.48 Hz: **flat, a constant
  torque within ~1 %.** 420 s nights 0.42-0.45 / 0.45-0.48 / 0.48-0.52 Hz: 11-28 126.0, 127.6, 129.8; 12-06 123.8, 125.1, 127.1:
  a small speed-proportional part, ~20-30 % of γ at 0.485 Hz (D: d(γf)/df ≈ 45-60 µHz).
- So (D): the spindown at 0.4-0.5 Hz is **mostly a constant drag torque (~70-100 %)**, exponential only ~0-30 %. What makes a
  speed-independent drag is not known.

## 11-21 long laser-started coast (pre-knock, before the 11-23 tilt tuning, imaging beam on; `long_coast.py`, M/D)
`python3 long_coast.py <Dropbox>/2026-11-21/laser/damping_1300/tracker/blob_live_gps1479326928.csv 1795296090.18 1795297545.8 1 ../..`
(laser off 16:21:25 + 5 s to the final brake − 2 s; 643 turns, 0.603 → 0.253 Hz; 60 s windows, 2-3 per bin, so errors are rough).

| f (Hz) | 0.57-0.60 | 0.54-0.57 | 0.51-0.54 | 0.48-0.51 | 0.45-0.48 | 0.42-0.45 | 0.39-0.42 | 0.36-0.39 | 0.33-0.36 | 0.27-0.30 |
|---|---|---|---|---|---|---|---|---|---|---|
| γ (µHz) | 388 | 405 | 411 | 419 | 451 | 491 | 529 | 611 | 753 | 1485 |
| −df/dt (1e-6 Hz/s) | 227 | 223 | 215 | 209 | 210 | 214 | 217 | 230 | 256 | 419 |

- Deceleration has a minimum near 0.48 Hz: it rises above (a speed-proportional part, +8 % by 0.6 Hz) and rises steeply below
  ~0.4 Hz toward capture (+20 % at 0.35, ×2 near 0.28). Drag that day was ~1.6× the coast nights' (γ 419 vs ~265 µHz at 0.485 Hz;
  the tilt was tuned 11-23), so 11-21 is not a baseline for the charge question.
- The post-knock, tuned-tilt 900 s night is flat from 0.36 to 0.48 Hz (above): no low-speed rise down to 0.36 Hz there.

## 12-07 long coasts, post-knock, tuned tilt, imaging beam on (worker2 drive session's numbers, M; tracker data not yet uploaded)
- `hs060`: electrostatic spin-up level 3200 `--spin-to 0.6` stopped on duration at 0.537 Hz (pushes only below `--w-push-max`
  140°/s = 0.389 Hz; drive on 1-4 % of frames above 0.52 Hz). Free coast 12:05:50-12:42 (37.2 min), 0.537 → capture at ~0.19 Hz
  (turning → full swing within 10 s). 5-min decel 0.0080, 0.0076, 0.0076, 0.0076, 0.0082, 0.0100 Hz/min from 0.52 down to 0.27 Hz.
- `optical075`: spin-up to 0.49 Hz (46 s), laser 1300 counts, ND2 out, PD 1784-1842 (11-21: 1740-1786), 12:58:55-13:25:44.
  Rate rose linearly 0.51 → 0.657 Hz at +0.0085 Hz/min, then **levelled within ~2 min at 0.6689 Hz (per-turn sd 0.0006;
  LES 1.333 Hz line = 0.667 Hz)**; laser off by the plateau rule. Free coast 54.0 min to capture at 14:19:47 (~0.16-0.19 Hz).
  Decel 1-min bins after laser-off: 0.0091, 0.0089, 0.0093, 0.0085, 0.0086 Hz/min (0.66-0.62 Hz); 5-min bins 0.0086 (0.646 Hz),
  0.0082 (0.603), 0.0079 (0.562), 0.0076 (0.522), 0.0074 (0.484), 0.0073 (0.447), 0.0075 (0.410), 0.0077 (0.373), 0.0088 (0.334).
- (D) Decel minimum ~0.0073 Hz/min at 0.42-0.46 Hz; +20 % by 0.65 Hz (speed-proportional part); steep rise below ~0.35 Hz.
  Same shape as 11-21 at ~60 % of its level. **Drag did not jump at the plateau** (0.0091 Hz/min right after laser-off, on the
  smooth curve; a drag-balance plateau would need ~0.017). The net push fell by about half at 0.669 Hz with PD constant:
  unexplained. Not a camera-frame lock as far as the tracker resolves (0.6689 vs 75 frames/turn = 0.6667 Hz).

## Not established
- Whether the per-coast scatter scales with speed in torque units (900 s thirds: γ residual sd 3.6 / 4.3 / 5.5 µHz; ×f ≈ 1.7 / 1.8 /
  2.1, not jackknife-corrected, no error on the ratio: not distinguishable yet).
- The Sep/Oct fast (0.75 Hz) exponential fit: not found in the repo (Molly to point to it). 09-08 electrostatic spindown favoured
  linear (`logs/2026-q3.md`).
- Laser effect and recoil are constant torques too: in γ they shrink as 1/f, like a constant-torque noise would.

### 12-07 coasts from the tracker (Mac, 2026-12-08; M/D, not reviewed, interpretation not approved)

Uploaded data: Dropbox `spinup/2026-12-07/long_coast/{hs060,optical075}`, blob_live CSVs, read with
`long_coast.py` (60 s windows, linear ln f; bins now span 0.15–0.70 Hz). Coasts: hs060 field-off → capture;
optical075 laser-off → capture.

| f bin (Hz) | hs060 decel (1e-6 Hz/s) | optical075 decel | optical075 γ (µHz) |
|---|---|---|---|
| 0.24–0.27 | 240 ± 18 | 238 ± 24 | 939 |
| 0.30–0.33 | 150 ± 3 | 144 ± 2 | 459 |
| 0.36–0.39 | 128.1 ± 1.6 | 124.4 ± 0.8 | 330 |
| 0.42–0.45 | 126.3 ± 0.7 | 121.2 ± 0.8 | 278 |
| 0.48–0.51 | 131.4 ± 0.5 | 125.9 ± 1.0 | 254 |
| 0.54–0.57 | — | 133.7 ± 0.3 | 240 |
| 0.60–0.63 | — | 139.9 ± 1.0 | 227 |
| 0.63–0.66 | — | 149.6 ± 0.6 | 232 |

(D) Deceleration minimum at 0.42–0.45 Hz in both coasts; hs060 runs ~4 % above optical075 at the same f
(1.5 h earlier). Above the minimum the deceleration rises ~+24 % to 0.65 Hz; below 0.36 Hz it rises steeply.
A straight line decel = a f + b over f ≥ 0.40 does not describe the shape (fits disagree between coasts:
b = 96 ± 5 vs 72 ± 3; residuals show curvature), so no a/b split is quoted.

**Plateau (optical075, laser on at 1300).** Turn by turn the spin-up is a steady ramp, +0.0102 Hz/min at
0.50 Hz easing to +0.0074 Hz/min at 0.66 Hz, then stops within ~1 min (t ≈ 20.5–21.5 min after field-off) at
**0.66890 ± 0.00002 Hz** (per-turn sd 0.00025, 194 turns; ramp sd about trend 0.00013, so no change in jitter).
That is 74.75 camera frames per turn, 0.0022 Hz off 75 frames (0.66667 Hz): not a frame lock. PD by phase
1816 → 1809 (sd ~11) with no step at the lock. Net push before lock ≈ 123e-6 Hz/s; drag at 0.66 Hz after
laser-off ≈ 150e-6 Hz/s, so the laser push dropped from ~275 to ~150 (×1e-6 Hz/s), about 45 %, abruptly at a
fixed speed. Unexplained. A synchronous lock or a speed-dependent resonance absorbing power are both
candidates; neither is tested (LES PIT/YAW amplitude and side-cam through the lock would tell).
