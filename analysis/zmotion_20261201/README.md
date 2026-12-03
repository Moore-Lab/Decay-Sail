# Side-camera z motion (2026-12-01)

Question (Molly, 12-01): does rotor height (z) or tilt change from coast to coast, and does that explain the per-coast
γ offsets (2–3 µHz)? LES was off for these runs. Labels: M measured, D derived, A assumed. Interpretations not approved.

Setup: IDS side camera, no physical changes; AOI 388,312,200,100, exposure 0.757 ms, gain 0, ~425 fps
(`camera_utils/side_camera/side_cam.py --aoi`, branch side-camera). Measured edge: the R tab's top edge, AOI x 108–118.
Height is compared at a fixed rotor angle (Basler tracker on host_time) and within one direction (camera timing offset).

| script | what |
|---|---|
| `g3_correlate.py GAMMA_CSV SERIES_CSV Z_LOOP_LOG [--screw CSV] [--sdmax 3] [--tmax HOST]` | G3: per-coast w0, w1 heights and w0 − w1 vs per-coast γ residual within direction × laser state; odd/even-clip reliability |
| `edge_fit.py` | per-column bright→dark midpoint crossing (linear interpolation), wing/foreground classing, frame-to-frame noise |

## Gates (pass criteria written before the analysis)

| gate | pass criterion | status |
|---|---|---|
| G1 resolution | edge not saturated; frame-to-frame height noise ≤ 10 µm | R tab 9.6 µm per frame, 1.2–1.5 µm per pass (M/D); L tab fails (flicker beside saturated patch). **Signed off by Molly 2026-12-01: pass on the R tab, fail on the L tab** |
| G2 handover | say whether height or tilt changes at field off; any ringing (frequency, decay time) | clips in the 12-01 loop (~1 in 5 catch a spin-up); not analysed |
| G3 correlation | below (agreed by Molly 2026-12-01) | first analysis 12-02 (below); not reviewed, not signed off |

G3 criteria (Molly, 2026-12-01):
- **Data good enough:** ≥ 4 clips per coast; per-coast height known to ≤ 1 µm.
- **Method fixed in advance:** within each direction and laser state, as the γ residuals are treated. Height at fixed
  angle (window centres) and the window difference (tilt), each tested against the per-coast γ residual.
- **Outcome either way:** a correlation clearly significant after counting the variables tested; or an upper bound
  ("per-coast height changes > X µm are not present").
- **Also reported:** heights with laser off vs on; the noisy laser-off pairs of nd2_alt_900 checked against height and tilt.

## Lever arm r (2026-12-01)

