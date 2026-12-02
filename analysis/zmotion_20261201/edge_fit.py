#!/usr/bin/env python3
"""Side-camera wing-top height (z) per frame (Mac session, 2026-12-01). Read-only analysis.

Scene (backlit, side camera): the sail wings are dark blocks rising into a bright backlit band; below them a dark
foreground. Per pixel column, the bright->dark crossing below the column's brightest row is either a wing top (wing in that column)
or the foreground edge (no wing). Edge = linear interpolation where the profile crosses the midpoint between the
column's brightest value and the darkest value below it. Columns are classed as wing where the
crossing is more than WING_MARGIN (3.5) px above that column's foreground edge (the column's lowest crossing over the clip;
for < 50 frames one level, the 90th percentile over columns). 11-17: wing tops ~372.5, a fixed edge between the wings 378.4, foreground ~381.
The window must start below any saturated region (else the brightest row is that region, not the band).
Contiguous wing columns form a block (one visible wing). Per frame and block: centre x, width, mean edge height.

usage: python3 edge_fit.py VIDEO_or_PNG [--y0 Y0 --y1 Y1] [--x0 X0 --x1 X1] [--times CSV] [--out OUT_CSV] [--max N]
  y0..y1: rows spanning band (top) to foreground (bottom); x0..x1: column range. Coordinates in the image/AOI.
Height is reported as -(y - y_ref) (up positive; y_ref = 0 without --ref) in px and um (UM_PER_PX, 11-17 scale 9.3 px/mm; re-check after camera moves).
Noise (G1): for each column with a wing in consecutive frames, d = y(n+1) - y(n); per-column noise = sd(d)/sqrt(2),
which overestimates if the wing shape changes between frames (the wing slides ~0.1-0.2 px/frame at 0.48 Hz, D).
"""
import argparse, csv, sys
import numpy as np

UM_PER_PX = 1000 / 9.3
WING_MARGIN = 3.5


def crossings(img, y0, y1, x0, x1):
    """first bright->dark midpoint crossing per column (float row, NaN if none)."""
    P = img[y0:y1, x0:x1].astype(float)
    out = np.full(P.shape[1], np.nan)
    for j in range(P.shape[1]):
        p = P[:, j]; i0 = int(np.argmax(p)); hi = p[i0]; lo = p[i0:].min()
        if hi - lo < 20: continue                         # need contrast
        mid = (hi + lo) / 2
        k = i0 + int(np.argmax(p[i0:] < mid))             # first row below mid after the brightest row
        if k == i0: continue
        a, b = p[k - 1], p[k]
        out[j] = y0 + (k - 1) + (a - mid) / (a - b)       # linear interpolation
    return out


def blocks(isw, xs):
    """contiguous True runs -> list of (start, stop) indices."""
    r, s = [], None
    for i, v in enumerate(np.r_[isw, False]):
        if v and s is None: s = i
        if not v and s is not None: r.append((s, i)); s = None
    return r


