# Side camera — HANDOFF

Task: `camera_utils/SIDE_CAMERA_BRIEF.md` (goal: picture of the 660 nm push-laser spot on the sail; later height
and lever arm in mm). Branch `side-camera`, worktree `~/wt_sidecam` on worker2. Labels: M measured, D derived, A assumed.

## State (2026-11-17, session 1)

**Done, verified**
- Camera identified (M): IDS UI-154xLE-M, s/n 4103326806, Thorlabs DCC1545M, mono 1280x1024, 5.2 um px, rolling
  shutter, USB 2.0 (native; on the hub with the scope and the PL2303). Exposure 0.07–100 ms, pixel clock 5–43 MHz.
- `camera_utils/side_cam.py` works in the `ueye` env: `info`, `snap`, `live`, `record`.
  - `record` 10 s full frame, 10 ms exposure: 24 MHz → 13.9 fps, 35 MHz → 20.3 fps, 0 gaps, 0 transfer errors.
    43 MHz → uEye error 178 (USB transfer error), so **stay ≤ 35 MHz**. ~1 core while recording (FFV1 encode).
  - `live` needs `DISPLAY=:0` (the lab monitor); `:20` (Chrome Remote Desktop) fails on the Qt xcb plugin.
- Frames so far are dark noise only (M): max 11 counts at 20 ms gain 0; median 13 at 100 ms gain 100.
  Snapshots in `snaps/` (gitignored).

**Not done**
- No light on the sensor yet: lens cap / lens / pointing not checked (needs someone in the lab).
- Exposure and gain not set for real lighting; no focus; no px→mm scale; no laser-spot image.
- Tracker-coexistence check (brief step 5) not run: the Basler tracker was not running during the tests.
- Nothing committed. `record_ueye_video.py` left in place.

## Next commands (worker2)

```bash
cd ~/wt_sidecam && conda activate ueye
python camera_utils/side_cam.py info
python camera_utils/side_cam.py snap -e 20 -g 0 --tag <what>          # raw PNG + stats, snaps/
DISPLAY=:0 python camera_utils/side_cam.py live -e 20 --stretch       # focus/aim; 's' saves, 'q' quits
python camera_utils/side_cam.py record --pixel-clock 24 -e 20 -t 60 --tag <what>   # FFV1 + CSV
```
Expose so the spot is not saturated (stats line prints the count ≥ 254). Keep the laser-on and laser-blocked
frames with the same exposure/gain and tag them (e.g. `nd1_on`, `nd1_blocked`).

## Questions for Molly
1. Is a lens on the camera and uncapped? Where is it pointed / mounted?
2. When may the top tracker run alongside it for the frame-gap check (brief step 5)?
3. OK to commit `side_cam.py` + docs on `side-camera`?

## Sail location in the frame (Molly, 2026-11-17 ~13:20 local, backlit)
- Live view aimed and focused by Molly; the sail is the row of small square bumps along the lower edge of the
  backlit oval. Molly's dragged box: **`--roi 457,370,46,38`** (full-frame px; 46 x 38 px, so the sail is small in
  the frame at this working distance). Viewport region for context: `--roi 380,260,240,200`.
- Backlit silhouette at 0.5–1 ms exposure, gain 0; the backlight saturates above ~1 ms.
- **Camera moved closer (Molly, ~13:35 local).** New box `--roi 363,255,241,194` (viewport region); the sail
  silhouette (square bumps) is ~65 px wide at full-frame x ≈ 468–533, y ≈ 320–380. Saved frame:
  `snaps/side_gps1478977183_e1.00125ms_g0.png` (1 ms, gain 0, backlit). Edges look sharp at this scale.

## Laser spot found (2026-11-17 ~14:00–14:20 local; backlight off, room light on, laser ND3 ≈ 3 µW, Molly: "definitely the laser")
- Spot in the image (M, 20-frame average at 60 ms, gain 0, bg-subtracted): centroid **(470.7, 375.0)** full-frame px,
  FWHM **2 px wide × 5 px tall**, peak 119 counts above background. Single 60 ms frames saturate; use ≤ 30 ms, gain 0.
