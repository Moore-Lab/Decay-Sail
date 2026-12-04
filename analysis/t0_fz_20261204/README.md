# T0: the rotor's vertical resonance f_z in existing side-camera data (2026-12-04)

Question (Molly, 12-04; test T0 in `../charge_state_20261203/HANDOFF.md`): f_z, Q and which LES channel sees z, from
existing data, no actuation. Labels: M measured, D derived, A assumed. **Not reviewed; interpretations not approved.**

| script | what |
|---|---|
| `fz_sidecam.py OUT_PREFIX CLIP.avi ...` | per frame: plate top edge between the tabs (AOI cols 94-110, rows 50-60; columns covered by a tab dropped, spikes removed) and the screw top (cols 60-65, rows 38-50); Welch PSD per clip |
| `fz_summary.py OUT_PNG LABEL=PREFIX ...` | clip-averaged ASD (plate, screw, plate - screw), line search 5-200 Hz, per-clip peak frequency and line amplitude, synthetic-line injection at 25 Hz |

Data (M): side camera 425 fps, AOI 388,312,200x100, 30 s clips, Dropbox `spinup/2026-12-04/side_camera/zmotion/`.
Not rotating ("rest" in the code and figure): `loop_20261204_gateC` clips 0-1 (00:08, at rest per the side-cam session) and
`loop_20261204_gateC_c` clips 0-5 (09:11-09:16: tracker rate ~0, but **swinging ±58°** per the gate C log and the LES comb,
charge-state helper 12-04), 8 clips. Swinging: `loop_20261204_gateC_b` clips 19-81 (07:31-08:33), 63 clips.
Intermediate series and PSDs: session scratchpad only (rerun the commands below to regenerate).
Figure: `plots/fz_sidecam_20261204.png` (gitignored).

## Result (M/D)

- **One narrow line between 5 and 200 Hz: 33.5 Hz, in the plate edge, absent from the screw.** Mean PSD ×100 (not rotating) and
  ×120 (swinging) above its running median. Screw alone: no line at the 0.2 µm/√Hz floor (the camera and mount do not
  move at 33.5 Hz).
- Frequency per 30 s clip (peak of a Hann FFT, 0.033 Hz bins): not rotating 33.50-33.67 Hz; swinging 33.23-33.67, median 33.53.
  Same frequency as the LES line (below). Clip-for-clip comparison only in the one overlap, 09:11-09:16: side cam
  33.57-33.67 Hz, LES 33.58-33.60 Hz (300 s).
- Line amplitude (Welch power 33.0-34.2 Hz above the 30-37 Hz median; plate edge median over columns): not rotating 9.0-13.5 µm
  per clip; swinging 3.7-20.5 µm, median 11.3 µm. Scale 9.3 px/mm (A, 11-17).
- Width in the clip-averaged PSD: half-power ~33.42-33.72 Hz, so Q ≳ 100 if that width were intrinsic; it is
  set by the wander (LES below), so **Q is not measured**. The line sits on a broad skirt from ~28 to 36 Hz (cause not
  separated: the line's amplitude also changes with rotor angle, which spreads it).
  Not established: whether it is a free resonance or a driven tone, which needs a ringdown or a swept drive.
- Rotor, not scenery (one swinging clip, 0058, M): the 33.53 Hz motion is in the plate-edge columns between the tabs
  (2.3-4.8 µm per column, phase 169-180°) **and in the tab tops** (2.95 ± 0.69 µm, phase 172°; sine fit at fixed
  frequency, which underestimates when the line wanders). Edges outside the tabs (cols 75-84, 117-126, fixed foreground):
  < 0.1-1 µm.
- **Bounce, not rocking about the line of sight** (still clip `gateC` 0000, 00:08; per column, 33.0-34.2 Hz band-pass, complex
  gain against the mean of columns 96-106; M/D): left tab (cols 92-96) gain 0.94-1.05, plate between the tabs (97-102)
  0.76-1.04, right tab (103-106) 1.09-1.35, all phases within ±1.5°; fixed edges (75-90, 109-130) ≤ 0.1. Reference rms
  8.8 µm. A rocking about the line of sight would flip phase across the axis (~x 101-102); not seen. A left-right gain
  difference up to ~20 % allows a small tilt part. Tilt toward or away from the camera cannot be seen from this view.
- Size (D): the thermal amplitude at 33.5 Hz is sqrt(kT / m ω²) ≈ 0.1 nm (m ≈ 7 mg from the 7e-5 N weight), so ~10 µm is
  ~1e5 × thermal. **What drives it is unexplained.**
- Weaker features: a line at ~67 Hz (2 × 33.5) in the plate only; a broad 120-180 Hz hump in both plate and screw
  (camera or lighting, common to both); low-frequency plate motion below ~15 Hz (swing and angle-dependent edge shape).
- Detection limit (D, injection at 25 Hz, random phase per clip): a 0.5 µm line gives ×3 over the floor, 1 µm ×9.
  Floor 0.55-0.68 µm/√Hz in plate - screw, set by the per-frame edge noise.

## LES (charge-state helper on worker2, 12-04, read-only NDS; M/D; files worker2 `~/wt_charge_out/les_line33_*_20261204.*`, not uploaded)
- Same line in LES PIT, YAW and SUM in every state (swinging, not rotating, rotating at ~0.48 Hz): 33.54-33.64 Hz,
  PSD SNR > 1000. **Strongest in PIT** (YAW ~0.75 of PIT; SUM similar SNR). Same peak frequency in all three channels.
- Per-minute track 11:40-14:38: median 33.56 Hz, 5-95 % 33.38-33.70, range 33.28-33.90; minute-to-minute change sd 0.10 Hz.
  Widths of 0.05-0.19 Hz over 300 s are set by this wander; **no Q quoted** (instantaneous width not resolved).
- Sidebands at ±2 and ±3 × the swing frequency when swinging, ±2 f_rot when rotating; the line's LES amplitude goes up and
  down with rotor angle (motion or LES sensitivity changing with angle: not separated).
- No other narrow line 5-200 Hz in all three channels (apart from swing harmonics); nothing at 150-170 Hz (so the
  side-camera 120-180 Hz hump is not seen by LES). Mains lines in SUM only.
- Not established: line vs V1 level (12 V1 plateaus today: mean -0.046 Hz, sd 0.065, 10 of 12 negative; 4800 counts
  -0.08 ± 0.045 Hz, under 2 sd). Non-LES channels (PD etc.) not checked.

## Not done
- Q from a ringdown or a swept drive; whether the line is a free resonance or a driven tone; what drives it; more
  still-rotor clips (only `gateC` 0000-0001); rotating side-cam clips (12-01 night loop). Offered by the helper, not
  commissioned: the same line in non-LES channels (PD etc.).

## Regenerate
```
S=<scratch>; D=~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-04/side_camera/zmotion
python3 fz_sidecam.py $S/rest $D/loop_20261204_gateC/side_gps*_z_loop_000[01]_*.avi $D/loop_20261204_gateC_c/side_gps*_z_loop_000[0-5]_*.avi
python3 fz_sidecam.py $S/gateCb_swing <gateC_b clips 19-81>      # zsh: pass a file list, not one string
python3 fz_summary.py plots/fz_sidecam_20261204.png "rest=$S/rest" "swinging=$S/gateCb_swing"
```
