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