- The spot **fades in and out at a fixed pixel with a 2.0 s period** (0.50 Hz, box-max 22 → 80–138 → 22 counts, ~50 %
  duty; 169 frames over 12 s at 20 ms). Image position does not move while it brightens. Interpretation open
  (rotor swinging through a fixed beam?). Not compared with LES.
- Silhouette geometry (backlit 1 ms frame `snaps/side_gps1478977502_lens_e1.00125ms_g0.png`): the bright oval's lower edge
  spans x 450–511; the square bumps sit at x ≈ 455–510, tops y ≈ 370–378, bottoms y ≈ 380. The spot is on the leftmost
  bump, 20 px right of the oval's left end and 10 px left of its centre (x 480.5).
- **No px→mm scale yet.** Rotor drawing (`stator_flex/inputs/Snowflake_disk_V1.3_drawing.png`): Ø3.5 mm, 0.75 mm thick, 12
  fingers at 30°. *If* the 61 px oval edge is the rotor's 3.5 mm diameter (A, unconfirmed), 1 px ≈ 57 µm, spot ≈ 0.11 × 0.29 mm,
  and the beam is ≈ 0.6 mm from the rotor axis. Needs Molly: what the bumps are, and a known dimension in this view.
- Review images: `spot/review_1417/` (1 silhouette+box+spot, 2 laser-on stretched, 2b spot close-up, 3 one 2 s cycle,
  4 brightness vs time). Helper: `spot_capture.py TAG -e MS -n N`. Raw averages: `spot/*.npy`.

## Rotor spinning (Molly's drive from her session, ~14:33 local; side recordings in `spin/`, gitignored)
- `side_gps1478979253_spin_laser_nd3.avi` 20 ms: backlight ON for the first ~115 s (box saturated, no use for the
  silhouette at 20 ms), OFF after. `side_gps1478979444_spin_laser_nd3_6ms.avi` 6 ms, 173 s, laser only.
  `side_gps1478979621_spin_laser_nd3_1ms.avi` 1 ms, started 14:42 (Molly to add a backlit minute for the scale).
- Flashes (M, 20 ms file, t 122–186 s): the beam lights the sail every 1.08 s (0.94 Hz line), lit ~0.29 s each pass;
  most passes show the thin edge-on sliver, and roughly every 3rd pass (spacing median 3.4 s in the 6 ms file) the
  wing is face-on to the camera and the spot is a round/oval disk with a faint halo.
- **Face-on spot (M, 6 ms, 44 frames): centre (470.8 ± 0.3, 376.5 ± 0.4) full-frame px**, the same pixel as the
  edge-on sliver (470.7, 375.0) → the beam is fixed in the image. Half-max extent 6.8 ± 2.6 × 9.9 ± 2.0 px but the
  core is saturated (≈28 px at 254), so the true FWHM is ≤ ~10 × 14 px; the 1 ms file should give it unsaturated.
- Max-projection over lit frames (`review_1417/6_*`): main spot plus two fainter flashes symmetric at x ≈ 433 and 515.
  Unexplained (reflections off the wing face? the other wing?).
- Tracker `live_blob_track.py` ran alongside at ~37 % CPU, recorder ~33–60 %, load ≈ 3 of 20 cores.
- Review images 5–8 in `spot/review_1417/`.

## RESULT (2026-11-17, 14:40–14:50 local; rotor spinning ≈ 0.50 Hz, laser ND3; all D unless marked)
Scale and axis from the backlit 1 ms recording (`spin/side_gps1478979621_*_1ms.avi`, t 155–199 s, 581 frames, 32
face-on cycles), assuming the SAL-001 sail geometry from `logs/2026-q3.md` (wing tips r = 1.88 mm, inner edge 0.88 mm,
1.0 mm wide, 1.40 mm tall; **not re-measured**):
- wing tips at full extension: x 465.61 ± 0.12 and 500.82 ± 0.19 → **tip-to-tip 35.21 ± 0.07 px**; inner edges 474.70 / 491.55;
  wing width 9.05 px. Three scale estimators 9.36 / 9.05 / 9.57 px/mm → **scale 9.3 ± 0.3 px/mm (1 px ≈ 0.107 mm)**.
