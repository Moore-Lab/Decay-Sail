"""Extra checks the brief did not ask for: (1) injection/recovery with a nonlinear simulation,
(2) model-free swing-amplitude change per pulse (no trap model), (3) night ratios with bootstrap, (4) m=8+16 push-map amplitudes."""
from integ import *
rng = np.random.default_rng(1)
r_ = lambda x: np.sqrt(np.mean(np.asarray(x) ** 2))

def sim(tt, th0, w0, kn, c, a, on, off, h=0.002):
    K = len(kn); gam = c[K]
    def f(t, y): return np.array([y[1], np.interp(y[0], kn, c[:K]) - gam * y[1] + (a if on <= t < off else 0.0)])
    T = np.arange(tt[0], tt[-1] + h, h); Y = np.zeros((len(T), 2)); Y[0] = th0, w0
    for i in range(len(T) - 1):
        y = Y[i]; t = T[i]; k1 = f(t, y); k2 = f(t + h / 2, y + h / 2 * k1); k3 = f(t + h / 2, y + h / 2 * k2); k4 = f(t + h, y + h * k3)
        Y[i + 1] = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return np.interp(tt, T, Y[:, 0])

print('## 1. injection: nonlinear-simulated response to a known a added to real quiet windows (tonight), then refit')
n = '1203'; p = pulses(n); t, th, d = track(n); P, N, info = analyse(n); kn, c = info['knots'], info['c']
for a_inj in (0.04, 0.15):
    rec = []
    for s in N.t_on.values[::9]:
        w = window(t, th, s - 1.0, s + 1.25); tt, y = w[0], w[1]
        w0 = np.polyfit(tt[:6] - tt[0], y[:6], 2)[1]
        dy = sim(tt, y[0], w0, kn, c, a_inj, s, s + 0.25) - sim(tt, y[0], w0, kn, c, 0.0, s, s + 0.25)
        a0 = fit_a(w, kn, c, s, s + 0.25)[0]
        w2 = window(tt, y + dy, tt[0], tt[-1]); a1 = fit_a(w2, kn, c, s, s + 0.25)[0]
        rec.append(a1 - a0)
    print('  injected %.3f -> recovered mean %.4f sd %.4f (n=%d)' % (a_inj, np.mean(rec), np.std(rec), len(rec)))

print('## 2. model-free: change of swing half-amplitude across each pulse (turning points 1 before / 1 after, same side pairs)')
def turning(t, th):
    from scipy.signal import savgol_filter
    w = savgol_filter(th, 15, 3, deriv=1, delta=0.02); i = np.flatnonzero(np.sign(w[1:]) != np.sign(w[:-1]))
    out = []
    for k in i:
        s = slice(max(k - 8, 0), k + 9); q = np.polyfit(t[s] - t[k], th[s], 2); tv = -q[1] / 2 / q[0]; out.append((t[k] + tv, np.polyval(q, tv)))
    return np.array(out)
for n in NIGHTS:
    p = pulses(n); t, th, d = track(n); tp = turning(t, th)
    rows = []
    for _, r in p.iterrows():
        b = tp[tp[:, 0] < r.t_on - 0.02][-2:]; a = tp[tp[:, 0] > r.t_off + 0.02][:2]
        if len(a) < 2 or len(b) < 2: continue
        # the next pulse must not come before the 2nd after-turning point
        nxt = p.t_on[p.t_on > r.t_off].min() if (p.t_on > r.t_off).any() else np.inf
        prv = p.t_off[p.t_off < r.t_on].max() if (p.t_off < r.t_on).any() else -np.inf
        if a[1, 0] > nxt or b[0, 0] < prv: continue
        rows.append(dict(el=r.el, lvl=r.lvl, dA=np.rad2deg(abs(a[0, 1] - a[1, 1]) - abs(b[0, 1] - b[1, 1])) / 2))
    R = pd.DataFrame(rows)
    # null: successive half-amplitudes in the post-run free swing
    q = tp[tp[:, 0] > p.t_off.max() + 4]; A = np.abs(np.diff(q[:, 1])) / 2; nul = np.rad2deg(A[2:] - A[:-2])
    print('  %s usable pulses %d; rms dA (deg): 800 %.3f, 1600 %.3f; null (free swing) %.3f; half-amp %.1f deg' % (n, len(R), r_(R.dA[R.lvl == 800]), r_(R.dA[R.lvl == 1600]), r_(nul), np.rad2deg(A.mean())))
    print('     per electrode/level:', {f'{e}{l}': round(r_(g.dA), 3) for (e, l), g in R.groupby(['el', 'lvl'])})

