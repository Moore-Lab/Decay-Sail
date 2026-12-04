import sys; from common import *
import common
def analyse(night, shift=0.0, W=1.0, verbose=True, nfake_step=0.6):
    p = pulses(night); t, th, d = track(night); t = t - shift
    thc = (th.max() + th.min()) / 2
    lo, hi = p.t_on.min(), p.t_off.max()
    near = np.zeros(len(t), bool)
    for a, b in zip(p.t_on, p.t_off): near |= (t > a - 0.3) & (t < b + 0.3)
    # quiet = swinging, not near a pulse. 11-11: swing starts ~10 s before first pulse; use from lo-9 s. 12-03: all.
    swing0 = lo - 9 if night == '1111' else t[0]
    quiet = (~near) & (t > swing0 + 0.2) & (t < t[-1] - 0.2)
    cF, gam, s = fit_trap(t, th, quiet, thc)
    if verbose: print(night, 'trap: thc %.1f deg, gamma %.4f /s, k=-c1 %.3f /s^2 -> f0 %.3f Hz, acc resid rms %.3f rad/s^2, n=%d' % (np.rad2deg(thc), gam, -cF[1], np.sqrt(max(-cF[1],0)) / 2 / np.pi, s, quiet.sum()))
    rows = []
    for _, r in p.iterrows():
        f = fit_pulse(t, th, r.t_on, r.t_off, cF, gam, thc, W)
        rows.append({**r[['i', 'el', 'lvl', 't_on', 't_off']].to_dict(), **f, 'kind': 'pulse'})
    # null: fake 0.25 s windows whose whole fit window is clear of real field-on time
    fk = []
    for t0 in np.arange(swing0 + W + 0.3, t[-1] - W - 0.6, nfake_step):
        a, b = t0 - W, t0 + 0.25 + W
        if np.any((p.t_off > a - 0.05) & (p.t_on < b + 0.05)): continue
        f = fit_pulse(t, th, t0, t0 + 0.25, cF, gam, thc, W)
        if f: fk.append({'i': -1, 'el': 'null', 'lvl': 0, 't_on': t0, 't_off': t0 + 0.25, **f, 'kind': 'in' if lo < t0 < hi else 'out'})
    return pd.DataFrame(rows), pd.DataFrame(fk), (cF, gam, thc)

def summary(P, N):
    out = []
    for (el, lvl), g in P.groupby(['el', 'lvl']):
        out.append(dict(el=el, lvl=lvl, n=len(g), rms=np.sqrt((g.a ** 2).mean()), maxabs=g.a.abs().max(), mean=g.a.mean()))
    return pd.DataFrame(out)

if __name__ == '__main__':
    pd.set_option('display.width', 200)
    for n in NIGHTS:
        P, N, _ = analyse(n)
        P.to_csv(f'pulses_{n}.csv', index=False); N.to_csv(f'null_{n}.csv', index=False)
        print(P[['i', 'el', 'lvl', 'a', 'a_err', 'th_mid', 'w_mid', 'res_deg']].round(3).to_string())
        print(summary(P, N).round(3).to_string())
        for k, g in N.groupby('kind'): print('null', k, 'n', len(g), 'rms %.4f' % np.sqrt((g.a ** 2).mean()), 'mean %.4f' % g.a.mean(), 'max|a| %.3f' % g.a.abs().max(), 'res_deg', g.res_deg.median().round(3))
        print('pulse fit res_deg median', P.res_deg.median().round(3))
