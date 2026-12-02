#!/usr/bin/env python3
"""R-tab top-edge height at fixed rotor angle for one side-camera AOI clip (read-only analysis; 2026-12-01).

    z_clip.py CLIP.avi TRACKER.csv OUTDIR [--n N]

CLIP.avi + CLIP.csv from `side_cam.py record --aoi 388,312,200,100`; TRACKER.csv is the live Basler tracker CSV
(host_time, angle_deg, ncc), only read. Appends one row to OUTDIR/z_loop_log.csv and one row per pass to
OUTDIR/z_loop_passes.csv. Estimator (Mac session's edge_fit.py): per column, the midpoint crossing between the brightest
row and the darkest row below it, window AOI y 42-64; R tab = crossings with 48.5 < y < 52 in x 108-118, >= 3 columns,
per-frame median. Height per pass = mean over rotor angle within +-HALF deg of each window centre.
All positions in AOI px (AOI origin 388,312 full frame); y grows downward; 1 px = 107.5 um (11-17 scale, assumed)."""
import argparse, csv, os, subprocess, warnings
import numpy as np
import cv2

warnings.simplefilter('ignore', RuntimeWarning)
UM = 1000 / 9.3
Y0, Y1, X0, X1 = 42, 64, 108, 119            # crossing window (rows), R-tab columns
YLO, YHI = 48.5, 52.0
BAND = (40, 45, 95, 106)                      # brightness reference y0,y1,x0,x1
SATBOX = (42, 64, 104, 125)                   # "max pixel in the band": the backlit band and edges around the R tab
CENTRES = (69.5, 255.9); HALF = 2.5           # tracker angle of the two window centres (G1), deg
NCC_MIN = 0.62