print('## 3. rms table, noise-subtracted, and night ratio with bootstrap (resample pulses within cell)')
D = {n: pd.read_csv(f'pulses_{n}.csv') for n in NIGHTS}; NU = {n: pd.read_csv(f'null_{n}.csv') for n in NIGHTS}
nul = {n: r_(NU[n].a[NU[n].kind == 'in']) for n in NIGHTS}
# 11-11 extra systematic on per-pulse a from the trap at the outer angles: use rms diff to published joint (0.089) as an upper estimate
sig = {'1111': np.hypot(nul['1111'], 0.089), '1203': nul['1203']}
def cell(n, sel, B=4000):
    a = D[n].a[sel(D[n])].values
    v = r_(a); bs = [r_(rng.choice(a, len(a))) for _ in range(B)]
    return v, np.sqrt(max(v ** 2 - nul[n] ** 2, 0)), np.array(bs), len(a), np.abs(a).max()
print('  null rms (in-run fake pulses): 11-11 %.4f, 12-03 %.4f rad/s^2' % (nul['1111'], nul['1203']))
print('  cell      n   12-03 rms  max|a|   11-11 rms  max|a|   ratio 11-11/12-03 (68%% boot)   12-03 rms/null')
cells = [(f'{e}{l}', (lambda e, l: lambda d: (d.el == e) & (d.lvl == l))(e, l)) for l in (800, 1600) for e in 'ABC'] + \
        [(f'all{l}', (lambda l: lambda d: d.lvl == l)(l)) for l in (800, 1600)] + [(f'{e} both(1600-equiv)', None) for e in 'ABC']
out = []
for name, sel in cells:
    if sel is None: continue
    v1, c1, b1, n1, m1 = cell('1203', sel); v0, c0, b0, n0, m0 = cell('1111', sel)
    rb = np.sqrt(np.clip(b0 ** 2 - nul['1111'] ** 2, 1e-9, None)) / np.sqrt(np.clip(b1 ** 2 - nul['1203'] ** 2, 1e-6, None))
    lo, hi = np.percentile(rb, [16, 84])
    print('  %-7s %2d   %.3f      %.3f    %.3f      %.3f    %.1f  (%.1f..%.1f)   %.1f' % (name, n1, v1, m1, v0, m0, c0 / c1, lo, hi, v1 / nul['1203']))
    out.append(dict(cell=name, n=n1, rms_1203=v1, max_1203=m1, rms_1111=v0, max_1111=m0, ratio=c0 / c1, lo=lo, hi=hi))
pd.DataFrame(out).round(4).to_csv('summary_table.csv', index=False)
print('  level scaling rms(1600)/rms(800), noise-subtracted (68% boot):')
for n in NIGHTS:
    for e in ['A', 'B', 'C', 'all']:
        s8 = (lambda d: (d.lvl == 800) & ((d.el == e) | (e == 'all'))); s16 = (lambda d: (d.lvl == 1600) & ((d.el == e) | (e == 'all')))
        v8, c8, b8, *_ = cell(n, s8); v16, c16, b16, *_ = cell(n, s16)
        rb = np.sqrt(np.clip(b16 ** 2 - nul[n] ** 2, 1e-9, None)) / np.sqrt(np.clip(b8 ** 2 - nul[n] ** 2, 1e-6, None))
        print('    %s %-3s %.2f (%.2f..%.2f)' % (n, e, c16 / c8, *np.percentile(rb, [16, 84])))

print('## 4. push map a = S(lvl) * F(theta_mid - s_el), F = m 8 + 16 harmonics (45 deg periodic ASSUMED), S(800)=1')
from scipy.optimize import least_squares
def pm(d):
    th = np.deg2rad(d.th_mid.values); isB = (d.el == 'B').values; isC = (d.el == 'C').values; hi = (d.lvl == 1600).values
    def model(q, th=th, isB=isB, isC=isC, hi=hi):
        x = th - q[5] * isB - q[6] * isC
        return (1 + (q[4] - 1) * hi) * (q[0] * np.sin(8 * x) + q[1] * np.cos(8 * x) + q[2] * np.sin(16 * x) + q[3] * np.cos(16 * x))
    best = None
    for sB in np.deg2rad([-15, 0, 15]):
        for sC in np.deg2rad([-15, 0, 15]):
            for S in (2, 4):
                r = least_squares(lambda q: model(q) - d.a.values, [0.1, 0.1, 0.1, 0.1, S, sB, sC])
                if best is None or r.cost < best.cost: best = r
    q = best.x
    return dict(P8=np.hypot(q[0], q[1]), P16=np.hypot(q[2], q[3]), Frms=np.sqrt((q[:4] ** 2).sum() / 2), S1600=q[4], sB=np.rad2deg(q[5]), sC=np.rad2deg(q[6]), res=np.sqrt(2 * best.cost / len(d)))
for n in NIGHTS:
    f = pm(D[n]); bs = []
    for _ in range(150):
        try: bs.append(pm(D[n].sample(len(D[n]), replace=True, random_state=int(rng.integers(1e9)))))
        except Exception: pass
    bs = pd.DataFrame(bs)
    print('  %s: ' % n + ', '.join('%s %.3f (%.3f..%.3f)' % (k, v, *np.percentile(bs[k], [16, 84])) for k, v in f.items()))
