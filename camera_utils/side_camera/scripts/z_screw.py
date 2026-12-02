#!/usr/bin/env python3
"""Fixed-screw reference for the side-camera z loop (Mac session's method, 2026-12-01). Read-only on the clips.
usage: z_screw.py LOOPDIR     -> appends LOOPDIR/z_screw.csv, one row per clip already in z_loop_log.csv

Screw top edge y: per column x 60-79, rows 30-62, bright->dark midpoint crossing below the brightest row (same
estimator as the R-tab edge), median over columns per frame; then the clip median and six 5 s medians.
Screw right edge x: rows 46-56, dark->bright crossing going right in x 68-90, median over rows per frame; same medians.
Window heights minus screw y use the clip-median screw y. Flags (threshold 0.05 px): within = range of the 5 s
medians of y or x; between = change of the clip median from the previous clip."""
import csv, os, sys
import numpy as np
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from z_clip import crossings
TOP = (30, 62, 60, 80); RIGHT = (46, 56, 68, 90); THR = 0.05; UM = 1000 / 9.3
COLS = ['n', 'clip', 'frames', 'screw_y_px', 'screw_x_px', 'screw_y_5s_range_px', 'screw_x_5s_range_px',
        'screw_y_frame_sd_um', 'd_screw_y_prev_px', 'd_screw_x_prev_px', 'w0_y_minus_screw_px', 'w1_y_minus_screw_px',
        'flag_within', 'flag_between']


def screw(path):
    cap = cv2.VideoCapture(path); Y, X = [], []
    while True:
        chunk = []
        while len(chunk) < 2000:
            ok, f = cap.read()
            if not ok: break
            chunk.append(f[..., 0] if f.ndim == 3 else f)
        if not chunk: break
        A = np.array(chunk, float)
        Y.append(TOP[0] + np.nanmedian(crossings(A[:, TOP[0]:TOP[1], TOP[2]:TOP[3]]), 1))
        P = A[:, RIGHT[0]:RIGHT[1], RIGHT[2]:RIGHT[3]][:, :, ::-1].transpose(0, 2, 1)   # walk leftwards: bright -> dark
        X.append(RIGHT[3] - 1 - np.nanmedian(crossings(P), 1))
    return np.concatenate(Y), np.concatenate(X)


def main():
    d = sys.argv[1]; out = os.path.join(d, 'z_screw.csv')
    log = list(csv.DictReader(open(os.path.join(d, 'z_loop_log.csv'))))
    done = list(csv.DictReader(open(out))) if os.path.exists(out) else []
    have = {r['n'] for r in done}
    prev = (float(done[-1]['screw_y_px']), float(done[-1]['screw_x_px'])) if done else None
    new = not os.path.exists(out)
    with open(out, 'a', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        if new: w.writeheader()
        for r in log:
            if r['n'] in have: continue
            y, x = screw(os.path.join(d, r['clip']))
            import warnings; warnings.simplefilter('ignore')
            seg = np.array_split(np.arange(len(y)), 6)
            y5 = np.array([np.nanmedian(y[s]) for s in seg]); x5 = np.array([np.nanmedian(x[s]) for s in seg])
            ym, xm = float(np.nanmedian(y)), float(np.nanmedian(x))
            dy = np.diff(y); dy = dy[np.isfinite(dy)]
            sd = 1.4826 * np.median(abs(dy - np.median(dy))) / np.sqrt(2) * UM
            ry, rx = np.ptp(y5), np.ptp(x5)
            dpy, dpx = (ym - prev[0], xm - prev[1]) if prev else (np.nan, np.nan)
            rel = lambda k: f'{float(r[k]) - ym:.4f}' if r[k] not in ('', 'nan') else ''
            row = dict(n=r['n'], clip=r['clip'], frames=len(y), screw_y_px=f'{ym:.4f}', screw_x_px=f'{xm:.4f}',
                       screw_y_5s_range_px=f'{ry:.4f}', screw_x_5s_range_px=f'{rx:.4f}', screw_y_frame_sd_um=f'{sd:.1f}',
                       d_screw_y_prev_px=f'{dpy:.4f}', d_screw_x_prev_px=f'{dpx:.4f}',
                       w0_y_minus_screw_px=rel('w0_y_mean_px'), w1_y_minus_screw_px=rel('w1_y_mean_px'),
                       flag_within=int(max(ry, rx) > THR), flag_between=int(prev is not None and max(abs(dpy), abs(dpx)) > THR))
            w.writerow(row); fh.flush(); prev = (ym, xm)
            print(' '.join(f'{k}={v}' for k, v in row.items() if k != 'clip'))


if __name__ == '__main__':
    main()
