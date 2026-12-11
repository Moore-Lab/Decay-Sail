"""EKF v2: dynamics include the trap, theta'' = alpha(theta) - c*omega, alpha fitted (harmonics of theta) from the
tracker on the training coast. Measurement z = PIT+YAW = M(theta) + noise. Errors scored modulo 180 deg (LES is
mostly 2f; the push is 45-deg periodic, so a 180-deg branch is harmless) and also raw.
usage: python3 ekf2.py TRAIN TEST [dec] [sa] [Kmap] [Rscale]"""
import sys, numpy as np, les_common as L, fit_offset as F, invert as I, ekf as E
KA = 6
def fit_alpha(t, thu, K=KA):
    # smooth theta with a local cubic fit over 0.2 s to get omega, alpha
    from numpy.polynomial import polynomial as P
    dt = np.median(np.diff(t)); h = int(0.1 / dt)
    w = np.full(len(t), np.nan); a = np.full(len(t), np.nan)
    for i in range(h, len(t) - h, 2):
        s = slice(i - h, i + h + 1); c = P.polyfit(t[s] - t[i], thu[s], 3); w[i], a[i] = c[1], 2 * c[2]
    m = np.isfinite(a); th = thu[m] % (2 * np.pi)
    A = np.c_[F.design(th, K), w[m]]                        # alpha = harmonics(theta) + (-c)*omega
    co = np.linalg.lstsq(A, a[m], rcond=None)[0]
    r = a[m] - A @ co
    return co, r.std(), 1 - r.var() / a[m].var()

def alpha(th, co, K=KA):
    return (F.design(np.atleast_1d(th), K) @ co[:-1])[0], co[-1]

def dalpha(th, co, K=KA):
    k = np.arange(1, K + 1); a, b = co[1:-1:2], co[2:-1:2]
    return (-np.sin(k * th) * k) @ a + (np.cos(k * th) * k) @ b

def ekf2(z, dt, C, K, R, th0, w0, sa, co):
    th, w = th0, w0; P = np.diag([np.radians(5) ** 2, 0.05 ** 2])
    Q = sa ** 2 * np.array([[dt ** 4 / 4, dt ** 3 / 2], [dt ** 3 / 2, dt ** 2]])
    out = np.empty(len(z)); wo = np.empty(len(z))
    for i in range(len(z)):
        al, mc = alpha(th, co); acc = al + mc * w
        Fm = np.array([[1, dt], [dalpha(th, co) * dt, 1 + mc * dt]])
        th, w = th + w * dt + 0.5 * acc * dt * dt, w + acc * dt
        P = Fm @ P @ Fm.T + Q
        m, dm = E.dmap(np.array([th]), C, K); m, dm = m[0], dm[0]
        H = np.array([dm, 0.0]); S = H @ P @ H + R; G = P @ H / S
        r = z[i] - m; th += G[0] * r; w += G[1] * r; P = (np.eye(2) - np.outer(G, H)) @ P
        out[i] = th; wo[i] = w
    return out, wo

def score(est, ref, dt, skip=5):
    e = np.degrees(est - ref)[int(skip / dt):]
    raw = e - np.median(e)
    m180 = (e + 90) % 180 - 90; m180 = (m180 - np.median(m180) + 90) % 180 - 90
    return raw, m180

def run(tr, te, dec=8, sa=1.0, K=8, Rs=1.0, quiet=False):
    o_tr = F.run(tr, chans=('PIT',))['PIT'][0]; o_te = o_tr if te == tr else F.run(te, chans=('PIT',))['PIT'][0]
    tf, X, tt, tu = I.load(tr, o_tr)
    zt = E.blockmean(X.sum(1), dec); tft = E.blockmean(tf, dec)
    th = np.interp(tft + o_tr, tt, tu); A = F.design(th, K)
    C = np.linalg.lstsq(A, zt, rcond=None)[0]; R = (zt - A @ C).var() * Rs
    m = (tt > tft[0] + o_tr) & (tt < tft[-1] + o_tr)
    co, ares, ar2 = fit_alpha(tt[m], tu[m])
    tf2, X2, tt2, tu2 = I.load(te, o_te)
    z = E.blockmean(X2.sum(1), dec); t2 = E.blockmean(tf2, dec)
    ref = np.interp(t2 + o_te, tt2, tu2); dt = dec / L.FS
    w0 = (ref[20] - ref[0]) / (t2[20] - t2[0])
    if np.sign(w0) != np.sign(np.mean(np.diff(th))):   # other direction: trap as function of theta is the same; damping sign flips with omega: fine
        pass
    est, w = ekf2(z, dt, C, K, R, ref[0], w0, sa, co)
    raw, m180 = score(est, ref, dt)
    msg = (f'{tr}->{te} dec {dec} sa {sa} K {K} Rs {Rs}: map R2 {1-(zt-A@C).var()/zt.var():.3f}, trap-fit R2 {ar2:.2f}; '
           f'mod-180 rms {m180.std():.2f} deg, p95 {np.percentile(abs(m180),95):.2f}, max {abs(m180).max():.1f}, '
           f'>22.5: {np.mean(abs(m180)>22.5)*100:.2f} %; raw 180-slips {np.sum(abs(np.diff(np.round(raw/180)))>0)}')
    if not quiet: print(msg)
    np.savez(f'ekf2_{tr}_{te}.npz', t=t2, est=est, ref=ref, w=w)
    return msg

if __name__ == '__main__':
    a = sys.argv
    run(a[1], a[2], int(a[3]) if len(a) > 3 else 8, float(a[4]) if len(a) > 4 else 1.0,
        int(a[5]) if len(a) > 5 else 8, float(a[6]) if len(a) > 6 else 1.0)
