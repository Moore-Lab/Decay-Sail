"""New rotor + Pb-212 foil, 2026-12-23 13:04-13:11 EST: where is the driven resonance, and where is the 33.05 Hz drive?

Data: worker2's per-step lock-in of the quick sweep (V_dc 4000, amp 400, 29-37 Hz in 0.1 Hz steps, 5 s dwell,
first 2 s dropped, ~3 s Hann window), file sweep_perfreq_20261223_130358.csv (Dropbox spinup/2026-12-23/newrotor_sweep).
Columns: freq, V1_amp, PIT/YAW/SUM_amp (counts peak), *_ph (deg vs V1), *_offdrive (same window at freq + 1.3 Hz).

Fit (D), redone independently here: complex H(f) = a f0^2 e^{i phi} / (f0^2 - f^2) (no damping term, so no Q) to the
steps with 30.5 <= f <= 33.0 or 34.4 <= f <= 36.5 Hz; 33.0-34.4 Hz is excluded because the free line (33.5-33.85 Hz,
as large as the driven response) leaks into 3 s windows. Unweighted least squares on real and imaginary parts.
Run: python3 analysis/newrotor_sweep_20261223/sweep_fig.py
"""
import os
import numpy as np
from scipy.optimize import least_squares
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

CSV = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-23/newrotor_sweep/'
                         'sweep_perfreq_20261223_130358.csv')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'newrotor_sweep_20261223.png')
F_DRIVE, F_FREE = 33.05, 33.69          # tracking drive; undriven free line, LES check 12:58-13:03 (M)
BLUE, ORANGE, GREY, INK, AQUA = '#257de0', '#f47230', '#9c9c9c', '#191919', '#00b894'

d = np.genfromtxt(CSV, delimiter=',', skip_header=1)
f = d[:, 0]
cols = dict(PIT=(2, 5, 8), YAW=(3, 6, 9))
fitmask = ((f >= 30.5) & (f <= 33.0)) | ((f >= 34.4) & (f <= 36.5))


def model(p, f):
    a, f0, phi = p
    return a * f0 ** 2 * np.exp(1j * phi) / (f0 ** 2 - f ** 2)


def fit(H):
    best = None
    for f0s in np.arange(33.2, 34.21, 0.1):
        r = least_squares(lambda p: np.r_[(model(p, f[fitmask]) - H[fitmask]).real,
                                          (model(p, f[fitmask]) - H[fitmask]).imag],
                          [0.03, f0s, 3.0])
        if best is None or r.cost < best.cost:
            best = r
    J = best.jac
    n = fitmask.sum()
    cov = np.linalg.inv(J.T @ J) * 2 * best.cost / (2 * n - 3)
    return best.x, np.sqrt(np.diag(cov)), np.sqrt(2 * best.cost / (2 * n))


fig, ax = plt.subplots(2, 1, figsize=(11, 7.5), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1]))
ff = np.linspace(29, 37, 2000)
for ch, col in (('YAW', BLUE), ('PIT', ORANGE)):
    ia, ip, io = cols[ch]
    A, ph, off = d[:, ia], np.radians(d[:, ip]), d[:, io]
    H = A * np.exp(1j * ph)
    p, e, rms = fit(H)
    print(f'{ch}: f0 {p[1]:.3f} +- {e[1]:.3f} Hz, a {p[0]:.4f} +- {e[0]:.4f}, phi {np.degrees(p[2]) % 360:.0f} deg, '
          f'residual rms {rms:.2f}; model at {F_DRIVE} Hz: {abs(model(p, np.array([F_DRIVE]))[0]):.2f} counts '
          f'(measured nearest steps: ' + ', '.join(f'{fx:.1f}: {ax_:.2f}' for fx, ax_ in zip(f, A) if abs(fx - F_DRIVE) < 0.11) + ')')
    m = np.abs(ff - p[1]) > 0.08
    yy = np.where(m, np.abs(model(p, ff)), np.nan)
    ax[0].plot(ff, yy, '-', color=col, lw=2, alpha=.8, label=f'{ch} fit: f0 = {p[1]:.2f} ± {e[1]:.2f} Hz')
    ax[0].plot(f[fitmask], A[fitmask], 'o', ms=5, color=col, label=f'{ch} driven response (used in fit)')
    ax[0].plot(f[~fitmask], A[~fitmask], 'o', ms=5, mfc='none', color=col, label=f'{ch} (not used)')
    ax[0].plot(f + 1.3, off, '-', color=col, lw=.8, alpha=.45,
               label=f'{ch} noise (lock-in 1.3 Hz above the drive, plotted at its own frequency)')
    wrap = lambda z: (np.degrees(np.angle(z * np.exp(-1j * p[2]))) + 90) % 360 - 90      # shown in [-90, 270)
    ax[1].plot(f, wrap(H), 'o', ms=4, color=col, label=ch)
    ax[1].plot(ff[m & (ff < p[1])], wrap(model(p, ff[m & (ff < p[1])])), '-', color=col, lw=1.5, alpha=.7)
    ax[1].plot(ff[m & (ff > p[1])], wrap(model(p, ff[m & (ff > p[1])])), '-', color=col, lw=1.5, alpha=.7)
for x in ax:
    x.axvspan(33.0, 34.4, color=GREY, alpha=.15, lw=0)
    x.axvline(F_DRIVE, color=AQUA, lw=2)
    x.axvline(F_FREE, color=INK, lw=1, ls=':')
ax[0].set_yscale('log')
ax[0].set_ylim(0.03, 30)
ax[0].text(F_DRIVE - 0.05, 18, 'tracking drive\n33.05 Hz', ha='right', va='top', fontsize=9, color=INK)
ax[0].text(F_FREE + 0.05, 18, 'free line\n33.69 Hz (undriven)', ha='left', va='top', fontsize=9, color=INK)
ax[0].text(33.7, 0.06, 'excluded: free line\nas large as the drive', ha='center', fontsize=8, color='#666')
ax[0].set_ylabel('LES response at the drive frequency\n(counts peak, V_dc 4000, amp 400)')
ax[0].legend(fontsize=7, ncol=2, loc='lower right', framealpha=.9)
ax[0].set_title('New rotor + Pb-212 foil, quick sweep 12-23 13:04-13:11 EST: resonance located from the wings', fontsize=11)
ax[1].set_ylabel('phase rel. to fit\n(deg)')
ax[1].set_ylim(-100, 280)
ax[1].set_yticks([-90, 0, 90, 180, 270])
ax[1].set_xlabel('drive frequency (Hz)')
ax[1].set_xlim(28.8, 37.2)
ax[1].legend(fontsize=8, loc='lower left')
fig.text(.01, .005, 'M: per-step lock-in amplitudes and phases (worker2, 3 s windows). D: the wing fit (no damping term, '
         'so Q is not measured). The ~180° phase flip across the resonance is the check that the wings belong to one mode.',
         fontsize=7, color='#666')
fig.tight_layout(rect=(0, .02, 1, 1))
fig.savefig(OUT, dpi=140)
print('wrote', OUT)
