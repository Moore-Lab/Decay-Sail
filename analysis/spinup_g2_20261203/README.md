# Spinning up the rotor as it is after the 12-01 knock (2026-12-03, gates A-B)

Question (Molly, 12-03): drive torque fell ~3.6x at 1600 counts after the 12-01 17:33 knock (reviewer,
`../spinup_g1_20261111/review_20261203/report.md`); can we spin it up as it is now? Labels: M measured, D derived, A assumed.
Interpretations not approved. Hypothesis (A, not approved; Molly agreed to this wording 12-03): something at or around the knock
changed the rotor's charge; nobody changed it deliberately (Molly and the student had not touched the charge state). Gates A-B approved by Molly 12-03 (analysis only); level cap 3200.

| script | what |
|---|---|
| `pushmap_g2.py` | gate A: g2 push map from the 12-03 G1 re-measure (time-resolved fit on the reviewer's weak-form code), shifts on a grid, V vs V^2 by 5-fold CV -> `pushmap_g2.json` |
| `trap_postknock.py O05 O06 O11 O30 O35 O21` (`TRAP_M=4` or `12`; rename output to `trap_postknock_M4.json` / `_M12.json`) | full-circle trap from post-knock free coasts (12-01 night, `nd2_alt_900_night`) |
| `trap_check.py` | trap harmonics in first vs last third of a coast; coast trap vs the swing trap of the 12-03 pulses |
| `sim_g2.py calib 0.4,0.6,...` / `sim_g2.py predict 0.7` (`TRAP=trap_postknock_M4.json`) | gate B: live governor on the post-knock plant; calib = push scale k vs the 12-01 night spin-ups, predict = levels 1600 / 3200 |

`sim_g2.py` imports `brake_offsets.py` of branch alt-order from `$ALT_LAB_UTILS` (default: session scratchpad). Regenerate:
`mkdir -p DIR && git show origin/alt-order:lab_utils/brake_offsets.py > DIR/brake_offsets.py && git show origin/alt-order:lab_utils/voltage_steps.py > DIR/voltage_steps.py`.

## Gate A: push map now (D)
- 50 pulses (25 at 1600), rotor at 123-195 deg during pulses. Best shifts B -15.0, C +15.0 deg (g1: -15.4 / +13.8).
- Held-out pulses (5-fold CV): map removes 87-91 % of the residual variance; null (fake pulses) rms F 0.005 vs map 0.257 rad/s^2.
- Level law: CV 0.900 with (level/1600)^2, 0.831 with level/1600: **V^2 preferred** (reviewer, independently: ratio 4.2).
- Shape vs g1 (per electrode, over 45 deg): correlation +0.83 (A), +0.88 (B), +0.95 (C). Dominated by m = 16 (c16 -0.35 rad/s^2 at 1600).
  **The old map's shape is still roughly right; the torque is weaker.** Pass criteria met.

- Phase: g2 matches g1 best when shifted +0.9 to +2.0 deg (correlation 0.975 for all three electrodes): a small common angle offset (D).

## Trap after the knock (D)
- M = 24 (old method) gives +-50 rad/s^2 with minimum at 332 deg: not physical. Harmonics m >= 2 shrink ~2x from the first to the last
  third of a coast while w^2 changes only 1.35x (`trap_check.py`): not a fixed trap, cause not identified (tracking ripple suspected, A).
- M = 4: minimum 152.5 deg (measured rest 152-159, M), barrier 5.3 rad^2/s^2; agrees best with the swing trap at 128-190 deg (corr +0.66,
  rms difference 1.0 vs 1.3 rad/s^2). M = 12: minimum 145 deg, corr +0.42. **Trap shape uncertain: both M 4 and M 12 simulated.**

## Gate B: simulation (D; plant at 3200 extrapolated by V^2, A)
Plant push = g2 map x k x (level/1600)^2. Times from field on to 3 turns within 5 % of 0.5 Hz (300 s limit). Starts: free coast at
0.39 Hz against d ('rev') or along d ('same', as after a 900 s coast), or rest.

**Calibration** (`sim_g2.py calib`, g1, c-assumed 0.030, 1600; 8 runs per cell) vs live 12-01 night after the knock (M, same settings):

| median s | live | sim k 0.6 (M4 / M12) | sim k 0.8 (M4 / M12) |
|---|---|---|---|
| rev +1 | 91 (68-112) | 140 / 124 | 97 / 73 |
| same +1 | 74 (45-93) | 75 / 84 | 54 / 71 |
| rev -1 | 152 (104-293) | 128 / 174 | 115 / 108 |
| same -1 | **200 (72-308), 3/10 at the limit** | 83 / 85, no fails | 72 / 69 |

+1 is reproduced at k ~ 0.6-0.8 (Phase C before the knock: 0.5-0.8). **-1 same-direction is not reproduced at any k (0.4-1.3)**: live it
is the slowest case, in the sim among the fastest. Something specific to -1 is missing from the sim (unexplained). The +-1.5 deg map
offset above is in the sim (plant g2, controller g1) and does not produce it.

**Prediction** (`sim_g2.py predict 0.7`, 6 runs per cell; median, p90 s):

| g1, c-assumed 0.030 | rev -1 / +1 | same -1 / +1 | rest -1 / +1 | fails |
|---|---|---|---|---|
| 3200, trap M4 | 39, 42 / 36, 44 | 31, 50 / 19, 22 | 68, 98 / 58, 79 | 0 / 36 |
| 3200, trap M12 | 32, 46 / 35, 49 | 22, 23 / 18, 27 | 83, 99 / 72, 85 | 0 / 36 |

- At 3200: g2 instead of g1 gives no gain; c-assumed 0.0 adds tail failures in the sim (1-2 of 36). The sim has no -1 effect, so it
  cannot judge c-assumed 0.0 for -1 (live 12-03: 0.0 took -1 from stalled to 55 s, n = 1). Peak 30 s mean 0.50 Hz: no overshoot.
- Pre-knock live reversals (Phase C, R1-R7): 67-86 s. Approved criterion was net rate per pushed second; worker2's definition of that rate
  was not reproduced here, so time is compared instead.

**Outcome (D):** for +1 the sim is validated and predicts ~35-45 s reversals at 3200 (g1, c-assumed 0.030), faster than before the knock.
For -1 the sim is not validated; the case for -1 at 3200 rests on the measured V^2 scaling (4x torque) only. Not tested: torque at 3200,
the 4x stronger V^2 pull on the rotor (height, orbit centre), spikes at output enable. Gate C (bench, Molly's go) tests -1 first.

## Gate C: live at level 3200 (12-04, worker2, Molly's typed go per try; M unless marked)
Data: worker2 `~/spinup/2026-12-04/gate_c/` (run_log.txt, one folder per try); side-camera heights from the side-cam session
(`loop_20261204_gateC*`). Pass (Molly 12-03): on target within 300 s, orbit centre change <= 0.1 px, height change <= 1 um.

| try | start | c-assumed | result |
|---|---|---|---|
| 1 | -1 from rest | 0.030 | 61 s |
| 2 | -1 same dir from 0.43 Hz | 0.030 | 199 s, two slowdowns, near-reversal; height -1.0 to -1.4 um (see note) |
| 2b | -1 same dir | 0.0 | 18 s; height +0.15 +- 0.18 um |
| 3pre | -1 from rest | 0.0 | 61 s |
| 3 | +1 reversal from -0.43 Hz | 0.0 | reversed in 35 s, then stalled at 0.29-0.35 Hz (300 s) |
| 4a | +1 from rest | 0.030 | 53 s |
| 4b | +1 same dir from 0.43 Hz | 0.030 | 18 s; height +0.26 +- 0.4 um (two-window mean, matched speed) |
| re-spin | +1 same dir from 0.37 Hz | 0.030 | 21 s |
| 5 | -1 reversal from +0.45 Hz | 0.0 | accelerated +1 to 0.53 Hz, never reversed |
| re-spin | +1 same dir from 0.38 Hz | by motion | 22 s |
| 6 | -1 reversal from +0.45 Hz | by motion 0.030,0.0 | **41 s**, reversed in 12 s |
| 7 | +1 reversal from -0.45 Hz | by motion 0.030,0.0 | **68 s**, reversed in 18 s |

- Orbit centre 0.08-0.11 px from baseline in all tries; baseline is the post-knock position (dx -0.55 px off the pin). 0.11 px
  accepted by Molly (12-04) as within the fixed fit offset (~0.09 px in every coast).
- **Pattern (D):** the lead that works follows the sign of the rotor's velocity at that moment: moving + needs 0.030, moving - needs
  0.0. Every try above fits. Implemented as `--c-assumed-by-motion POS,NEG` (alt-order bdda0a7 on worker2, committed on Molly's OK,
  not pushed). Possible cause (A): ~0.015 s latency plus a ~2.5 deg fixed angle error (cf. the +0.9 to 2.0 deg g2 map shift and the
  0.55 px orbit-centre offset); not established. The sim with a 1.5 deg offset did not reproduce it.
- Side-camera note (side-cam session, M): w0 - w1 tracks time since filming start / reference drift, not speed; only the
  two-window mean is compared against 1 um. Try 2's height shift is to be re-read on that basis.
- **Outcome:** gate C passed for all start types an alternating run uses, at 3200 with `--c-assumed-by-motion 0.030,0.0`.

## The 12-01 17:33:51 knock in the overhead tracker (M/D; `knock_tracker.py`)
Free coast O40 (drive off since 17:20:39): +0.40 Hz before; 1-2 s of poor tracking (NCC 0.4-0.7); then **-0.68 Hz**, with a
lateral wobble (blob-radius sd ~5 px) decaying over ~30 s. A free rotor cannot reverse itself: an external torque impulse acted,
leaving ~3x the spin energy (D). Side camera at the same moment (`../zmotion_20261201/README.md`): the camera moved ~2 px sideways,
rotor height vs the screw <= ~3 um. Interpretation (A, not approved): a jolt made the rotor touch something; friction reversed the
spin and the contact drained the charge. Explainer for Molly: `charge_explainer.html` (drive law V vs V^2, drop at 800 vs 1600).