def frames(path, nmax):
    if path.lower().endswith(('.png', '.tif', '.bmp')):
        import cv2; yield cv2.imread(path, 0); return
    import cv2
    cap = cv2.VideoCapture(path); n = 0
    if not cap.isOpened():                                # e.g. Mac opencv without FFV1: decode with ffmpeg
        import subprocess, json
        w, h = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                                          '-of', 'json', path], capture_output=True, text=True).stdout)['streams'][0].values()
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE)
        while n < nmax:
            b = p.stdout.read(w * h)
            if len(b) < w * h: break
            yield np.frombuffer(b, np.uint8).reshape(h, w); n += 1
        p.kill(); return
    while n < nmax:
        ok, f = cap.read()
        if not ok: break
        yield f[..., 0] if f.ndim == 3 else f; n += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('--y0', type=int, required=True); ap.add_argument('--y1', type=int, required=True)
    ap.add_argument('--x0', type=int, default=0); ap.add_argument('--x1', type=int, default=None)
    ap.add_argument('--times'); ap.add_argument('--out'); ap.add_argument('--max', type=int, default=10 ** 9)
    ap.add_argument('--split', type=int, help='also report noise separately for columns < and >= this x (two wings)')
    ap.add_argument('--ref', type=int, nargs=4, metavar=('Y0', 'Y1', 'X0', 'X1'),
                    help='fixed hardware reference (12-01 AOI 388,312: the screw top, 30 62 60 80): per frame its edge row '
                         '(median over columns) is written as y_ref, and heights are reported relative to it (camera motion removed)')
    a = ap.parse_args()
    E, sat, nsat, YR = [], 0, 0, []
    for f in frames(a.video, a.max):
        x1 = a.x1 or f.shape[1]; w_ = f[a.y0:a.y1, a.x0:x1]
        E.append(crossings(f, a.y0, a.y1, a.x0, x1)); sat = max(sat, int(w_.max())); nsat += int(w_.max() == 255)
        YR.append(np.nanmedian(crossings(f, *a.ref)) if a.ref else 0.0)
    YR = np.array(YR)
    E = np.array(E); xs = np.arange(a.x0, a.x0 + E.shape[1])
    fg = np.nanmax(E, 0)                                  # foreground edge per column (lowest crossing over the clip)
    if len(E) < 50:                                       # too few frames for wings to clear every column: one level
        fg = np.full(E.shape[1], np.nanpercentile(E, 90))
    W = E < fg - WING_MARGIN
    T = None
    if a.times:
        T = np.array([float(r['host_time']) for r in csv.DictReader(open(a.times))])[:len(E)]
    rows = []
    for n in range(len(E)):
        for (s, e) in blocks(W[n], xs):
            rows.append(dict(frame=n, host_time=T[n] if T is not None else '', x_centre=xs[s:e].mean(), width=e - s,
                             y_edge=np.nanmean(E[n, s:e]), y_ref=YR[n] if a.ref else '',
                             height_um=-(np.nanmean(E[n, s:e]) - YR[n]) * UM_PER_PX))
        rows.append(dict(frame=n, host_time=T[n] if T is not None else '', x_centre='fg', width=int((~W[n]).sum()),
                         y_edge=np.nanmean(E[n, ~W[n]]) if (~W[n]).any() else np.nan, y_ref=YR[n] if a.ref else '', height_um=''))
    print(f'{len(E)} frames, columns {xs[0]}-{xs[-1]}, max pixel in window {sat} (255 = saturated), frames with a 255: {nsat}')
    if a.ref:
        print(f'reference edge row: median {np.nanmedian(YR):.3f}, frame-to-frame {np.nanstd(np.diff(YR)) / np.sqrt(2) * UM_PER_PX:.1f} um')
    print(f'wing columns per frame: median {np.median(W.sum(1)):.0f}, frames with a wing {np.mean(W.any(1)) * 100:.0f} %')
    if len(E) > 1:
        both = W[1:] & W[:-1]; d = (E[1:] - E[:-1])[both]; d = d[np.isfinite(d)]
        dfg = (E[1:] - E[:-1])[(~W[1:]) & (~W[:-1])]
        if d.size > 10:
            nc = np.sqrt(np.median(W.sum(1)[W.any(1)]))
            print(f'wing top frame-to-frame: per column {np.std(d) / np.sqrt(2) * UM_PER_PX:.1f} um '
                  f'(robust {1.4826 * np.median(abs(d - np.median(d))) / np.sqrt(2) * UM_PER_PX:.1f}); '
                  f'block mean ~{np.std(d) / np.sqrt(2) / nc * UM_PER_PX:.1f} um (n={d.size})')
        if a.split is not None:
            DD = E[1:] - E[:-1]
            for lab, cm in (('x < split', xs < a.split), ('x >= split', xs >= a.split)):
                dd = DD[:, cm][both[:, cm]]
                if dd.size > 10:
                    print(f'  {lab}: wing top per column {np.std(dd) / np.sqrt(2) * UM_PER_PX:.1f} um '
                          f'(robust {1.4826 * np.median(abs(dd - np.median(dd))) / np.sqrt(2) * UM_PER_PX:.1f}), n={dd.size}')
        dfg = dfg[np.isfinite(dfg)]
        if dfg.size > 10:
            print(f'foreground edge frame-to-frame: per column {np.std(dfg) / np.sqrt(2) * UM_PER_PX:.1f} um (n={dfg.size})')
    else:
        for r in rows: print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
    if a.out:
        with open(a.out, 'w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        print('->', a.out)


if __name__ == '__main__':
    main()