- **rotor axis x = 483.2 ± 0.2 px** (tip midpoint; inner-edge midpoint 483.1; edge-on sliver centres 483.4 ± 1.0).
- rotor rate during this window (M, Basler tracker `~/spinup/2026-11-17/spot_spin/tracker/blob_live_gps1478979095.csv`): **+0.386 Hz**,
  16.7 turns in 43 s; 32 face-on extremes in those 43 s = 2 per turn, as expected for the two wings. (My earlier "1.004 s cycle →
  0.498 Hz" was a median of local-minimum spacings with double dips; wrong, superseded.)
Spot (laser-only parts of the 1 ms and 0.2 ms files): **centre x 470.7 ± 0.3, y 376.6 ± 0.4 px**, the same in every lit frame.
- **Lever arm (projected on the image x axis): 483.2 − 470.7 = 12.5 ± 0.4 px → r = 1.34 ± 0.05 mm.** Cross-check on the wing
  itself: 5.1 px = 0.55 mm inboard of the tip → r = 1.33 mm. Assumed value in the recoil comparison: 1.38 mm (mid-wing).
  **Caveat:** this is the beam's offset from the axis as projected along the camera's line of sight; if the beam is not
  close to parallel to the line of sight, the true lever arm is this × cos(angle between beam and line of sight). Molly to say.
- **Spot size on the wing (image plane):** the "face-on" frames are a specular glint off the Al wing and still saturate at
  0.2 ms (plateau 6 × 11 px at 254). Unsaturated fainter glint frames: FWHM 4.7 ± 1.6 × 7.4 ± 1.7 px ≈ **0.5 × 0.8 mm**;
  the saturated plateau bounds it at ≥ 0.65 × 1.2 mm at full glint. So roughly 0.5–0.7 mm wide (radial) by 0.8–1.2 mm
  tall, i.e. most of the wing's 1.40 mm height and about half its 1.0 mm radial width. Edge-on sliver: 2.6 × 5.3 px.
- Spot vertical position on the wing: not measured (wing bottom hidden behind the dark foreground below y ≈ 381).
- Side flashes at x ≈ 433 and 515 (51 px left / 32 px right of the axis = 5.5 / 3.4 mm): off the sail; unexplained.
- Tracker check (brief step 5): Basler `live_blob_track` 50 fps, 0 missing frames in 28,237 frames with the side recorder running.
Files: `spin/*.avi` (0.63 GB + 0.9 GB + 1.0 GB + 0.5 GB, gitignored; on Dropbox `Microspheres/TFINER/videos/side_camera_2026-11-17/`), review images `spot/review_1417/1–12`.

## ND4 runs (15:00 local; rotor still turning — Molly. The Basler tracker reads 0.47 Hz at 14:36, 0.39 at 14:43, 0.34 at 14:46,
0.27 at 14:49, then ~0 from 14:50: **the room lights were off from then and the tracker is blind without them (Molly)**, so its
rate is meaningless after 14:50. Side camera at ND4, 5 ms, 15:08: faint wing passes every 1.58 s → ~0.32 Hz, 2 per turn.)
- `spin/side_gps1478980636_spin_laser_nd4_1ms.avi` (150 s): 12 lit frames, 4 glints. **Glint centre (470.72 ± 0.34, 376.21 ± 0.35)
  vs ND3 (470.7, 376.6): no beam walk between ND3 and ND4 (≤ 0.4 px ≈ 0.04 mm).** Peak still saturates (plateau 4 × 6 px);
  profile FWHM ≈ 5 × 7 px; the one unsaturated glint (peak 84): 3.0 × 5.2 px; second moments of the brightest: 3.3 × 5.1 px.
- `spin/side_gps1478980834_spin_laser_nd4_0p2ms.avi` (200 s): only 2 lit frames, max 104 counts, no usable glint (at ND4 the edge-on passes are only 10–20 counts at 5 ms, far below the detection threshold at 0.2 ms, and a
  specular glint only lands on a frame occasionally). Not useful.
