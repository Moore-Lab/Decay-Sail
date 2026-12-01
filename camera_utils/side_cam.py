#!/usr/bin/env python
"""Side-view camera (IDS UI-154xLE-M / Thorlabs DCC1545M, USB 2.0, Mono8) -- info, snapshot, live, record.

Runs from the `ueye` conda env on worker2 (pyueye 4.96, cv2 4.12).  Sibling of grab_basler.py
for the top camera; same GPS-stamped file names, FFV1 lossless Mono8 recording, CSV sidecar.

    python side_cam.py info                       # sensor, serial, exposure / pixel-clock ranges (opens, no frame)
    python side_cam.py snap  [-e MS] [-g GAIN] [-o DIR]   # one full frame -> PNG + stats
    python side_cam.py live  [-e MS] [-g GAIN] [--stretch]   # window, 'q' quits, 's' saves a PNG
    python side_cam.py record [-e MS] [-g GAIN] [--fps F] [-t SEC] [-o DIR]
    python side_cam.py info --aoi 384,322,200,100 --pixel-clock 35   # limits for a small hardware AOI (no frame)
    python side_cam.py record --aoi 384,322,200,100 --pixel-clock 35 -e 0.5 -t 120   # small AOI at its max frame rate

--aoi X,Y,W,H is a hardware AOI in full-frame px (snapped down to the sensor's grid; the actual box is printed and
goes into the file name).  With --aoi and no --fps the frame rate is set to the AOI's maximum.  Gain boost is always off.

Exposure in ms (-e, default 20), master gain 0-100 (-g, default 0), auto gain/exposure OFF.
Frames are saved raw (no flip, no stretch); --stretch is display-only, like grab_basler.py.
"""
import argparse
import csv
import os
import signal
import sys
import time
from datetime import datetime, timezone

import cv2                       # import before anything else that drags in libstdc++
import numpy as np
from pyueye import ueye

_GPS_UNIX_OFFSET = 315964800 - 18   # Unix -> GPS seconds (18 leap seconds)


def gps_now():
    return int(time.time()) - _GPS_UNIX_OFFSET


def _u8(x):
    v = getattr(x, "value", x)
    return v[0] if isinstance(v, (bytes, bytearray)) else int(v)


def chk(ret, what):
    if ret != ueye.IS_SUCCESS:
        raise RuntimeError(f"{what} failed: uEye error {ret}")
    return ret


def display_stretch(img, lo=1, hi=99):
    p_lo, p_hi = np.percentile(img, (lo, hi))
    if p_hi <= p_lo:
        return img
    out = (img.astype(np.float32) - p_lo) * (255.0 / (p_hi - p_lo))
    return np.clip(out, 0, 255).astype(np.uint8)


