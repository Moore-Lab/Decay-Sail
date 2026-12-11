"""Fit the FE->host time offset for one coast by regressing LES on harmonics of the tracker angle (scan offset)."""
import sys, numpy as np, les_common as L
K = 6
def design(th, K=K):
    cols = [np.ones_like(th)]
    for k in range(1, K + 1): cols += [np.cos(k * th), np.sin(k * th)]
    return np.array(cols).T

def r2_at(off, tf, x, th_t, th_u):
    th = np.interp(tf + off, th_t, th_u)
    A = design(th); c, *_ = np.linalg.lstsq(A, x, rcond=None)
    r = x - A @ c
    return 1 - r.var() / x.var(), c

def run(name, off0=None, span=8.0, chans=('PIT', 'YAW')):
    row = [r for r in L.series() if r['name'] == name][0]
    h0, h1 = L.coast_window(row, pad=20)
    if off0 is None:   # centre the scan on the drifting FE clock (FE gains ~1.23 ms/s; O01 offset 315945996.912)
        off0 = 315945996.912 - 1.233e-3 * (h0 - 1796419363.672)
    span = 2.0
    t, a, n = L.tracker()
    m = (t > h0 - 30) & (t < h1 + 30)
    th_t, th_u = t[m], np.unwrap(np.radians(a[m]))
    out = {}
    for ch in chans:
        tf, x = L.les(ch, h0 - off0, h1 - off0)
        tf, x = tf[::8], x[::8]                        # 128 Hz is plenty for the scan
        best = None
        for step in (0.05, 0.002):
            grid = np.arange(-span, span, step) + (0 if best is None else best[0] - off0)
            sc = [r2_at(off0 + g, tf, x, th_t, th_u)[0] for g in grid]
            j = int(np.argmax(sc)); best = (off0 + grid[j], sc[j]); span = 0.1
        span = 2.0
        out[ch] = best
        print(f'{name} {ch}: offset host-FE = {best[0]:.3f} s, R2 = {best[1]:.3f}, f~{np.diff(th_u[[0,-1]])[0]/(2*np.pi)/(th_t[-1]-th_t[0]):.3f} Hz')
    return out

if __name__ == '__main__':
    for nm in sys.argv[1:]: run(nm)