- **Best spot-size estimate (D): FWHM ≈ 3–5 px × 5–7 px ≈ 0.35–0.55 mm wide (radial) × 0.55–0.75 mm tall**, superseding
  the ND3 "0.5 × 0.8 mm" which was biased up by partial saturation. A clean unsaturated full-glint needs ND4 at ~0.5 ms
  for ≥ 5 min with the rotor spinning again, or a higher frame rate on a hardware ROI.
- `spin/side_gps1478981276_spin_laser_nd4_0p5ms.avi` (300 s, 15:07–15:12): max 102 counts, 1 small unsaturated glint
  (peak 53, FWHM 2.5 × 5.3 px, centre 470.9, 378.0), no usable full glint. At ND4 the wing passes are ~1 count at 0.5 ms and a
  full specular glint rarely coincides with a frame. **ND4 is too dark for the size measurement at 14 fps.**
- **Status of the spot size: bracketed at FWHM 3–5 × 5–7 px = 0.35–0.55 mm (radial) × 0.55–0.75 mm (vertical), from the
  ND4 1 ms frames.** To pin it: ND3 at the camera's minimum exposure (0.067 ms) for ≥ 5 min while spinning (ND3 at 0.2 ms
  gave 9 glints in 150 s with a 6 × 11 px saturated plateau; 3× less light should leave the peak near 255 or below), or a
  hardware ROI at a higher frame rate so more frames land on the glint.
- Recordings on worker2 (`spin/`): 20 ms 0.63 GB, 6 ms 0.9 GB, 1 ms 1.0 GB (incl. backlit scale pass), ND3 0.2 ms 0.5 GB,
  ND4 1 ms 0.46 GB, ND4 0.2 ms ~0.4 GB, ND4 0.5 ms ~0.6 GB. All 7 AVIs + CSVs + logs (4.1 GB, 21 files) uploaded 17:20 local to Dropbox `Microspheres/TFINER/videos/side_camera_2026-11-17/` (`rclone check`: 0 differences). Local copies still on worker2 (not deleted; ask Molly). The 1 ms file is the one that matters (scale + axis).
- `review_1417/16_spot_on_full_wing_overlay_x8.png`: backlit frame with the left wing at full extension (x 466–475) with the
  glint-averaged laser spot overlaid in red (half-max in yellow), axis line, 1 mm bar, ticks at r = 0.88 / 1.34 / 1.88 mm.
  The spot sits centred on the wing radially; the half-max contour is about the wing's radial width (glint average is
  saturated, so this overstates the width somewhat). Beam/camera geometry: Molly says they are offset; the spot's image x is
  the same (±0.3 px) in frames where the beam crosses the wing at different depths along the beam, which argues for a small
  angle between beam and line of sight; correction to r is cos(angle) (10° → 1.5 %, 20° → 6 %). Angle not known.

## Angular range over which the beam is on the wing (17:40 local)
Side-camera spot brightness per frame joined to the top-camera tracker angle (`blob_live_gps1478979095.csv`, host_time
interpolation, ncc > 0.85), folded mod 180 (two wings), zero = brightest 2 % of frames (the glint). Figure
`spot/review_1417/19_spot_brightness_vs_rotor_angle.png`; frame series `scripts/lit_angle.py` (per-frame arrays in the session scratchpad only).
- 6 ms ND3 run (lights on): spot above 8 counts from **−47° to +27° continuously**, patchy to +53°; sharp edge at −47°.
  1 ms run: only ±13° detectable (sensitivity-limited at oblique angles), so the 6 ms run is the measurement.
- Geometry (D): beam at b = 1.34 mm from the axis hits a radial wing r 0.88–1.88 mm for |φ| ≤ arccos(1.34/1.88) = **44.5°**
  from face-on to the laser; the hit point runs outward from mid-wing to the tip. Matches the −47° edge. The + side is
  patchy (few frames per 5° bin at 0.3–0.5 Hz, 14 fps; possibly hub occlusion). Not explained.
