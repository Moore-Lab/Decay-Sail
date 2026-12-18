# Offline: how well does a fit of recent tracker frames predict the angle h seconds ahead? (G-b3 feed frames)
# quadratic over 8 frames (govern_feed now) vs linear over N frames; error = predicted - actual tracker angle at t+h.
import sys, glob, numpy as np, pandas as pd
d = sys.argv[1]
lines = [l for l in open(glob.glob(f'{d}/govern_*.csv')[0]) if not l.startswith(('M,', '#'))]
hdr = lines[0].strip().split(','); g = pd.DataFrame([l.rstrip('\n').split(',')[:len(hdr)] for l in lines[1:]], columns=hdr).replace('', np.nan)
for c in ('frame', 'angle', 'ncc'): g[c] = g[c].astype(float)
g = g[g.ncc >= 0.8]; fr = g.frame.values; th = np.degrees(np.unwrap(np.radians(g.angle.values))); T = fr * 0.02
idx = np.arange(40, len(fr) - 20, 3)
for name, n, deg in (('quad 8 (now)', 8, 2), ('lin 8', 8, 1), ('lin 16', 16, 1), ('lin 25', 25, 1)):
    out = []
    for h in (0.09, 0.16, 0.22):
        e = []
        for i in idx:
            x = T[i - n + 1:i + 1] - T[i]; p = np.polyfit(x, th[i - n + 1:i + 1], deg)
            j = np.searchsorted(T, T[i] + h)
            if j < len(T) and abs(T[j] - T[i] - h) < 0.011: e.append(np.polyval(p, h) - th[j])
        e = np.array(e); out.append(f'h {h:.2f}: sd {np.std(e):5.2f} deg')
    print(f'{name:13s}', ' | '.join(out))
# what the block actually does: THETA + OMEGA*h with THETA, OMEGA from the quadratic fit at the frame (no curvature)
out = []
for h in (0.09, 0.16, 0.22):
    e = []
    for i in idx:
        x = T[i - 7:i + 1] - T[i]; p = np.polyfit(x, th[i - 7:i + 1], 2)
        j = np.searchsorted(T, T[i] + h)
        if j < len(T) and abs(T[j] - T[i] - h) < 0.011: e.append(p[2] + p[1] * h - th[j])
    e = np.array(e); out.append(f'h {h:.2f}: sd {np.std(e):5.2f} deg')
print(f'{"block (lin)":13s}', ' | '.join(out))
