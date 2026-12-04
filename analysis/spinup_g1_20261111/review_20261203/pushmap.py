"""Time-resolved push map (accounts for the rotor moving 0-20 deg during a pulse):
theta'' = F_trap(theta) + [pulse on] * S * sum_m (p_m sin(m x) + q_m cos(m x)),  x = theta(t) - s_el, m = 8, 16.
s_A, s_B, s_C = 0, -15, +15 deg (ASSUMED from the 3-phase geometry; both nights' free fits give -14.5..-16.3 / +14.0..+14.8).
Linear in (p8, q8, p16, q16); fitted per night and per level over all pulses of that level. Also work check and injection."""
from integ import *
from checks import sim, r_
rng = np.random.default_rng(2)
SH = {'A': 0.0, 'B': np.deg2rad(-15), 'C': np.deg2rad(15)}

def rows_for(t, th, r, kn, c, W=1.0, ms=(8, 16)):
    w = window(t, th, r.t_on - W, r.t_off + W); tt, y, tau, thu = w
    X, Y = design(w, kn); res = Y - X @ c
    pu = np.clip((np.minimum(tau + H / 2, r.t_off) - np.maximum(tau - H / 2, r.t_on)) / H, 0, 1)
    x = thu - SH[r.el]
    cols = np.vstack([pu * f(m * x) for m in ms for f in (np.sin, np.cos)]).T
    G = cumint(cumint(cols, tau), tau); idx = np.clip(np.round((tt - tau[0]) / H).astype(int), 0, len(tau) - 1); G = G[idx]
    N = np.vstack([np.ones_like(tt), tt - tt[0]]).T; Q, _ = np.linalg.qr(N); G = G - Q @ (Q.T @ G)
    return G, res

def fit_map(blocks):
    G = np.vstack([b[0] for b in blocks]); r = np.concatenate([b[1] for b in blocks])
    q, *_ = np.linalg.lstsq(G, r, rcond=None); return q

def amp(q): return np.sqrt((q ** 2).sum() / 2)   # rms of F over one 45 deg period