def crossings(P):
    """P: (n, rows, cols) float. Midpoint crossing below each column's brightest row; nan if contrast < 20."""
    n, R, K = P.shape
    i0 = P.argmax(1)                                              # (n, cols)
    rows = np.arange(R)[None, :, None]
    below = rows >= i0[:, None, :]
    hi = P.max(1); lo = np.where(below, P, np.inf).min(1); mid = (hi + lo) / 2
    under = below & (P < mid[:, None, :])
    k = under.argmax(1)
    ok = under.any(1) & (hi - lo >= 20) & (k > i0)
    kk = np.clip(k, 1, R - 1)
    a = np.take_along_axis(P, (kk - 1)[:, None, :], 1)[:, 0, :]; b = np.take_along_axis(P, kk[:, None, :], 1)[:, 0, :]
    y = (kk - 1) + (a - mid) / np.where(a - b == 0, 1, a - b)
    return np.where(ok, y, np.nan)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip"); ap.add_argument("tracker"); ap.add_argument("outdir"); ap.add_argument("--n", type=int, default=-1)
    ap.add_argument("--save-crossings", action="store_true")
    a = ap.parse_args()
    side = list(csv.DictReader(open(os.path.splitext(a.clip)[0] + ".csv")))
    T = np.array([float(r["host_time"]) for r in side]); cf = np.array([int(r["cam_frame"]) for r in side])
    cap = cv2.VideoCapture(a.clip); E, band, satmax, nsat = [], [], 0, 0
    while True:
        ok, f = cap.read()
        if not ok: break
        g = f[..., 0] if f.ndim == 3 else f
        E.append(crossings(g[None, Y0:Y1, X0:X1].astype(np.float32))[0] + Y0)
        band.append(g[BAND[0]:BAND[1], BAND[2]:BAND[3]].mean()); mx = int(g[SATBOX[0]:SATBOX[1], SATBOX[2]:SATBOX[3]].max())
        satmax = max(satmax, mx); nsat += mx >= 254
    E = np.array(E); band = np.array(band); N = min(len(E), len(T)); E, band, T, cf = E[:N], band[:N], T[:N], cf[:N]
    if a.save_crossings: np.save(os.path.splitext(a.clip)[0] + "_crossings.npy", E)
    m = (E > YLO) & (E < YHI); ncol = m.sum(1)
    with np.errstate(all="ignore"):
        z = np.where(ncol >= 3, np.nanmedian(np.where(m, E, np.nan), 1), np.nan)
    ok = np.isfinite(z)
    d = np.diff(z); d = d[np.isfinite(d)]
    noise = 1.4826 * np.median(abs(d - np.median(d))) / 2 ** 0.5 * UM if d.size > 10 else np.nan
    # tracker rows around the clip: only the tail of the (large, growing) file is read
    tail = subprocess.run(["tail", "-n", "60000", a.tracker], capture_output=True, text=True).stdout.splitlines()
    tr = []
    for line in tail:
        p = line.split(",")
        try:
            t = float(p[1])
            if T[0] - 2 <= t <= T[-1] + 2: tr.append((t, float(p[2]), float(p[4])))
        except (ValueError, IndexError):
            pass
    tr = np.array(tr).reshape(-1, 3)
    log = dict(n=a.n, clip=os.path.basename(a.clip), host_start=f"{T[0]:.3f}", host_end=f"{T[-1]:.3f}", frames=N,
               fps=f"{(N - 1) / (T[-1] - T[0]):.2f}", missed_cam_frames=int((np.diff(cf) - 1).clip(0).sum()), max_pixel_band=satmax, frames_sat_band=nsat,
               band_mean=f"{band.mean():.1f}", rtab_frames_pct=f"{ok.mean() * 100:.1f}", frame_noise_um=f"{noise:.2f}")
    passes = []
    good = tr[tr[:, 2] > NCC_MIN] if len(tr) else tr
    cover = len(good) > 20 and good[0, 0] <= T[0] + 0.1 and good[-1, 0] >= T[-1] - 0.1 and np.diff(good[:, 0]).max() < 0.5
    log.update(tracker_rows=len(tr), tracker_ncc_median=f"{np.median(tr[:, 2]):.3f}" if len(tr) else "", tracker_covers_clip=int(bool(cover)))
    if len(good) > 20:
        U = np.rad2deg(np.interp(T, good[:, 0], np.unwrap(np.deg2rad(good[:, 1]))))
        inside = (T >= good[0, 0]) & (T <= good[-1, 0]); A = U % 360
        log["rotor_hz"] = f"{(U[inside][-1] - U[inside][0]) / 360 / (T[inside][-1] - T[inside][0]):+.4f}"
        fr = np.flatnonzero(ok & inside)
        if len(fr):
            br = np.flatnonzero(np.diff(fr) > 3); st = np.r_[fr[0], fr[br + 1]]; en = np.r_[fr[br], fr[-1]]
            for s, e in zip(st, en):
                if e - s < 10: continue
                mid = (U[s] + U[e]) / 2 % 360
                w = int(np.argmin([abs((mid - c + 180) % 360 - 180) for c in CENTRES])); c = CENTRES[w]
                idx = np.arange(s, e + 1); q = ok[idx] & (abs((A[idx] - c + 180) % 360 - 180) <= HALF)
                rate = (U[e] - U[s]) / 360 / (T[e] - T[s])
                complete = s > fr[0] and e < fr[-1] and s > 0 and e < N - 1            # window fully inside the clip
                passes.append(dict(n=a.n, host_time=f"{T[idx][q].mean():.3f}" if q.any() else f"{T[s]:.3f}", window_deg=c,
                                   frames_centre=int(q.sum()), y_centre_px=f"{z[idx][q].mean():.4f}" if q.sum() >= 2 else "",
                                   band_centre=f"{band[idx][q].mean():.2f}" if q.any() else "", rotor_hz=f"{rate:+.4f}",
                                   angle_first_deg=f"{A[s]:.2f}" if complete else "", angle_last_deg=f"{A[e]:.2f}" if complete else "",
                                   pass_frames=int(e - s + 1)))
    for wi, c in enumerate(CENTRES):
        ys = np.array([float(p["y_centre_px"]) for p in passes if p["window_deg"] == c and p["y_centre_px"]])
        log[f"w{wi}_passes"] = len(ys); log[f"w{wi}_y_mean_px"] = f"{ys.mean():.4f}" if len(ys) else ""
        log[f"w{wi}_y_sd_um"] = f"{ys.std() * UM:.2f}" if len(ys) > 1 else ""
        for key in ("angle_first_deg", "angle_last_deg"):
            v = np.array([float(p[key]) for p in passes if p["window_deg"] == c and p[key]])
            log[f"w{wi}_{key}_median"] = f"{np.median(v):.2f}" if len(v) else ""
    os.makedirs(a.outdir, exist_ok=True)
    for name, rows in (("z_loop_log.csv", [log]), ("z_loop_passes.csv", passes)):
        if not rows: continue
        fn = os.path.join(a.outdir, name); new = not os.path.exists(fn)
        with open(fn, "a", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            if new: w.writeheader()
            w.writerows(rows)
    print(" ".join(f"{k}={v}" for k, v in log.items()))


if __name__ == "__main__":
    main()