- Centre of the lit range is within ~5° of the glint → laser–camera angle small (≲10°), but tracker-to-side latency
  (~1 frame ≈ 10–20° at these rates) shifts the centre, not the width. The top-camera *video* is not needed, only its CSV.

## 2026-11-27 re-aimed ND2 spot on the 11-17 wing overlay (23:40 local; read-only, the overnight run was going)
Source clip: `~/spinup/2026-11-27/laser/spot_check/side_lights_off/side_gps1479841105_lights_off_nd2_1ms.avi` (60 s, 1 ms,
lamps off, rotor held 0.5 Hz, after Molly's re-aim ~13:55; that session's README has its own numbers, which agree).
- Spot (M, 31 unsaturated lit frames 120–250 counts, averaged): half-max centroid **(477.6, 366.4)** px; half-max extent 4 × 7 px
  (0.4 × 0.75 mm at 9.3 px/mm, D). 11-17 ND3 spot was (470.7, 376.2): today's is 7 px right, 10 px up.
- Overlay `spot/review_1127/20_spot_1127_on_1117_full_wing_overlay_x8.png` (script `scripts/overlay_1127.py`): today's spot
  (red, yellow half-max) drawn on the 11-17 backlit full-extension frame (frame 2557 of the 11-17 1 ms clip) with the 11-17 spot in
  green. **Assumes the side camera and rotor axis are unmoved since 11-17 (A, not verified: no backlit clip today).** Under that
  assumption r = (483.2 − 477.6)/9.3 = **0.60 ± 0.1 mm**, inboard of the wing's inner edge (0.88 mm) and ~1.1 mm higher than 11-17;
  in the overlay the spot sits above the dark wing block, in the backlit gap. Either the camera moved, or the beam is now on the
  rotor/hub rather than the wing — the side view cannot tell these apart without a new backlit frame.
- Off-sail flashes again at x 430–470 (10 dim frames), as on 11-17.
- To settle it: with the overnight run finished, backlight on, rotor turning, `side_cam.py record -e 1 -t 60`; re-fit axis and scale
  (11-17 method, `lit_angle.py`/HANDOFF "Scale and axis") and redraw the overlay from the same clip's own frames.
**2026-11-28, Molly: the 11-27 overlay above is definitely wrong — the camera-unmoved assumption does not hold. The r = 0.60 mm
figure is WITHDRAWN; do not use it. Redo when Molly is back in the lab:**
1. Backlight on, rotor turning (any rate ~0.3–0.5 Hz; the tracker is fine with the lights on), laser on with the ND of the day.
   `cd ~/wt_sidecam/camera_utils && /home/controls/.conda/envs/ueye/bin/python side_cam.py record --pixel-clock 24 -e 1 -t 90 --tag backlit_spin -o side_camera/spin`
2. Backlight off, same rotor state, lamps off: `... side_cam.py record --pixel-clock 24 -e 1 -t 60 --tag laser_spin -o side_camera/spin`
   (and a 0.2 ms repeat if the glints saturate).
3. Axis + scale from clip 1 (wing-tip sweep, HANDOFF "Scale and axis"), spot from clip 2, overlay from clip 1's own full-extension
   frame. Only then quote r. Check the camera's field of view against the 11-17 silhouette to see how far it moved.

## z motion / tilt prep (2026-12-01, brief from the Mac supervisor; no camera access this session)
Why: coast-to-coast gamma jumps; z motion is a candidate (A). The side camera is the only z sensor while the LES beam is off.
- `side_cam.py` (uncommitted, **not yet run on the camera**): `--aoi X,Y,W,H` hardware AOI (snapped to the sensor grid, box in
  the file name), frame rate → AOI max when `--aoi` is given without `--fps`, gain boost forced off, `info` now reports the
  limits for the given `--aoi/--pixel-clock`, CSV gains `cam_frame` and `cam_ticks_100ns` (camera frame counter → host-loop drops).
  Single image buffer still (no ring buffer): at several hundred fps check `cam_frame` for gaps.
