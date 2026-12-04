"""Integral-form (weak-form) fit: theta(t) = th0 + w0 (t-t0) + IInt[F(theta)] - gam*Int[theta-theta(t0)] + a*IInt[pulse].
Linear in everything; no numerical differentiation. F(theta) = hat-function basis (non-parametric trap)."""
from common import *
from scipy.interpolate import CubicSpline
H = 0.002

def window(t, th, t0, t1):
    m = (t >= t0) & (t <= t1); tt, y = t[m], th[m]
    if len(tt) < 0.95 * (t1 - t0) / 0.02 or np.diff(tt).max() > 0.045: return None
    tau = np.arange(tt[0], tt[-1] + H / 2, H); cs = CubicSpline(tt, y); thu = cs(tau)
    return tt, y, tau, thu

def cumint(f, tau):  # cumulative trapezoid along axis 0
    out = np.zeros_like(f); out[1:] = np.cumsum((f[1:] + f[:-1]) / 2, axis=0) * H; return out

def design(win, knots, on=None, off=None):
    tt, y, tau, thu = win
    dk = knots[1] - knots[0]
    B = np.clip(1 - np.abs((thu[:, None] - knots[None, :]) / dk), 0, None)      # hats
    G = cumint(cumint(B, tau), tau)
    D = -cumint((thu - thu[0])[:, None], tau)
    cols = [G, D]
    if on is not None:
        # exact rectangular pulse sampled on the fine grid (edge fractions handled)
        pu = np.clip((np.minimum(tau + H / 2, off) - np.maximum(tau - H / 2, on)) / H, 0, 1)[:, None]
        cols.append(cumint(cumint(pu, tau), tau))
    X = np.hstack(cols)
    idx = np.clip(np.round((tt - tau[0]) / H).astype(int), 0, len(tau) - 1)
    X = X[idx]
    N = np.vstack([np.ones_like(tt), tt - tt[0]]).T                              # nuisance th0, w0
    Q, _ = np.linalg.qr(N)
    P = lambda M: M - Q @ (Q.T @ M)
    return P(X), P(y[:, None])[:, 0]

def fit_F(wins, knots, lam=1e-4):
    XS, YS = zip(*[design(w, knots) for w in wins]); X = np.vstack(XS); Y = np.concatenate(YS)
    K = len(knots)
    R = np.zeros((K - 2, K + 1)); 
    for i in range(K - 2): R[i, i:i + 3] = [1, -2, 1]
    A = np.vstack([X, lam * R]); b = np.concatenate([Y, np.zeros(K - 2)])
    c, *_ = np.linalg.lstsq(A, b, rcond=None)
    return c, np.sqrt(np.mean((Y - X @ c) ** 2))

def fit_a(win, knots, c, on, off):
    X, Y = design(win, knots, on, off)
    r = Y - X[:, :-1] @ c; u = X[:, -1]
    a = (u @ r) / (u @ u); res = r - a * u
    return a, np.sqrt(res @ res / (len(r) - 3) / (u @ u)), np.rad2deg(res.std()), np.rad2deg(r.std())

def analyse(night, shift=0.0, W=1.0, dk_deg=1.5, lam=1e-4, holdout=False, dur_null=0.25):
    p = pulses(night); t, th, d = track(night); t = t - shift
    lo, hi = p.t_on.min(), p.t_off.max()
    swing0 = lo - 2.6 if night == '1111' else t[0] + 0.1   # 11-11: a pump sequence ends ~3 s before the first pulse
    L = 2 * W + dur_null
    # quiet windows: length L, no overlap with any field-on interval (+-0.06 s)
    starts = []
    edges = [swing0] + sorted(sum([[a - 0.06, b + 0.06] for a, b in zip(p.t_on, p.t_off)], [])) + [t[-1] - 0.1]
    for g0, g1 in zip(edges[0::2], edges[1::2]):
        n = int((g1 - g0) // L)
        if n < 1: continue
        pad = (g1 - g0 - n * L) / 2
        starts += [(g0 + pad + i * L, 'in' if lo < g0 + pad + i * L < hi else 'out') for i in range(n)]
    qw = [(window(t, th, s, s + L), s, k) for s, k in starts]; qw = [q for q in qw if q[0] is not None]
    m = (t > swing0) ; kn = np.deg2rad(np.arange(np.rad2deg(th[m].min()) - dk_deg, np.rad2deg(th[m].max()) + 2 * dk_deg, dk_deg))
    train = qw[0::2] if holdout else qw
    c, rms = fit_F([q[0] for q in train], kn, lam)
    rows = []
    for _, r in p.iterrows():
        w = window(t, th, r.t_on - W, r.t_off + W)
        a, ae, res, res0 = fit_a(w, kn, c, r.t_on, r.t_off)
        mid = (r.t_on + r.t_off) / 2
        rows.append(dict(i=r.i, el=r.el, lvl=r.lvl, t_on=r.t_on, dur=r.t_off - r.t_on, a=a, a_err=ae, res_deg=res,
                         th_on=np.rad2deg(np.interp(r.t_on, t, th)), th_mid=np.rad2deg(np.interp(mid, t, th)), th_off=np.rad2deg(np.interp(r.t_off, t, th)),
                         w_mid=np.rad2deg(np.interp(mid + .05, t, th) - np.interp(mid - .05, t, th)) / .1))
    nl = []
    for j, (w, s, k) in enumerate(qw):
        if holdout and j % 2 == 0: continue
        a, ae, res, res0 = fit_a(w, kn, c, s + W, s + W + dur_null)
        nl.append(dict(t_on=s + W, a=a, a_err=ae, res_deg=res, kind=k))
    return pd.DataFrame(rows), pd.DataFrame(nl), dict(knots=kn, c=c, gam=c[len(kn)], rms_deg=np.rad2deg(rms), nq=len(qw))

def summary(P):
    return pd.DataFrame([dict(el=el, lvl=lvl, n=len(g), rms=np.sqrt((g.a ** 2).mean()), maxabs=g.a.abs().max(), mean=g.a.mean())
                         for (el, lvl), g in P.groupby(['el', 'lvl'])])

if __name__ == '__main__':
    pd.set_option('display.width', 250)
    for n in NIGHTS:
        for ho in (False, True):
            P, N, info = analyse(n, holdout=ho)
            print('=====', n, 'holdout' if ho else 'all-quiet', 'gamma %.4f /s  trap-fit rms %.4f deg  quiet windows %d' % (info['gam'], info['rms_deg'], info['nq']))
            for k, g in N.groupby('kind'): print('  null', k, 'n', len(g), 'rms %.4f' % np.sqrt((g.a ** 2).mean()), 'mean %+.4f' % g.a.mean(), 'max|a| %.3f' % g.a.abs().max(), 'res_deg med', round(g.res_deg.median(), 3))
            if not ho:
                P.to_csv(f'pulses_{n}.csv', index=False); N.to_csv(f'null_{n}.csv', index=False)
                print(P.round(3).to_string()); print(summary(P).round(3).to_string())
