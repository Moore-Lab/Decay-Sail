"""Angle from LES with an extended Kalman filter: state (theta, omega), one measurement z = PIT+YAW (they are 0.98
correlated, so one signal) = M(theta) + noise, M = harmonic map fitted on a training coast. Block-mean decimation
(lag dec/2 samples). Scored against the tracker. Causal, a few multiply-adds per cycle: realisable in a front-end block.
usage: python3 ekf.py TRAIN TEST [dec] [sigma_a rad/s^2] [K]"""
import sys, numpy as np, les_common as L, fit_offset as F, invert as I

def dmap(th, C, K):
    """M(theta) and dM/dtheta for one combined channel."""
    k = np.arange(1, K + 1)
    c, s = np.cos(np.outer(th, k)), np.sin(np.outer(th, k))
    a, b = C[1::2], C[2::2]
    return C[0] + c @ a + s @ b, (-s * k) @ a + (c * k) @ b

def blockmean(x, d):
    n = len(x) // d * d; return x[:n].reshape(-1, d).mean(1)

def ekf(z, dt, C, K, R, th0, w0, sa):
    th, w = th0, w0; P = np.diag([np.radians(5) ** 2, 0.05 ** 2])
    Fm = np.array([[1, dt], [0, 1]]); Q = sa ** 2 * np.array([[dt ** 4 / 4, dt ** 3 / 2], [dt ** 3 / 2, dt ** 2]])
    out = np.empty(len(z)); wout = np.empty(len(z))
    for i in range(len(z)):
        th, w = th + w * dt, w; P = Fm @ P @ Fm.T + Q
        m, dm = dmap(np.array([th]), C, K); m, dm = m[0], dm[0]
        H = np.array([dm, 0.0]); S = H @ P @ H + R; G = P @ H / S
        r = z[i] - m; th += G[0] * r; w += G[1] * r
        P = (np.eye(2) - np.outer(G, H)) @ P
        out[i] = th; wout[i] = w
    return out, wout

def run(tr, te, dec=8, sa=3.0, K=8, quiet=False):
    o_tr = F.run(tr, chans=('PIT',))['PIT'][0]; o_te = o_tr if te == tr else F.run(te, chans=('PIT',))['PIT'][0]
    tf, X, tt, tu = I.load(tr, o_tr)
    zt = blockmean(X.sum(1), dec); tft = blockmean(tf, dec)
    th = np.interp(tft + o_tr, tt, tu); A = F.design(th, K)
    C = np.linalg.lstsq(A, zt, rcond=None)[0]; R = (zt - A @ C).var()
    tf2, X2, tt2, tu2 = I.load(te, o_te)
    z = blockmean(X2.sum(1), dec); t2 = blockmean(tf2, dec)
    ref = np.interp(t2 + o_te, tt2, tu2); dt = dec / L.FS
    w0 = (ref[20] - ref[0]) / (t2[20] - t2[0])
    est, w = ekf(z, dt, C, K, R, ref[0], w0, sa)
    e = np.degrees(est - ref)[int(5 / dt):]; b = np.median(e); e = e - b
    msg = (f'train {tr} test {te} K {K} dec {dec} ({L.FS/dec:.0f} Hz) sa {sa}: R2_map {1-R/zt.var():.3f}; err bias {b:+.2f} deg, '
           f'rms {e.std():.2f}, p95 {np.percentile(abs(e),95):.2f}, max {abs(e).max():.1f}; |err|>22.5 deg {np.mean(abs(e)>22.5)*100:.2f} %')
    if not quiet: print(msg)
    np.savez(f'ekf_{tr}_{te}.npz', t=t2, est=est, ref=ref, w=w)
    return msg, e

if __name__ == '__main__':
    a = sys.argv; run(a[1], a[2], *(int(a[3]),) if len(a) > 3 else (), **({'sa': float(a[4])} if len(a) > 4 else {}), **({'K': int(a[5])} if len(a) > 5 else {}))
