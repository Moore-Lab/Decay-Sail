#!/usr/bin/env python3
"""T0: look for the rotor's vertical (z) resonance in existing 425 fps side-camera clips (Mac, 2026-12-04). Read-only.

Per frame: plate top edge (bright strip -> dark plate, AOI 388,312 cols PX0..PX1, rows 50-60; columns covered by a tab dropped)
and the screw top (cols 60-65, rows 38-50). Edge = first bright->dark midpoint crossing per column (as edge_fit.py), median
over columns. Then per clip: Welch PSD of plate, screw and plate - screw; averaged over clips.

usage: python3 fz_sidecam.py OUT_PREFIX CLIP.avi [CLIP.avi ...]
writes OUT_PREFIX_psd.npz (f, mean PSDs, per-clip PSDs) and OUT_PREFIX_series.npz (edge series per clip)
"""
import subprocess, sys
import numpy as np
from scipy.signal import welch

FS = 424.8                     # achieved frame rate (z_film logs)
UM_PER_PX = 1000 / 9.3         # 11-17 scale (A)
PX0, PX1 = 94, 110             # plate-edge columns between the tabs (12-04 clips)


def edge_rows(F, y0, y1, x0, x1):
    """first bright->dark midpoint crossing per frame and column -> (nframes, ncols) float rows, NaN if none."""
    P = F[:, y0:y1, x0:x1].astype(float)
    n, h, w = P.shape
    i0 = P.argmax(1)                                         # brightest row per column
    hi = np.take_along_axis(P, i0[:, None, :], 1)[:, 0]
    rows = np.arange(h)[None, :, None]
    below = rows >= i0[:, None, :]
    lo = np.where(below, P, np.inf).min(1)
    mid = (hi + lo) / 2
    cross = below & (P < mid[:, None, :])
    k = cross.argmax(1)
    ok = cross.any(1) & (k > i0) & (hi - lo > 20)
    k = np.clip(k, 1, h - 1)
    a = np.take_along_axis(P, (k - 1)[:, None, :], 1)[:, 0]
    b = np.take_along_axis(P, k[:, None, :], 1)[:, 0]
    y = y0 + (k - 1) + (a - mid) / np.where(a - b == 0, np.nan, a - b)
    return np.where(ok, y, np.nan)


def read(path):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'gray', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, np.uint8).reshape(-1, 100, 200)


def despike(x, w=41, k=5):
    """NaN where x is > k robust sd from its running median (partial tab in the window)."""
    from scipy.ndimage import median_filter
    i = np.isfinite(x)
    if i.sum() < w: return x
    xf, _ = fill(x)
    r = x - median_filter(xf, w, mode='nearest')
    s = 1.4826 * np.nanmedian(np.abs(r - np.nanmedian(r)))
    return np.where(np.abs(r) > k * s, np.nan, x)


def fill(x):
    """linear interpolation over NaN gaps (tab passes); returns series and fraction filled."""
    bad = ~np.isfinite(x)
    if bad.all(): return x, 1.0
    i = np.arange(len(x))
    x = x.copy(); x[bad] = np.interp(i[bad], i[~bad], x[~bad])
    return x, bad.mean()


def main():
    pre, clips = sys.argv[1], sys.argv[2:]
    S, P, names = {}, {'plate': [], 'screw': [], 'diff': []}, []
    for c in clips:
        F = read(c)
        pl = edge_rows(F, 50, 60, PX0, PX1)
        pl[pl < 54] = np.nan                                  # a tab top in that column (tab tops ~49): not the plate edge
        nval = np.isfinite(pl).sum(1)
        plate = np.where(nval >= 10, np.nanmedian(pl, 1), np.nan)   # need most columns clear of a tab
        plate = despike(plate)
        screw = np.nanmedian(edge_rows(F, 38, 50, 60, 66), 1)
        plate, fp = fill(plate); screw, fs = fill(screw)
        if fp > 0.5 or fs > 0.05:
            print(f'skip {c.split("/")[-1]}: plate gaps {fp:.0%}, screw gaps {fs:.0%}'); continue
        d = plate - screw
        for k, x in (('plate', plate), ('screw', screw), ('diff', d)):
            f, p = welch((x - x.mean()) * UM_PER_PX, FS, nperseg=4096, detrend='linear')
            P[k].append(p)
        S[c.split('/')[-1]] = np.vstack([plate, screw])
        names.append(c.split('/')[-1])
        print(f'{names[-1]}: {len(F)} frames, plate gaps {fp:.0%}, plate sd {np.std(plate) * UM_PER_PX:.1f} um, '
              f'screw sd {np.std(screw) * UM_PER_PX:.1f} um', flush=True)
    np.savez(pre + '_psd.npz', f=f, names=names, **{k: np.array(v) for k, v in P.items()})
    np.savez(pre + '_series.npz', **S)


if __name__ == '__main__':
    main()