r ≈ **1.34 mm** perpendicular to the beam (Molly, 2026-12-01; recorded in `analysis/calibration_history.md` as a check beside `R_EFF` = 1.38 mm, which stays the torque value). M/D: from the G1
face-on frames 470 (69.1°) and 861 (255.6°) and edge-on frame 667, laser spot centroid x 89.6 ± 0.2 px; axis 102.2 (midpoint of the
plate's outer edges, two opposite faces) or 101.4 (edge-on line), so r 1.27–1.36 mm; beam ~7° to the line of sight (A).
Re-derived blind by a reviewer agent (same edges to ~0.3 px, same spot to 0.03 px). Limits: axis-method spread (7 %),
the scale (A), the spot saturated on one face and faint on the other (may be a glint, not the power centroid), the spot ~0.5 mm inside
the plate's left edge (part of the beam may miss). A non-saturated spot frame and a second edge-on frame would tighten it.

## Camera reference (agreed with Molly 2026-12-01, evening)

At the 17:33:51 knock, fixed parts of the side-camera scene moved (median images of clips 93 vs 94): the lit-area edges by ~2 px
sideways, a horizontal edge left of the plate by 0.14 px up, the R-tab edge by 0.15-0.17 px up (M). Before the knock, clips 10,
50 and 93 agree in their fixed parts to <= 0.02 px. So raw edge rows include camera/apparatus motion: G3 heights will be taken
relative to a fixed hardware feature in the same frame: the screw left of the plate (B in `plots/scene_features_marked_20261201.png`;
Molly: a screw, very stable). `edge_fit.py --ref 30 62 60 80` (top edge, rows 30-62, x 60-79; per frame 20-30 um noise from lamp flicker, so use clip or
5 s medians). At the knock the screw moved 2.02 px sideways and 0.155 px up, the R tab 0.13-0.17 px up: the camera moved; rotor
relative to the screw <= ~0.03 px (~3 um) (M/D),
and a sudden shift of that feature flags a mechanical disturbance. Figure: `plots/knock_scene_diff_20261201.png`.

## G3 first analysis (2026-12-02; M/D, not reviewed, interpretations not approved)

Data: night loop `loop_20261201_night` (281 clips, Dropbox) with `nd2_alt_900_night`; day loop `loop_20261201` with `nd2_alt_900` up to
the 17:33 knock (13 coasts only; loop started 13:40). γ per coast from `../coast_length_20261130/readout_curve.py --out` (whole
coast, 0.485 Hz). Heights relative to the screw (night: `z_screw.csv`; day: Mac scan of all clips), up = positive, 9.3 px/mm (A).
Clips with pass-to-pass sd > 3 µm dropped (results the same without the cut). w0 − w1 = edge-height difference between the two
rotor-angle windows (~186° apart); whether that is tilt or wobble is not decided.

| night, 40 coasts, 4-6 clips each | between-coast sd | per-coast error | r vs γ residual (df 35) | p × 3 | odd/even-clip reliability |
|---|---|---|---|---|---|
| w0 height | 0.53 µm | 0.25 | −0.02 | 1 | 0.68 |
| w1 height | 0.55 µm | 0.30 | −0.16 | 1 | 0.45 |
| w0 − w1 | 0.32 µm | 0.23 | **+0.46** (slope +4.4 µHz/µm) | **0.015** | **0.14** |

- Data-quality criteria met at night: ≥ 4 clips per coast; per-coast height error 0.25-0.30 µm (≤ 1 µm).
- Height: no correlation. **Upper bound (reviewer's numbers, D): per-coast height changes > ~1.2 µm are not present at night**
  (within-type per-coast sd 0.48 µm, 95 % upper limit 0.6 µm; 9.3 px/mm assumed). Height explains ≤ 1.2 µHz (w0) / 1.7 µHz (w1)
  rms of the 3.1 µHz per-coast γ scatter, ≤ 1.6 / 2.2 µHz allowing for height reliability ~0.57. (My first estimate, < ~1 µHz from
  w0 alone without the reliability correction, was too tight.) Laser on − off height 0.05-0.15 µm
  (side-cam session).
- w0 − w1: correlated at night (p 0.015 after counting three variables), robust to dropping any one coast (r 0.44-0.54), in both
  halves of the night, both directions (−: r 0.60, +: 0.31) and both laser states (post hoc splits); holds after removing the
  clip rotor speed (partial r 0.47).
- But the per-coast w0 − w1 is mostly measurement noise: odd vs even clips of the same coast agree only at r 0.14. A stable
  per-coast w0 − w1 cannot then give r 0.46 with γ, so the correlation is not explained as a fixed per-coast tilt (D). Unexplained.
- Day check (prediction written before running: r > 0, slope +4 to +5 µHz/µm): r −0.05, slope −0.4 µHz/µm, 13 coasts (too few to
  rule the night result in or out; w1 −0.66, p × 3 0.16).
- Odd/even reliabilities of w0 and w1 read 0.68 / 0.45 on both day and night: checked, a coincidence (night 0.683 / 0.448, day
  0.685 / 0.448), not a bug.
- **Reviewer (blind re-derivation, 2026-12-02): AGREE.** Its numbers: night r w0 +0.05, w1 −0.21, w0 − w1 +0.43 (p 0.008;
  family-wise permutation p 0.016 for three variables, 0.03 counting the day as a second try); no artefact found (leave-one-out
  +0.37..+0.48, partial r for clip speed and position +0.41). The w0 − w1 between-coast variance is not detectable above clip noise
  (F(36,197) = 1.03, p 0.43; ICC 0.02), so a stable per-coast w0 − w1 could give r ≈ 0.13 at most: the 0.43 is chance at the
  2-3 % level or something not a fixed per-coast offset. Day: no power (13 coasts; family-wise p 0.26). Report and scripts:
  session scratchpad `review_g3/out/` (not in the repo). Not checked by the reviewer: γ extraction, edge and screw extraction, scale.
- Status: G3 outcome = height upper bound (above); w0 − w1 not a clear correlation, unexplained observation. Gate sign-off is Molly's.
