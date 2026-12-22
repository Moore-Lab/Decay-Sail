"""New (no-sail) rotor, 2026-12-22: evidence on the CTR-driven 33.34 Hz resonance.

Reads the worker2 lock-in tables uploaded to Dropbox (spinup/2026-12-22/zres_newrotor/) and makes one figure:
  a  driven |H| vs frequency (PIT), V_dc 1200 and 4000, up and down passes, complex resonance fit
  b  driven phase vs frequency, same data and fit
  c  undriven LES ASD near 33 Hz, rotor in view (W1, W2) vs beam off the rotor (12-21 evening)
  d  f0 shift between V_dc 1200 and 4000 against the parallel-plate softening expected for a vertical (z) mode
Prints the fit table. Run: python3 analysis/zres_newrotor_20261222/zres_fig.py
"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.optimize import least_squares

D = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-22/zres_newrotor')
SWEEP = f'{D}/sweep/ctr_sweep_perfreq_20261222_130441.csv'
ASD = {'W1': f'{D}/survey/les_asd_W1_1482016006_1482016745_hi.csv',
       'W2': f'{D}/survey/les_asd_W2_1482017274_1482018423_hi.csv',
       'no rotor': f'{D}/survey/les_asd_NOROTOR_1481959787_1481960387_hi.csv'}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zres_newrotor_20261222.png')

BLUE, ORANGE, GREY, INK, INK2 = '#257de0', '#f47230', '#9c9c9c', '#191919', '#666666'
COL = {1200: BLUE, 4000: ORANGE}

# constants (labels: M measured, D derived, A assumed)
M_ROTOR = 7e-6          # kg, weighed 0.007 g (M, Molly 12-22)
V_PER_COUNT = 0.0125    # V/count (A: V2-V4 DC path 11-11; V1 not measured)
R_CTR = 0.58e-3         # m, CTR disk radius (design)
EPS0 = 8.854e-12
VSTAR = -300            # counts, null from the ratio runs (A, model-dependent, range about -100 to -900)


def load_sweep():
    names = open(SWEEP).readline().lstrip('# ').strip().split(',')
    a = np.genfromtxt(SWEEP, delimiter=',', comments='#')
    return {n: a[:, i] for i, n in enumerate(names)}


def model(p, f):
    # driven oscillator plus a constant complex background (p[4], p[5]); the background is needed for an
    # acceptable chi2 at V_dc 4000 (1.5 vs 2.8 without) and scales roughly with V_dc (M, this data)
    c, phi, f0, q = p[:4]
    bg = p[4] + 1j * p[5] if len(p) > 4 else 0
    return c * np.exp(1j * phi) * f0**2 / (f0**2 - f**2 + 1j * f * f0 / q) + bg


def fit(f, h, sig):
    def res(p):
        r = (model(p, f) - h) / sig
        return np.concatenate([r.real, r.imag])
    i = np.argmax(np.abs(h))
    best = None
    for f0 in np.arange(33.2, 33.5, 0.05):          # several starts: a single start found a false minimum
        for ph in np.linspace(-3, 3, 7):
            r = least_squares(res, [np.abs(h[i]) / 250, ph, f0, 250, 0, 0])
            if best is None or np.sum(r.fun**2) < np.sum(best.fun**2):
                best = r
    r = best
    chi2, dof = np.sum(r.fun**2), 2 * len(f) - 6
    cov = np.linalg.inv(r.jac.T @ r.jac) * max(1.0, chi2 / dof)
    return r.x, np.sqrt(np.diag(cov)), chi2, dof


def main():
    s = load_sweep()
    f, vdc = s['freq'], s['vdc_set']
    fits = {}
    for v in (1200, 4000):
        m = vdc == v
        h = (s['PIT_H_re'] + 1j * s['PIT_H_im'])[m]
        # noise per quadrature: undriven lock-in level at that frequency, as counts per drive count (D)
        sig = s['PIT_undriven_median'][m] / s['V1_ac_amp'][m]
        fits[v] = (f[m], h, s['dir(+1 up/-1 down)'][m], fit(f[m], h, sig))
    print('PIT complex resonance fit + constant background (both passes, weights = undriven lock-in median):')
    for v, (_, _, _, (p, e, chi2, dof)) in fits.items():
        print(f'  V_dc {v}: f0 {p[2]:.4f} +- {e[2]:.4f} Hz, Q {p[3]:.0f} +- {e[3]:.0f}, '
              f'peak {abs(p[0])*p[3]*601.85:.2f} counts at amp 602, bg {abs(p[4]+1j*p[5])*601.85:.2f}, chi2 {chi2:.1f}/{dof}')
    df = fits[4000][3][0][2] - fits[1200][3][0][2]
    edf = np.hypot(fits[4000][3][1][2], fits[1200][3][1][2])
    print(f'  shift 4000 - 1200: {df*1e3:.1f} +- {edf*1e3:.1f} mHz')

    # expected softening of a vertical mode under the CTR (parallel plate, D): df = -f0 C'' dV^2 / (4 k)
    f0 = fits[4000][3][0][2]
    k = M_ROTOR * (2 * np.pi * f0) ** 2
    dv2 = ((4000 - VSTAR) ** 2 - (1200 - VSTAR) ** 2) * V_PER_COUNT ** 2
    g = np.linspace(0.2e-3, 0.7e-3, 200)
    cpp = 2 * EPS0 * np.pi * R_CTR**2 / g**3
    dfpred = -f0 * cpp * dv2 / (4 * k)
    print(f'  k = {k:.3f} N/m; predicted shift at g 0.37 mm: '
          f'{np.interp(0.37e-3, g, dfpred)*1e3:.1f} mHz (V* {VSTAR} counts, {V_PER_COUNT} V/count)')
    gi = lambda d: np.interp(-d, -dfpred[::-1], g[::-1])  # dfpred is monotonic in g
    for d in (df - edf, df, df + edf):
        print(f'    measured {d*1e3:.1f} mHz -> gap {gi(d)*1e3:.2f} mm' if d < 0 else
              f'    measured {d*1e3:.1f} mHz -> no finite gap (no softening)')

    plt.rcParams.update({'font.size': 9, 'axes.edgecolor': GREY, 'axes.labelcolor': INK,
                         'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False,
                         'axes.spines.right': False})
    fig, ax = plt.subplots(2, 2, figsize=(11, 7.6))
    ff = np.linspace(32.85, 33.85, 600)
    for v, (fv, h, d, (p, e, _, _)) in fits.items():
        for sgn, mk in ((1, 'o'), (-1, 's')):
            m = d == sgn
            ax[0, 0].plot(fv[m], np.abs(h[m]) * 602, mk, ms=5, mfc=COL[v] if sgn > 0 else 'white',
                          mec=COL[v], mew=1.2, ls='none')
            ax[0, 1].plot(fv[m], np.degrees(np.angle(h[m])), mk, ms=5, mfc=COL[v] if sgn > 0 else 'white',
                          mec=COL[v], mew=1.2, ls='none')
        hm = model(p, ff)
        ax[0, 0].plot(ff, np.abs(hm) * 602, color=COL[v], lw=2,
                      label=f'V_dc {v}: f0 {p[2]:.3f} Hz, Q {p[3]:.0f}')
        ax[0, 1].plot(ff, np.degrees(np.angle(hm)), color=COL[v], lw=2)
    mu = (vdc == 4000) & (s['dir(+1 up/-1 down)'] > 0)
    ax[0, 0].fill_between(f[mu], 0, s['PIT_undriven_median'][mu], color=GREY, alpha=0.45, lw=0,
                          label='undriven lock-in level (free motion)')
    ax[0, 0].set(xlabel='drive frequency (Hz)', ylabel='LES PIT at drive frequency (counts, amp 602)',
                 title='a  Driven response: a clear resonance')
    ax[0, 0].legend(frameon=False, fontsize=8, loc='upper right', bbox_to_anchor=(1.0, 1.0))
    ax[0, 0].set_ylim(0, 8)
    ax[0, 0].text(0.99, 0.66, 'filled: sweep up\nopen: sweep down', transform=ax[0, 0].transAxes,
                  ha='right', color=INK2, fontsize=8)
    ax[0, 1].set(xlabel='drive frequency (Hz)', ylabel='phase of PIT vs V1 (deg)',
                 title='b  Phase turns through the peak', ylim=(-200, 200))
    ax[0, 1].text(0.02, 0.04, 'above ~33.45 Hz the free motion (grey band in a)\nswamps the drive: points scatter',
                  transform=ax[0, 1].transAxes, color=INK2, fontsize=8)

    for name, col, lw in (('no rotor', GREY, 1.5), ('W1', BLUE, 1.5), ('W2', ORANGE, 1.5)):
        a = np.loadtxt(ASD[name], delimiter=',', comments='#')
        m = (a[:, 0] > 30) & (a[:, 0] < 37)
        lab = {'no rotor': '12-21 evening, beam off the rotor', 'W1': '12-22 before sweeps (12 min)',
               'W2': '12-22 after first sweep (19 min)'}[name]
        ax[1, 0].semilogy(a[m, 0], a[m, 1], color=col, lw=lw, label=lab)
    for v in (1200, 4000):
        ax[1, 0].axvline(fits[v][3][0][2], color=COL[v], ls=':', lw=1.2)
    ax[1, 0].set(xlabel='frequency (Hz)', ylabel='LES PIT ASD, undriven (counts/√Hz)',
                 title='c  Undriven: the only rotor line is 33.4-34.0 Hz')
    ax[1, 0].legend(frameon=False, fontsize=8, loc='upper left')
    ax[1, 0].text(0.99, 0.80, 'dotted: driven f0\nat V_dc 1200 / 4000', transform=ax[1, 0].transAxes,
                  ha='right', color=INK2, fontsize=8)

    ax[1, 1].plot(g * 1e3, dfpred * 1e3, color=INK, lw=2, label='expected for z (parallel plate)')
    ax[1, 1].axhspan((df - edf) * 1e3, (df + edf) * 1e3, color=ORANGE, alpha=0.25, lw=0)
    ax[1, 1].axhline(df * 1e3, color=ORANGE, lw=2, label=f'measured {df*1e3:.0f} ± {edf*1e3:.0f} mHz')
    ax[1, 1].axvline(0.37, color=GREY, ls='--', lw=1)
    ax[1, 1].text(0.375, -60, 'design gap\n0.37 mm', color=INK2, fontsize=8)
    ax[1, 1].set(xlabel='rotor-to-board gap (mm)', ylabel='f0(4000) − f0(1200) (mHz)', ylim=(-80, 10),
                 title='d  DC pull softens it by the amount expected for z')
    ax[1, 1].legend(frameon=False, fontsize=8, loc='upper right')
    ax[1, 1].text(0.02, 0.04, f'assumes {V_PER_COUNT} V/count (V1 not measured), V* {VSTAR} counts,\n'
                  f'm 7 mg, CTR r 0.58 mm; a tilt mode would soften differently (A)',
                  transform=ax[1, 1].transAxes, color=INK2, fontsize=7.5)

    fig.suptitle('New no-sail rotor, 2026-12-22: CTR-driven resonance at 33.34 Hz (LES PIT; YAW agrees)',
                 color=INK, fontsize=11, x=0.01, ha='left')
    fig.text(0.01, 0.005, 'Consistent with the vertical (z) mode, not proof: the LES cannot separate z from tilt. '
             'The undriven clump (c) sits 0.1-0.6 Hz above the driven f0, unexplained.\n'
             'Fit: driven oscillator + constant background, weights = undriven lock-in level; shift '
             'stays negative (-20 to -37 mHz) across fit choices. Data: Dropbox spinup/2026-12-22/zres_newrotor/.',
             color=INK2, fontsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 0.97))
    fig.savefig(OUT, dpi=150)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