class SideCam:
    def __init__(self, cam_id=0, aoi=None):
        self.h = ueye.HIDS(cam_id)
        chk(ueye.is_InitCamera(self.h, None), "is_InitCamera")
        self.sinfo = ueye.SENSORINFO()
        chk(ueye.is_GetSensorInfo(self.h, self.sinfo), "is_GetSensorInfo")
        self.cinfo = ueye.CAMINFO()
        chk(ueye.is_GetCameraInfo(self.h, self.cinfo), "is_GetCameraInfo")
        self.W = int(self.sinfo.nMaxWidth)
        self.H = int(self.sinfo.nMaxHeight)
        chk(ueye.is_SetColorMode(self.h, ueye.IS_CM_MONO8), "is_SetColorMode")
        chk(ueye.is_SetDisplayMode(self.h, ueye.IS_SET_DM_DIB), "is_SetDisplayMode")
        self.X0 = self.Y0 = 0
        if aoi:                                     # hardware AOI, full-frame px, snapped down to the sensor grid
            pinc, sinc, smin = ueye.IS_POINT_2D(), ueye.IS_SIZE_2D(), ueye.IS_SIZE_2D()
            chk(ueye.is_AOI(self.h, ueye.IS_AOI_IMAGE_GET_POS_INC, pinc, ueye.sizeof(pinc)), "AOI pos inc")
            chk(ueye.is_AOI(self.h, ueye.IS_AOI_IMAGE_GET_SIZE_INC, sinc, ueye.sizeof(sinc)), "AOI size inc")
            chk(ueye.is_AOI(self.h, ueye.IS_AOI_IMAGE_GET_SIZE_MIN, smin, ueye.sizeof(smin)), "AOI size min")
            x, y, w, h = aoi
            w = max(int(smin.s32Width), w - w % max(int(sinc.s32Width), 1))
            h = max(int(smin.s32Height), h - h % max(int(sinc.s32Height), 1))
            x -= x % max(int(pinc.s32X), 1)
            y -= y % max(int(pinc.s32Y), 1)
            if x < 0 or y < 0 or x + w > self.W or y + h > self.H:
                ueye.is_ExitCamera(self.h)
                raise ValueError(f"AOI {x},{y},{w},{h} is outside the {self.W}x{self.H} sensor")
            self.X0, self.Y0, self.W, self.H = x, y, w, h
        rect = ueye.IS_RECT()
        rect.s32X, rect.s32Y, rect.s32Width, rect.s32Height = self.X0, self.Y0, self.W, self.H
        chk(ueye.is_AOI(self.h, ueye.IS_AOI_IMAGE_SET_AOI, rect, ueye.sizeof(rect)), "is_AOI")
        ueye.is_SetGainBoost(self.h, ueye.IS_SET_GAINBOOST_OFF)     # not chk'd: unsupported on some sensors
        # auto features off: we want the raw, repeatable exposure
        z = ueye.double(0)
        for p in (ueye.IS_SET_ENABLE_AUTO_GAIN, ueye.IS_SET_ENABLE_AUTO_SHUTTER,
                  ueye.IS_SET_ENABLE_AUTO_FRAMERATE):
            ueye.is_SetAutoParameter(self.h, p, z, ueye.double(0))
        self.mem = ueye.c_mem_p()
        self.mem_id = ueye.int()
        chk(ueye.is_AllocImageMem(self.h, self.W, self.H, 8, self.mem, self.mem_id), "is_AllocImageMem")
        chk(ueye.is_SetImageMem(self.h, self.mem, self.mem_id), "is_SetImageMem")
        self.pitch = ueye.INT()
        chk(ueye.is_GetImageMemPitch(self.h, self.pitch), "is_GetImageMemPitch")

    # ---- settings ----
    def set_fps(self, fps):
        new = ueye.double()
        chk(ueye.is_SetFrameRate(self.h, ueye.double(fps), new), "is_SetFrameRate")
        return float(new.value)

    def set_exposure_ms(self, ms):
        e = ueye.double(ms)
        chk(ueye.is_Exposure(self.h, ueye.IS_EXPOSURE_CMD_SET_EXPOSURE, e, ueye.sizeof(e)), "set exposure")
        return self.get_exposure_ms()

    def get_exposure_ms(self):
        e = ueye.double()
        chk(ueye.is_Exposure(self.h, ueye.IS_EXPOSURE_CMD_GET_EXPOSURE, e, ueye.sizeof(e)), "get exposure")
        return float(e.value)

    def exposure_range_ms(self):
        r = (ueye.double * 3)()
        chk(ueye.is_Exposure(self.h, ueye.IS_EXPOSURE_CMD_GET_EXPOSURE_RANGE, r, ueye.sizeof(r)), "exposure range")
        return [float(x) for x in r]

    def set_gain(self, g):
        chk(ueye.is_SetHardwareGain(self.h, int(g), ueye.IS_IGNORE_PARAMETER, ueye.IS_IGNORE_PARAMETER,
                                    ueye.IS_IGNORE_PARAMETER), "is_SetHardwareGain")
        return int(ueye.is_SetHardwareGain(self.h, ueye.IS_GET_MASTER_GAIN, ueye.IS_IGNORE_PARAMETER,
                                           ueye.IS_IGNORE_PARAMETER, ueye.IS_IGNORE_PARAMETER))

    def pixel_clock(self):
        pc = ueye.UINT()
        chk(ueye.is_PixelClock(self.h, ueye.IS_PIXELCLOCK_CMD_GET, pc, ueye.sizeof(pc)), "pixel clock get")
        rng = (ueye.UINT * 3)()
        chk(ueye.is_PixelClock(self.h, ueye.IS_PIXELCLOCK_CMD_GET_RANGE, rng, ueye.sizeof(rng)), "pixel clock range")
        return int(pc.value), [int(x) for x in rng]

    def set_pixel_clock(self, mhz):
        pc = ueye.UINT(int(mhz))
        chk(ueye.is_PixelClock(self.h, ueye.IS_PIXELCLOCK_CMD_SET, pc, ueye.sizeof(pc)), "pixel clock set")
        return self.pixel_clock()[0]

    def gain_boost(self):
        return int(ueye.is_SetGainBoost(self.h, ueye.IS_GET_GAINBOOST))    # 0 = off

    def fps_range(self):
        """(min, max) frame rate for the current AOI and pixel clock."""
        tmin, tmax, tinc = ueye.double(), ueye.double(), ueye.double()
        chk(ueye.is_GetFrameTimeRange(self.h, tmin, tmax, tinc), "is_GetFrameTimeRange")
        return 1.0 / float(tmax.value), 1.0 / float(tmin.value)

    def image_info(self):
        """(camera frame number, device timestamp in 0.1 us ticks) of the frame in the buffer; (-1, -1) if unavailable.
        A jump in the frame number between CSV rows = frames the host loop missed."""
        ii = ueye.UEYEIMAGEINFO()
        if ueye.is_GetImageInfo(self.h, self.mem_id, ii, ueye.sizeof(ii)) != ueye.IS_SUCCESS:
            return -1, -1
        return int(ii.u64FrameNumber), int(ii.u64TimestampDevice)

    def frame_rate(self):
        f = ueye.double()
        chk(ueye.is_SetFrameRate(self.h, ueye.IS_GET_FRAMERATE, f), "get frame rate")
        return float(f.value)

    def info(self):
        s, c = self.sinfo, self.cinfo
        d = {
            "model": bytes(s.strSensorName).decode(errors="replace").strip("\x00"),
            "serial": bytes(c.SerNo).decode(errors="replace").strip("\x00"),
            "vendor_id_string": bytes(c.ID).decode(errors="replace").strip("\x00"),
            "firmware_version": bytes(c.Version).decode(errors="replace").strip("\x00"),
            "date": bytes(c.Date).decode(errors="replace").strip("\x00"),
            "sensor_w_h": (int(s.nMaxWidth), int(s.nMaxHeight)),
            "aoi_x_y_w_h": (self.X0, self.Y0, self.W, self.H),
            "gain_boost(0=off)": self.gain_boost(),
            "frame_rate_range(min,max)": self.fps_range(),
            "pixel_um": int(s.wPixelSize) / 100.0,
            "global_shutter": bool(s.bGlobShutter),
            "colour_mode": _u8(s.nColorMode),
            "pitch_bytes": int(self.pitch.value),
            "exposure_ms": self.get_exposure_ms(),
            "exposure_range_ms(min,max,inc)": self.exposure_range_ms(),
            "pixel_clock_MHz(now,[min,max,inc])": self.pixel_clock(),
            "frame_rate_set": self.frame_rate(),
        }
        return d

    # ---- frames ----
    transfer_errors = 0

    def grab(self, retries=5):
        """One frame. uEye 178 = IS_TRANSFER_ERROR (USB bandwidth, seen at pixel clock 43 MHz on the
        USB 2.0 hub); counted in self.transfer_errors and retried, so a recording survives a hiccup."""
        for i in range(retries):
            r = ueye.is_FreezeVideo(self.h, ueye.IS_WAIT)
            if r == ueye.IS_SUCCESS:
                break
            self.transfer_errors += 1
            if i == retries - 1:
                chk(r, "is_FreezeVideo")
        a = ueye.get_data(self.mem, self.W, self.H, 8, self.pitch, copy=True)
        return np.reshape(a, (self.H, int(self.pitch.value)))[:, :self.W].copy()

    def start_stream(self):
        """Continuous free-run capture; grab_stream() then returns each new frame as it lands."""
        chk(ueye.is_EnableEvent(self.h, ueye.IS_SET_EVENT_FRAME), "is_EnableEvent")
        chk(ueye.is_CaptureVideo(self.h, ueye.IS_DONT_WAIT), "is_CaptureVideo")
        self._streaming = True

    def grab_stream(self, timeout_ms=2000, retries=5):
        for i in range(retries):
            r = ueye.is_WaitEvent(self.h, ueye.IS_SET_EVENT_FRAME, timeout_ms)
            if r == ueye.IS_SUCCESS:
                break
            self.transfer_errors += 1
            if i == retries - 1:
                chk(r, "is_WaitEvent(FRAME)")
        a = ueye.get_data(self.mem, self.W, self.H, 8, self.pitch, copy=True)
        return np.reshape(a, (self.H, int(self.pitch.value)))[:, :self.W].copy()

    _streaming = False

    def close(self):
        try:
            if self._streaming:
                ueye.is_StopLiveVideo(self.h, ueye.IS_FORCE_VIDEO_STOP)
                ueye.is_DisableEvent(self.h, ueye.IS_SET_EVENT_FRAME)
            ueye.is_FreeImageMem(self.h, self.mem, self.mem_id)
        finally:
            ueye.is_ExitCamera(self.h)