res = {}
for n in NIGHTS:
    p = pulses(n); t, th, d = track(n); P, N, info = analyse(n); kn, c = info['knots'], info['c']
    blk = [rows_for(t, th, r, kn, c) for _, r in p.iterrows()]
    # null: fake pulses in quiet windows, random electrode label
    nb = []
    for s in N.t_on[N.kind == 'in'].values:
        r = pd.Series(dict(t_on=s, t_off=s + 0.25, el=rng.choice(list('ABC')))); nb.append(rows_for(t, th, r, kn, c))
    for lvl in (800, 1600, 'null'):
        if lvl == 'null': B = nb; ngrp = 25
        else: B = [b for b, l in zip(blk, p.lvl) if l == lvl]; ngrp = len(B)
        q = fit_map(B)
        if lvl == 'null':   # distribution of amplitudes from random groups of 25 fake pulses
            bs = np.array([amp(fit_map([B[i] for i in rng.choice(len(B), 25, replace=False)])) for _ in range(300)])
            res[(n, lvl)] = (np.median(bs), bs); print('%s null (25 fake pulses): Frms median %.4f (68%% %.4f..%.4f)' % (n, np.median(bs), *np.percentile(bs, [16, 84]))); continue
        bs = np.array([amp(fit_map([B[i] for i in rng.integers(0, len(B), len(B))])) for _ in range(400)])
        res[(n, lvl)] = (amp(q), bs)
        print('%s %5s: P8 %.3f P16 %.3f  Frms %.4f (68%% boot %.4f..%.4f)  n=%d' % (n, lvl, np.hypot(*q[:2]), np.hypot(*q[2:]), amp(q), *np.percentile(bs, [16, 84]), len(B)))
        for e in 'ABC':
            Be = [b for b, l, el in zip(blk, p.lvl, p.el) if l == lvl and el == e]
            if len(Be) >= 6:
                qe = fit_map(Be); be = np.array([amp(fit_map([Be[i] for i in rng.integers(0, len(Be), len(Be))])) for _ in range(300)])
                res[(n, lvl, e)] = (amp(qe), be); print('      %s only (n=%d, 4 par): Frms %.4f (68%% %.4f..%.4f)' % (e, len(Be), amp(qe), *np.percentile(be, [16, 84])))
    # ---- work check: dE = E_after - E_before vs a * (theta_off - theta_on)
    K = len(kn); U = -np.concatenate([[0], np.cumsum((c[:K][1:] + c[:K][:-1]) / 2 * np.diff(kn))])
    w_ = savgol_filter(th, 9, 3, deriv=1, delta=0.02); E = 0.5 * w_ ** 2 + np.interp(th, kn, U)
    aw, af, sw = [], [], []
    for (_, r), (_, pr) in zip(p.iterrows(), P.iterrows()):
        eb = E[(t > r.t_on - 0.6) & (t < r.t_on - 0.06)].mean(); ea = E[(t > r.t_off + 0.06) & (t < r.t_off + 0.6)].mean()
        dth = np.deg2rad(pr.th_off - pr.th_on)
        if abs(dth) > np.deg2rad(8): aw.append((ea - eb) / dth); af.append(pr.a); sw.append(dth)
    aw, af = np.array(aw), np.array(af)
    en = []
    for s in N.t_on[N.kind == 'in'].values:
        en.append(E[(t > s + 0.31) & (t < s + 0.85)].mean() - E[(t > s - 0.6) & (t < s - 0.06)].mean())
    print('%s work check (sweep > 8 deg, n=%d): a_work vs a_fit corr %.3f, slope %.2f, rms a_work %.3f vs a_fit %.3f; null dE rms %.4f rad^2/s^2 (-> a %.3f at 12 deg sweep)' %
          (n, len(aw), np.corrcoef(aw, af)[0, 1], np.polyfit(af, aw, 1)[0], r_(aw), r_(af), r_(en), r_(en) / np.deg2rad(12)))
    if n == '1203':
        from scipy.optimize import least_squares
        for a_inj in (0.04, 0.15):
            rec = []
            for s in N.t_on.values[::9]:
                w = window(t, th, s - 1.0, s + 1.25); tt, y = w[0], w[1]
                fit = least_squares(lambda z: sim(tt, z[0], z[1], kn, c, 0.0, s, s + .25, h=0.004) - y, [y[0], np.polyfit(tt[:6] - tt[0], y[:6], 2)[1]], x_scale=[0.01, 0.01])
                dy = sim(tt, *fit.x, kn, c, a_inj, s, s + .25, h=0.004) - sim(tt, *fit.x, kn, c, 0.0, s, s + .25, h=0.004)
                rec.append(fit_a(window(tt, y + dy, tt[0], tt[-1]), kn, c, s, s + 0.25)[0] - fit_a(w, kn, c, s, s + 0.25)[0])
            print('  injection (nonlinear sim on shooting-fitted quiet windows): injected %.3f -> recovered mean %.4f sd %.4f (n=%d)' % (a_inj, np.mean(rec), np.std(rec), len(rec)))

print('\nnight ratio of push-map amplitude Frms (11-11 / 12-03), 68% bootstrap:')
for key in [(800,), (1600,), (800, 'A'), (800, 'B'), (800, 'C'), (1600, 'A'), (1600, 'B'), (1600, 'C')]:
    a0, b0 = res[('1111',) + key]; a1, b1 = res[('1203',) + key]; m = min(len(b0), len(b1)); rb = b0[:m] / b1[:m]
    print('  %-12s %.2f (%.2f..%.2f)   [95%%: %.2f..%.2f]' % (key, a0 / a1, *np.percentile(rb, [16, 84]), *np.percentile(rb, [2.5, 97.5])))
print('level scaling Frms(1600)/Frms(800):')
for n in NIGHTS:
    a8, b8 = res[(n, 800)]; a16, b16 = res[(n, 1600)]; rb = b16 / b8
    print('  %s %.2f (68%% %.2f..%.2f, 95%% %.2f..%.2f)' % (n, a16 / a8, *np.percentile(rb, [16, 84]), *np.percentile(rb, [2.5, 97.5])))