- View (M, 11-17 backlit 1 ms snaps `snaps/side_gps1478977496*`, `...502*`; rotor at rest): only the top ~1 mm of the two sail
  wings shows, as dark blocks on the backlit grey band; tops at y ≈ 372 (x 473–478 and 488–493 in that pose; x 466–501 at full
  extension). Below y ≈ 380 a dark foreground hides the wing bottoms and the disk. Wing-top edge: 10–90 % in ~1.5 px, contrast
  105–230 counts, gradient 57–133 counts/px; pixel noise 1.1 counts at 110 (pair difference). Foreground edge y 380.4 (softer,
  ~50 counts/px), same within 0.05 px in two snaps 6 s apart → usable as a fixed reference (A: it is fixed). Left wing top moved
  0.5 px between those snaps, right wing 0.07 px (rotor was not still). Between the wings (x 480–486) a sharper edge at y 378.4;
  what it is: not known.
- Proposed AOI `--aoi 384,322,200,100` (11-17 camera position; **the camera has moved since (Molly 11-28), so re-place from a
  fresh full-frame snap**): `spot/z_aoi_proposal_from_1117_backlit_x6.png`.
- Frame rate / exposure limits for the AOI (D, from 1.725e6 pixel clocks per full frame measured 11-17, blanking assumed
  unchanged): ~300–600 fps at 35 MHz; minimum exposure ≈ one row time ≈ 0.015 ms (full frame: 0.067 ms, M). Read the real
  numbers with the `info` line below.
- Commands, each waiting for Molly's typed go (run from `~/wt_sidecam/camera_utils`, PY=/home/controls/.conda/envs/ueye/bin/python):
  1. `$PY side_cam.py info --aoi 384,322,200,100 --pixel-clock 35` (opens the camera, no frame)
  2. `$PY side_cam.py snap -e 0.5 -g 0 --tag z_fullframe -o side_camera/zmotion` (one full frame, run lighting; re-place the AOI)
  3. G1: `$PY side_cam.py record --aoi <X,Y,200,100> --pixel-clock 35 -e 0.5 -g 0 -t 120 --tag g1_z_rest -o side_camera/zmotion`
  G1 pass: edge region not saturated (expect ≤ ~125 counts at 0.5 ms with the 11-17 backlight, D); wing-top height sd ≤ 10 µm
  (0.093 px). Expected from noise/gradient: ~0.02 px ≈ 2 µm per column (D).