def stats(img):
    p = np.percentile(img, (1, 50, 99, 99.9))
    return (f"min {img.min()} p1 {p[0]:.0f} median {p[1]:.0f} p99 {p[2]:.0f} p99.9 {p[3]:.0f} max {img.max()} "
            f"mean {img.mean():.1f}  saturated(>=254) {int((img >= 254).sum())} px")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["info", "snap", "live", "record"])
    ap.add_argument("-e", "--exposure", type=float, default=20.0, help="exposure, ms (default 20)")
    ap.add_argument("-g", "--gain", type=int, default=0, help="master gain 0-100 (default 0)")
    ap.add_argument("--pixel-clock", type=int, default=None, help="pixel clock, MHz (camera range printed by info); higher = faster frames")
    ap.add_argument("--fps", type=float, default=None, help="frame rate request (record/live); default: camera max")
    ap.add_argument("-t", "--seconds", type=float, default=None, help="record/live: stop after this long (s)")
    ap.add_argument("-o", "--outdir", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "side_camera", "snaps"))
    ap.add_argument("--stretch", action="store_true", help="display-only percentile stretch (live)")
    ap.add_argument("--roi", default=None, help="live: show only x,y,w,h (full-frame px); or drag a box with the mouse, 'r' resets")
    ap.add_argument("--zoom", type=float, default=0, help="live: display scale factor for the ROI; 0 (default) = fit the ROI to ~900x800 on screen")
    ap.add_argument("--aoi", default=None, help="hardware AOI x,y,w,h in full-frame px (snapped to the sensor grid); "
                    "frames, files and the live view are then AOI-sized. Without --fps the frame rate goes to the AOI's max")
    ap.add_argument("--tag", default="", help="extra text in the file name (e.g. nd1_on)")
    args = ap.parse_args()

    cam = SideCam(aoi=tuple(int(v) for v in args.aoi.split(",")) if args.aoi else None)
    stop = {"flag": False}
    signal.signal(signal.SIGINT, lambda *a: stop.__setitem__("flag", True))
    signal.signal(signal.SIGTERM, lambda *a: stop.__setitem__("flag", True))
    try:
        if args.pixel_clock:
            print(f"pixel clock set -> {cam.set_pixel_clock(args.pixel_clock)} MHz")
        if args.aoi:
            print(f"hardware AOI x,y,w,h = {cam.X0},{cam.Y0},{cam.W},{cam.H}; frame rate range "
                  f"{cam.fps_range()[0]:.2f}-{cam.fps_range()[1]:.2f} fps")
        if args.fps or args.aoi:
            print(f"frame rate set -> {cam.set_fps(args.fps or cam.fps_range()[1]):.2f} fps")

        if args.mode == "info":      # after pixel clock / AOI / fps, so the ranges are the ones for those settings
            for k, v in cam.info().items():
                print(f"  {k:38s} {v}")
            return

        exp = cam.set_exposure_ms(args.exposure)
        gain = cam.set_gain(args.gain)
        print(f"exposure {exp:.3f} ms (requested {args.exposure}), gain {gain}, frame rate {cam.frame_rate():.2f} fps, "
              f"pixel clock {cam.pixel_clock()[0]} MHz, {cam.W}x{cam.H} Mono8, gain boost {cam.gain_boost()} (0 = off)")
        os.makedirs(args.outdir, exist_ok=True)
        tag = f"_{args.tag}" if args.tag else ""
        if args.aoi:
            tag += f"_aoi{cam.X0}_{cam.Y0}_{cam.W}x{cam.H}"

        def save_png(img):
            fn = os.path.join(args.outdir, f"side_gps{gps_now()}{tag}_e{exp:g}ms_g{gain}.png")
            cv2.imwrite(fn, img)
            print(f"saved {fn}\n  {stats(img)}")
            return fn

        if args.mode == "snap":
            for _ in range(3):    # a new exposure only takes effect two FreezeVideo frames later (M, 2026-11-17)
                cam.grab()
            save_png(cam.grab())
            return

        if args.mode == "live":
            print("live: 'q' quits, 's' saves a raw full-frame PNG, drag a box to zoom in, 'r' resets the zoom,\n"
                  "      '+'/'-' exposure x2 / /2, ']'/'[' gain +10 / -10")
            roi = {"box": tuple(int(v) for v in args.roi.split(",")) if args.roi else None, "drag": None}
            win = "side camera (raw)" if not args.stretch else "side camera (stretched, display only)"
            cv2.namedWindow(win)

            def on_mouse(ev, x, y, flags, _):
                # mouse coords are in display px; map back to full-frame px through the current ROI/zoom
                bx, by, bw, bh = roi["box"] or (0, 0, cam.W, cam.H)
                sc = zoom_for(bw, bh) if roi["box"] else 1.0
                fx, fy = int(bx + x / sc), int(by + y / sc)
                if ev == cv2.EVENT_LBUTTONDOWN:
                    roi["drag"] = (fx, fy)
                elif ev == cv2.EVENT_LBUTTONUP and roi["drag"]:
                    x0, y0 = roi["drag"]; roi["drag"] = None
                    x1, y1 = sorted((x0, fx)), sorted((y0, fy))
                    if x1[1] - x1[0] > 10 and y1[1] - y1[0] > 10:
                        roi["box"] = (x1[0], y1[0], x1[1] - x1[0], y1[1] - y1[0])
                        print(f"ROI set: --roi {roi['box'][0]},{roi['box'][1]},{roi['box'][2]},{roi['box'][3]}")
            def zoom_for(bw, bh):
                return args.zoom if args.zoom else max(1.0, min(900 / bw, 800 / bh))
            cv2.setMouseCallback(win, on_mouse)
            cam.start_stream()
            n, t0 = 0, time.time()
            while not stop["flag"]:
                img = cam.grab_stream()
                n += 1
                view = img
                if roi["box"]:
                    bx, by, bw, bh = roi["box"]
                    view = img[by:by + bh, bx:bx + bw]
                    sc = zoom_for(bw, bh)
                    if sc != 1.0:
                        view = cv2.resize(view, None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST)
                show = display_stretch(view) if args.stretch else view.copy()
                label = (f"exp {exp:.3g} ms gain {gain}  " + stats(view if roi["box"] else img)
                         + (f"  ROI {roi['box']}" if roi["box"] else ""))
                cv2.putText(show, label, (8, show.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.45, 255, 1)
                cv2.imshow(win, show)
                k = cv2.waitKey(1) & 0xFF
                if k == ord("q") or (args.seconds and time.time() - t0 >= args.seconds):
                    break
                if k == ord("s"):
                    save_png(img)
                if k == ord("r"):
                    roi["box"] = None
                if k in (ord("+"), ord("="), ord("-")):
                    lo, hi, _ = cam.exposure_range_ms()
                    exp = cam.set_exposure_ms(min(hi, max(lo, exp * (2 if k != ord("-") else 0.5))))
                    print(f"exposure -> {exp:.3f} ms")
                if k in (ord("]"), ord("[")):
                    gain = cam.set_gain(min(100, max(0, gain + (10 if k == ord("]") else -10))))
                    print(f"gain -> {gain}")
            print(f"{n} frames in {time.time()-t0:.1f} s = {n/max(time.time()-t0,1e-9):.1f} fps")
            cv2.destroyAllWindows()
            return

        # record
        fps = cam.frame_rate()
        gps0 = gps_now()
        base = os.path.join(args.outdir, f"side_gps{gps0}{tag}")
        w = cv2.VideoWriter(base + ".avi", cv2.VideoWriter_fourcc(*"FFV1"), fps, (cam.W, cam.H), isColor=False)
        codec = "FFV1 (lossless Mono8)"
        if not w.isOpened():
            w.release()
            w = cv2.VideoWriter(base + ".avi", cv2.VideoWriter_fourcc(*"MJPG"), fps, (cam.W, cam.H), isColor=True)
            codec = "MJPG (lossy fallback)"
        if not w.isOpened():
            sys.exit("VideoWriter failed to open")
        print(f"recording {base}.avi  {codec} at {fps:.2f} fps nominal; sidecar {base}.csv; Ctrl-C stops")
        cam.start_stream()
        n, t0 = 0, time.time()
        with open(base + ".csv", "w", newline="") as f:
            cw = csv.writer(f)
            cw.writerow(["frame_index", "host_time", "gps_frac", "cam_frame", "cam_ticks_100ns"])
            while not stop["flag"]:
                img = cam.grab_stream()
                ht = time.time()
                cf, ct = cam.image_info()
                w.write(img if codec.startswith("FFV1") else cv2.cvtColor(img, cv2.COLOR_GRAY2BGR))
                cw.writerow([n, f"{ht:.6f}", f"{ht - _GPS_UNIX_OFFSET:.6f}", cf, ct])
                n += 1
                if args.seconds and ht - t0 >= args.seconds:
                    break
        w.release()
        dt = time.time() - t0
        print(f"stopped: {n} frames in {dt:.1f} s = {n/max(dt,1e-9):.2f} fps achieved; "
              f"{cam.transfer_errors} USB transfer errors (retried)")
    finally:
        cam.close()


if __name__ == "__main__":
    main()
