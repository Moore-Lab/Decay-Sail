# Side-camera z motion (2026-12-01)

Question (Molly, 12-01): does rotor height (z) or tilt change from coast to coast, and does that explain the per-coast
γ offsets (2–3 µHz)? LES was off for these runs. Labels: M measured, D derived, A assumed. Interpretations not approved.

Setup: IDS side camera, no physical changes; AOI 388,312,200,100, exposure 0.757 ms, gain 0, ~425 fps
(`camera_utils/side_camera/side_cam.py --aoi`, branch side-camera). Measured edge: the R tab's top edge, AOI x 108–118.
Height is compared at a fixed rotor angle (Basler tracker on host_time) and within one direction (camera timing offset).

| script | what |
|---|---|
| `edge_fit.py` | per-column bright→dark midpoint crossing (linear interpolation), wing/foreground classing, frame-to-frame noise |

## Gates (pass criteria written before the analysis)

| gate | pass criterion | status |
|---|---|---|
| G1 resolution | edge not saturated; frame-to-frame height noise ≤ 10 µm | R tab 9.6 µm per frame, 1.2–1.5 µm per pass (M/D); L tab fails (flicker beside saturated patch). **Signed off by Molly 2026-12-01: pass on the R tab, fail on the L tab** |
| G2 handover | say whether height or tilt changes at field off; any ringing (frequency, decay time) | clips in the 12-01 loop (~1 in 5 catch a spin-up); not analysed |
| G3 correlation | below (agreed by Molly 2026-12-01) | recording since 12-01 13:40 during nd2_alt_900; analysis after the run |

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