- Open: is the backlight on during coasts? Without it there is no silhouette, and no lamps-only frame exists since the camera moved.
- **2026-12-01 12:00 local, Molly's go for `info` and `snap` (nd2_alt_900 coasting, lamps as for the run; backlight is one of the
  two lamps and stays on during coasts, Molly):** `info --aoi 384,322,200,100 --pixel-clock 35` works (M): **max 425.5 fps**,
  exposure 0.0158–2.334 ms in 0.0158 ms steps, gain boost off. Full-frame snap `zmotion/side_gps1480179623_z_fullframe_e0.46725ms_g0.png`
  (0.467 ms): view shifted ~10 px up and ~7 px right of 11-17; wing tops y 359.3 (x 476–480) and 361.7 (x 500–504), foreground
  edge y 367.5–373; edge-region max 131 counts, gradient 16–49 counts/px (softer than 11-17's 57–133 at 1 ms). 3-row brightness
  steps on the backlit band (not explained; lamp flicker with the rolling shutter is a candidate). **G1 AOI: `--aoi 388,312,200,100`**
  (`zmotion/z_aoi_g1_proposal_x6.png`). G1 not run yet: Molly wants to see the frame and X,Y first; tag `g1_z_coast`.
- **G1 recorded 2026-12-01 12:06–12:08 local (Molly's go, 0.75 ms, tag g1_z_coast; rotor coasting in nd2_alt_900):**
  `zmotion/side_gps1480179983_g1_z_coast_aoi388_312_200x100.avi` (267 MB, FFV1) + `.csv`, log `zmotion/record_g1_z_coast.log`.
  GPS (worker2 clock) 1480179983–1480180103. M: 50,975 frames in 120.0 s = 424.8 fps, exposure 0.757 ms, camera frame counter
  steps all 1 (0 missed), 0 USB errors, host dt median 2.353 ms, max 4.3 ms.
  Quick look (crude 50 % crossing per column, median over wing columns; `zmotion/g1_quicklook.png`; arrays in the session scratchpad only):
  - Saturation: edge box (AOI y 43–62, x 84–124) per-frame max median 217; 1,890 frames (3.7 %) have saturated pixels there, at
    x 84–86, y 48–60 (bright flashes; cause not established). The backlit band next to the wing tops is not saturated.
  - Right wing top (AOI x 108–118, y ≈ 50): frame-to-frame sd 0.063 px = **6.8 µm** (sd of consecutive differences / √2; 1 px = 107.5 µm,
    11-17 scale, A unchanged). Within each pass the edge y drifts ~1.3 px in a pattern that repeats every pass; pass means spread 0.40 px.
  - Left wing top (x 86–98, y ≈ 45–48): the crude estimator scatters by 0.77 px there (saturated oval right above, sloping background);
    not a usable number. Needs the proper fit.
  - Fixed foreground edge (x 77–82, y ≈ 61, contrast ~50 counts): frame-to-frame sd 0.12 px = 12.8 µm, hopping between two levels
    ~0.1 px apart. Band brightness varies 2.2 % rms frame to frame (max +20 %).
  - G1 verdict not called here: noise criterion met on the right wing with the crude estimator, not shown for the left wing or the
    reference edge. Awaiting the Mac session's edge fit. AVI not uploaded (run in progress).
- **G1 right wing vs flicker and rotor angle (2026-12-01 ~12:15 local, analysis only, at the Mac session's request; M unless marked).**
  Estimator: the Mac session's `edge_fit.py` crossings (per column, midpoint between the brightest row and the darkest below it;
  window AOI y 42–64), right wing = crossings with 48.5 < y < 52 in x 108–118, ≥ 3 columns, per-frame median.
  Scripts and outputs in `zmotion/` (gitignored): `edge_fit.py` (scratch copy; the tracked one is on main from the Mac),
  `g1_right_wing_angle.py`, `g1_crossings_y42-64_x87-124.npy`, `g1_right_wing_z_vs_angle.csv/.png`.
  - Right wing seen in 71.3 % of frames. Frame-to-frame noise 9.6 µm (robust sd of consecutive differences / √2); 8.1 µm after
    subtracting the lamp-flicker term (slope −0.022 px per count of band brightness, r = −0.41 on differences). Band brightness
    (y 40–44, x 95–105) flickers with a ~3-frame period (lines at 131–141 Hz).
  - The script's own wing classification (per-column max as foreground) fails on this clip: three edge levels per column (wing top
    y 45–50, an intermediate edge y 55.5–56, lowest y 58–60). Left wing (x 87–95) parked: its edge follows the flicker through the
    nearly saturated oval (97 µm at lag 1, 18.6 µm at lag 3).
  - Rotor angle from the live tracker CSV (`~/spinup/2026-12-01/laser/nd2_alt_900/tracker/blob_live_gps1480161682.csv`, read-only,
    Molly OK; interpolated on host_time; tracker-to-side-camera offset not measured): rotor +0.4636 Hz mean (0.471 → 0.457).
    Right-window passes at tracker angle 4–135° and 193–318° (the two wings, centres 69.5° and 255.9°). Edge y falls ~1.8 px across
    each window (projection of the rotating wing, not z). The two wings' tops differ by 0.317 px = 34 µm at the window centres.
  - **Height at the window centre (±2.5°), pass to pass: sd 1.2 µm (56 passes) and 1.5 µm (55 passes)** over 120 s; both trend
    down by 2–3 µm over the clip (no fixed reference used; camera or lamp drift not excluded). 1 px = 107.5 µm (11-17 scale, A).
  - G1 pass/fail not called here (Molly / Mac session).
- **Dropbox (Molly's typed go, 12:57 local):** 8 small files (868 KB: full-frame snap, three G1 frames raw + x8 with frame index and
  tracker angle in the name, the angle plot) in `Microspheres/TFINER/data/spinup/2026-12-01/side_camera/zmotion/`; `rclone check`
  0 differences. The G1 AVI goes there after the run ends (Molly OK); keep the local copy until G2 is decided.

## z loops, screw reference, lever arm (2026-12-01 13:40 to 12-02 08:44 EST; all read-only beside the nd2_alt_900 runs)

All data are on Dropbox `Microspheres/TFINER/data/spinup/2026-12-01/side_camera/zmotion/` (`rclone check` 0 differences on each
set): the G1 clip + CSV + log, `loop_20261201/` (318 files, 6.15 GiB), `loop_20261201_night/` (850 files, 16.4 GiB).

- **Loop** (`scripts/z_loop.sh OUTDIR TRACKER_CSV RUN_PID END_EPOCH`): one 30 s clip every 150 s with G1's settings (AOI
  388,312,200,100, 35 MHz, 0.75 ms, gain 0, `--fps 425`), then `scripts/z_clip.py` per clip (R-tab top edge at the two
  window centres, tracker angle 69.5 and 255.9 deg +-2.5; tables `z_loop_log.csv`, `z_loop_passes.csv`). Stops itself when
  the run's `coast_series.py` pid exits; `touch OUTDIR/STOP` stops it by hand. Only reads the tracker CSV.
