#!/usr/bin/env python3
"""Figures and derived size checks for the z-resonance notes page (33.5 Hz). Read-only; uses existing data only.
usage: python3 zres_figs.py OUTDIR [SIDECAM_PSD_NPZ]
  Fig 1  LES PIT/YAW/SUM ASD at rest, 12-04 (before the first spin-up), 1-250 Hz, with a 32-35 Hz zoom
  Fig 2  side camera at rest (12-04 00:08, 2 clips): plate edge vs screw ASD   (needs t0_fz_20261204/fz_sidecam.py output)
  Fig 3  12-17 S2 driven response to the centre electrode (V1), PIT, V_dc 1200 / 4000, fit
  Fig 4  12-17 S3 V_dc ladder: f0 vs V_dc^2 and amplitude / V_dc, with the parallel-plate estimate
Labels: M measured, D derived, A assumed. Not reviewed."""
import os, sys, re, glob
import numpy as np, h5py
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.signal import welch
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); AN = os.path.join(HERE, '..')
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
SIDE = sys.argv[2] if len(sys.argv) > 2 else None
DB = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/')
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, ORANGE, AQUA, RED = '#257de0', '#f47230', '#00b894', '#ec4647'
plt.rcParams.update({'font.size': 11, 'axes.edgecolor': INK2, 'axes.labelcolor': INK, 'xtick.color': INK2,
                     'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.8})

# ---------------- Fig 1: LES at rest ----------------
REST0 = 1480468629; REST1 = 1480473326 - 60      # FE GPS: file start to 60 s before the first spin_start (series.csv)
fe = DB + '2026-12-04/laser/nd2_alt_420_L3200_cbm/fe/'
asd = {}
for ch in ('PIT', 'YAW', 'SUM'):
    h = h5py.File(glob.glob(fe + f'Y1_RDS-LES_{ch}_IN1_DQ_*.h5')[0]); g0 = h.attrs['gps_start']; fs = 1024
    x = h['data'][int((REST0 - g0) * fs):int((REST1 - g0) * fs)].astype(float)
    f, p = welch(x, fs, nperseg=60 * fs, noverlap=30 * fs, detrend='linear'); asd[ch] = np.sqrt(p)
print(f'LES rest window {REST1 - REST0} s')
m = (f >= 1) & (f <= 250)
fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw={'width_ratios': [2.3, 1]})
for ch, c in (('PIT', BLUE), ('YAW', ORANGE)):
    ax[0].semilogy(f[m], asd[ch][m], color=c, lw=0.8, label=f'LES {ch}')
    z = (f >= 32) & (f <= 35); ax[1].semilogy(f[z], asd[ch][z], color=c, lw=1.4)
ax[0].annotate('33.60 Hz', (33.60, asd['PIT'][np.argmin(np.abs(f - 33.60))]), xytext=(55, 6), fontsize=10, color=INK,
               arrowprops=dict(arrowstyle='-', color=INK2, lw=0.8))
ax[0].set_xlabel('frequency (Hz)'); ax[0].set_ylabel('ASD (counts/√Hz)'); ax[0].set_xlim(1, 250)
ax[0].legend(frameon=False, loc='upper right')
ax[0].set_title('LES at rest, 12-04, 77 min before the first spin-up', fontsize=11, loc='left', color=INK)
ax[1].text(32.97, 1.25, '−0.62', ha='center', fontsize=9, color=INK2); ax[1].text(34.22, 1.25, '+0.62 Hz', ha='center', fontsize=9, color=INK2)
ax[1].set_xlabel('frequency (Hz)'); ax[1].set_title('zoom 32–35 Hz', fontsize=11, loc='left', color=INK)
fig.tight_layout(); fig.savefig(f'{OUT}/z1_les_rest.png', dpi=160); plt.close(fig)
for ch in asd:
    z = (f > 33.2) & (f < 34.0); ref = (f > 30) & (f < 37) & ~z
    print(f'LES {ch} rest: peak {f[z][np.argmax(asd[ch][z])]:.3f} Hz, PSD ratio to 30-37 Hz median {np.max(asd[ch][z]**2)/np.median(asd[ch][ref]**2):.0f}')

# ---------------- Fig 2: side camera ----------------
if SIDE:
    S = np.load(SIDE); fz = S['f']
    fig, ax = plt.subplots(figsize=(9.5, 4.4))
    ax.semilogy(fz, np.sqrt(S['plate'].mean(0)), color=BLUE, lw=0.9, label='rotor plate edge')
    ax.semilogy(fz, np.sqrt(S['screw'].mean(0)), color=ORANGE, lw=0.9, label='fixed screw (camera / mount)')
    ax.axvline(33.57, color=INK2, lw=0.6, ls=(0, (2, 3)))
    ax.set_xlim(3, 212); ax.set_xlabel('frequency (Hz)'); ax.set_ylabel('vertical motion ASD (µm/√Hz)')
    ax.legend(frameon=False, loc='upper right')
    ax.set_title('Side camera, rotor at rest (12-04 00:08, 2 × 30 s at 425 fps); dotted: 33.57 Hz', fontsize=11, loc='left', color=INK)
    fig.tight_layout(); fig.savefig(f'{OUT}/z2_sidecam.png', dpi=160); plt.close(fig)

# ---------------- driven response tables ----------------
def table(p):
    r = []
    for l in open(p):
        q = re.match(r'\s*(\d+)\s+([\d.]+)\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+(-?\d+)\s', l)
        if q: v, fr, N, a, e, ph = q.groups(); r.append((float(v), float(fr), float(a), float(e), float(ph)))
    r = np.array(r); return r[:, 0], r[:, 1], r[:, 2] * np.exp(1j * np.radians(r[:, 4])), np.maximum(r[:, 3], 1e-9)

def osc(A, ph, f0, Q, f, s): return A * np.exp(1j * ph) / (f0 ** 2 - f ** 2 - s * 1j * f * f0 / Q)

def fit1(f, tf, e, fix=None):
    """per-level fit; fix=(ph, Q, s) fixes the shape and fits A, f0 only"""
    best = None
    for s in ((fix[2],) if fix else (1, -1)):
        for ph0 in ((fix[0],) if fix else np.linspace(-np.pi, np.pi, 8, endpoint=False)):
            for q0 in ((fix[1],) if fix else (50, 200, 800)):
                if fix:
                    fn = lambda p: osc(p[0], fix[0], p[1], fix[1], f, s); p0 = [np.abs(tf).max() * 33.5 ** 2 / q0, 33.56]
                    lb, ub = [0, 33.0], [np.inf, 34.5]
                else:
                    fn = lambda p: osc(p[0], p[1], p[2], np.exp(p[3]), f, s); p0 = [np.abs(tf).max() * 33.5 ** 2 / q0, ph0, 33.56, np.log(q0)]
                    lb, ub = [0, -10, 33.0, np.log(5)], [np.inf, 10, 34.5, np.log(1e4)]
                r = least_squares(lambda p: np.r_[((fn(p) - tf) / e).real, ((fn(p) - tf) / e).imag], p0, bounds=(lb, ub))
                if best is None or r.cost < best[0].cost: best = (r, s)
    r, s = best; dof = 2 * len(f) - len(r.x); chi2 = 2 * r.cost
    cov = np.linalg.inv(r.jac.T @ r.jac) * max(1, chi2 / max(dof, 1)); return r.x, np.sqrt(np.diag(cov)), s, chi2, dof

# ---------------- Fig 3: S2 ----------------
V, F, TF, E = table(f'{AN}/ctr_s2_20261217/s2_LES_PIT_IN1_DQ.txt')
fig, ax = plt.subplots(2, 1, figsize=(8.5, 7), sharex=True, gridspec_kw={'height_ratios': [1.6, 1]})
ff = np.linspace(33.35, 33.85, 300); s2 = {}
for v, c in ((4000, RED), (1200, BLUE)):
    k = V == v; p, pe, s, chi2, dof = fit1(F[k], TF[k], E[k]); s2[v] = (p, pe)
    Q = np.exp(p[3]); Qe = Q * pe[3]
    mod = osc(p[0], p[1], p[2], Q, ff, s)
    ax[0].errorbar(F[k], 1e3 * np.abs(TF[k]), 1e3 * E[k], fmt='o', color=c, ms=6, mec='white', capsize=0, lw=1.2,
                   label=f'V_dc {v}: f0 {p[2]:.3f} ± {pe[2]:.3f} Hz, Q {Q:.0f} ± {Qe:.0f}')
    ax[0].plot(ff, 1e3 * np.abs(mod), color=c, lw=1.8)
    ph = np.degrees(np.angle(TF[k])); phm = np.degrees(np.unwrap(np.angle(mod)))
    ph = ph + 360 * np.round((np.interp(F[k], ff, phm) - ph) / 360)
    ax[1].errorbar(F[k], ph, np.degrees(E[k] / np.abs(TF[k])).clip(0, 90), fmt='o', color=c, ms=6, mec='white', lw=1.2)
    ax[1].plot(ff, phm, color=c, lw=1.8)
    print(f'S2 PIT V_dc {v}: f0 {p[2]:.4f} ± {pe[2]:.4f}, Q {Q:.0f} ± {Qe:.0f}, chi2 {chi2:.1f}/{dof}')
ax[0].set_ylabel('LES PIT response\n(10⁻³ counts per V1 count)'); ax[0].legend(frameon=False, fontsize=9.5, loc='upper right')
ax[0].axvline(33.545, color=INK2, lw=0.8, ls=(0, (2, 3)), zorder=0)
ax[0].text(33.548, 0.15, 'undriven line\n33.545 Hz (same day)', ha='left', va='bottom', fontsize=8.5, color=INK2)
ax[1].set_ylabel('phase (deg)'); ax[1].set_xlabel('drive frequency on the centre electrode (Hz)')
ax[0].set_title('12-17 S2: drive the centre electrode, watch the LES', fontsize=11, loc='left', color=INK)
fig.tight_layout(); fig.savefig(f'{OUT}/z3_driven.png', dpi=160); plt.close(fig)

# ---------------- Fig 4: S3 ladder ----------------
V3, F3, TF3, E3 = table(f'{AN}/ctr_s2_20261217/s3_LES_PIT_IN1_DQ.txt')
def lmodel(p, s, V, f):
    c, Vr, ph, f00, b, lQ = p; f0 = f00 + b * (V / 1000) ** 2
    return c * (V - Vr) * np.exp(1j * ph) / (f0 ** 2 - f ** 2 - s * 1j * f * f0 / np.exp(lQ))
best = None
for s in (1, -1):
    for ph0 in np.linspace(-np.pi, np.pi, 8, endpoint=False):
        for Vr0 in (-2000, 0, 2000):
            p0 = [np.abs(TF3).max() * 33.5 ** 2 / 300 / 4000, Vr0, ph0, 33.58, -0.003, np.log(300)]
            r = least_squares(lambda p: np.r_[((lmodel(p, s, V3, F3) - TF3) / E3).real, ((lmodel(p, s, V3, F3) - TF3) / E3).imag],
                              p0, bounds=([0, -1e5, -10, 33, -1, np.log(5)], [np.inf, 1e5, 10, 34.5, 1, np.log(1e4)]))
            if best is None or r.cost < best[0].cost: best = (r, s)
r, sL = best; pL = r.x; chi2 = 2 * r.cost; dof = 2 * len(F3) - 6
peL = np.sqrt(np.diag(np.linalg.inv(r.jac.T @ r.jac) * max(1, chi2 / dof)))
print(f'S3 joint: f00 {pL[3]:.4f} ± {peL[3]:.4f}, b {1e3*pL[4]:.2f} ± {1e3*peL[4]:.2f} mHz/(kcount)^2, Q {np.exp(pL[5]):.0f}, Vr {pL[1]:.0f} ± {peL[1]:.0f}, chi2 {chi2:.1f}/{dof}')
lev = []
for v in sorted(set(V3)):
    k = V3 == v; p, pe, s, c2, d = fit1(F3[k], TF3[k], E3[k], fix=(pL[2], np.exp(pL[5]), sL))
    lev.append((v, p[1], pe[1], p[0] * np.exp(pL[5]) / p[1] ** 2, pe[0] * np.exp(pL[5]) / p[1] ** 2))
lev = np.array(lev)
for l in lev: print(f'  S3 level {l[0]:.0f}: f0 {l[1]:.4f} ± {l[2]:.4f}, peak {l[3]:.4f} ± {l[4]:.4f}')

# derived parallel-plate estimate (A: m = 7 mg, gap 0.37 mm, CTR disk r 0.58 mm, 0.0134 V/count on the DC path)
EPS0 = 8.854e-12; m_rot = 7e-6; g = 0.37e-3; A = np.pi * 0.58e-3 ** 2; VPC = 0.0134
f00 = pL[3]
def df_pp(Vc, gap=g):            # frequency shift from the negative electrostatic stiffness -eps0 A V^2 / gap^3
    dk = -EPS0 * A * (Vc * VPC) ** 2 / gap ** 3
    return dk / (2 * m_rot * (2 * np.pi) ** 2 * f00)
b_pp = 1e3 * df_pp(1000.0)
print(f'parallel-plate estimate: b {b_pp:.2f} mHz/(kcount)^2 at gap 0.37 mm; {1e3*df_pp(1000.0, 0.34e-3):.2f} at 0.34 mm')
k_z = m_rot * (2 * np.pi * 33.53) ** 2
Fac = EPS0 * A / g ** 2 * (4000 * VPC) * (800 * VPC)
print(f'k_z {k_z:.3f} N/m (A m=7 mg); drive force at V_dc 4000, amp 800: {Fac:.2e} N; Q F/k = {350*Fac/k_z*1e6:.0f} um (Q 350)')
print(f'L = g/omega^2 = {9.81/(2*np.pi*33.55)**2*1e3:.3f} mm; thermal amplitude {np.sqrt(1.38e-23*295/k_z)*1e9:.2f} nm')

fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
x2 = np.linspace(0, 17, 50)
ax[0].plot(x2, f00 + pL[4] * x2, color=BLUE, lw=2, label=f'joint fit: {1e3*pL[4]:.1f} ± {1e3*peL[4]:.1f} mHz per (1000 counts)²')
ax[0].plot(x2, f00 + 1e-3 * b_pp * x2, color=INK2, lw=1.6, ls=(0, (5, 3)), label=f'parallel-plate estimate: {b_pp:.1f} (gap 0.37 mm, m 7 mg)')
ax[0].errorbar((lev[:, 0] / 1000) ** 2, lev[:, 1], lev[:, 2], fmt='o', color=BLUE, ms=7, mec='white', lw=1.2, label='S3, each V_dc level')
for v, c in ((1200, AQUA), (4000, AQUA)):
    p, pe = s2[v]; ax[0].errorbar((v / 1000) ** 2, p[2], pe[2], fmt='s', color=c, ms=7, mec='white', lw=1.2,
                                  label='S2, each level (Q free)' if v == 1200 else None)
ax[0].set_xlabel('V_dc² on the centre electrode ((1000 counts)²)'); ax[0].set_ylabel('resonance f0 (Hz)')
ax[0].legend(frameon=False, fontsize=8.8, loc='lower left')
ax[0].set_title('Resonance frequency falls in proportion to V_dc²', fontsize=11, loc='left', color=INK)
ax[1].errorbar(lev[:, 0], 1e3 * lev[:, 3], 1e3 * lev[:, 4], fmt='o', color=BLUE, ms=7, mec='white', lw=1.2, label='S3 peak response')
xv = np.linspace(0, 4300, 10); ax[1].plot(xv, 1e3 * pL[0] * (xv - pL[1]) * np.exp(pL[5]) / f00 ** 2, color=BLUE, lw=1.6, label='∝ (V_dc − V_r), joint fit')
ax[1].set_xlim(0, 4300); ax[1].set_ylim(0, None)
ax[1].set_xlabel('V_dc (counts)'); ax[1].set_ylabel('peak response (10⁻³ PIT counts per V1 count)')
ax[1].legend(frameon=False, fontsize=9, loc='upper left')
ax[1].set_title('Driven amplitude grows linearly with V_dc', fontsize=11, loc='left', color=INK)
fig.tight_layout(); fig.savefig(f'{OUT}/z4_ladder.png', dpi=160); plt.close(fig)