- **Day loop** (M): 105 clips, 13:40-18:00 EST. 29 missed camera frames over 10 clips (clip 16: 20). Raw edge rows moved
  ~0.22-0.24 px over the afternoon; that includes the camera moving at the 17:33:51 knock (Mac session: screw moved 2.02 px
  sideways, 0.155 px up between clips 93 and 94), so raw rows are not rotor height.
- **Screw reference** (method from the Mac session, agreed with Molly 12-01): heights are reported relative to a fixed screw
  in the frame. `scripts/z_screw.py LOOPDIR` -> `z_screw.csv` (screw top edge: x 60-79, rows 30-62; right edge: rows 46-56,
  x 68-90; clip medians; flags at 0.05 px). `scripts/z_tag.py LOOPDIR RUNDIR` -> `z_tags.csv` (coast, dir, phase, laser from
  the run's `series.csv` / `laser.csv`). Per-frame screw y is noisy (32-39 um); use clip medians.
- **Night loop** (M): 281 clips, 21:03-08:44 EST, all 40 coasts (237 clips fully inside a coast). No screw flags. Screw y
  44.83 -> 44.94 px, x 73.85 -> 73.81 px over the night. 703 missed camera frames over 65 clips (worst 41); heights use
  per-frame host time. Tab height minus screw y, coasting clips (px; clip-to-clip sd 0.007-0.009 px = 0.7-0.9 um):
  dir +1 laser off 4.7150 / 4.4029 (w0 / w1, n 58), on 4.7155 / 4.4043 (n 59); dir -1 off 4.7533 / 4.4433 (n 60),
  on 4.7545 / 4.4443 (n 60). Laser on minus off +0.0005 to +0.0014 px = 0.05-0.15 um (D; sd/sqrt(n) ~0.0014 px, optimistic
  because clips within a coast are not independent). Direction offset 0.038-0.040 px (tracker-to-side-camera timing, not
  motion). Compare heights only within one direction. Not examined: - coasts ~0.01 px higher from O27 on; 10 clips with
  pass-to-pass sd > 3 um (clip 87: 12.5 um). Not reviewed. Comparison against the gamma jumps is the Mac session's (G3).
- **Lever arm** from G1 + day-loop clips 0-14: the result and its use are recorded in `analysis/calibration_history.md`
  (2026-12-01, main). Scratch scripts `lever_frames.py`, `lever_fit.py` and the plot are in `zmotion/` on worker2 (gitignored, untracked).
- Local clips, per-clip timing CSVs and record logs of the three sets were deleted 2026-12-02 10:40 EST on Molly's go, after a
  fresh `rclone check` of each (0 differences). The summary tables (`z_*.csv`, `z_loop.txt`) are still in `zmotion/loop_*/` on
  worker2. Get clips back with `rclone copy` from the Dropbox folder above.
