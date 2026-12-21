#!/usr/bin/env python3
"""Figures for the 2 Hz coast notes page (2026-12-20 free coast 1.883 -> 0.397 Hz, field off, laser off).
Same readout as coast.py (15- and 5-turn local gamma from tracker turn times). Read-only.
usage: python3 notes_figs.py OUTDIR      writes OUTDIR/spin2hz_gamma.png, spin2hz_noise.png, spin2hz_noise.csv"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.signal import find_peaks
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(REPO, 'analysis', 'tilt_tuning_20261123'))
from tilt_readout import read_window, turns, FPS
DB = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup')
TRK = f'{DB}/2026-12-20/spin2hz/tracker/blob_live_gps1481829256.csv'
FREE17 = f'{DB}/2026-12-17/coast_1hz/tracker/blob_live_gps1481599212.csv'
T0, T1 = 1797794469.0 + 2, 1797800884.0
NF = 12.77
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
CACHE = os.path.join(OUT, 'spin2hz_cache.npz')
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, ORANGE, AQUA, RED = '#257de0', '#f47230', '#00b894', '#ec4647'
plt.rcParams.update({'font.size': 11, 'axes.edgecolor': INK2, 'axes.labelcolor': INK, 'xtick.color': INK2,
                     'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.8})

def load(path, t0, t1):
    R = read_window(path, t0, t1); k, h, a, rr, n = R.T[:5]
    t = k / FPS; t = t + np.median(h - t) - t0
    th = np.degrees(np.unwrap(np.radians(a)))
    tr, drop = turns(t, th, 1, n >= 0.5)
    return tr

def local(T, F, w):
    Fs = np.convolve(F, np.ones(w) / w, 'valid'); return Fs, -1e6 * np.gradient(np.log(Fs), T[w // 2:-(w // 2)])

if os.path.exists(CACHE):
    z = np.load(CACHE); tr, tr17 = z['tr'], z['tr17']
else:
    tr = load(TRK, T0, T1); tr17 = load(FREE17, 1797564000, 1797567250)
    np.savez(CACHE, tr=tr, tr17=tr17)
f15, g15 = local(tr[:, 0], tr[:, 1], 15); f5, g5 = local(tr[:, 0], tr[:, 1], 5)
f17, g17 = local(tr17[:, 0], tr17[:, 1], 15)
bands = np.loadtxt(f'{HERE}/coast_bands.csv', delimiter=',')
mod = np.loadtxt(f'{HERE}/coast_modulation.csv', delimiter=',')

# ---------- figure 1: damping vs speed, drag peaks labelled ----------
med = np.array([np.median(g15[np.abs(f15 - x) < 0.05]) for x in f15])
ix, _ = find_peaks(g15 / med, height=1.6, distance=40)
fig, ax = plt.subplots(figsize=(12, 5.6))
ax.plot(f17, g17, '-', lw=1.0, color=ORANGE, alpha=0.85, label='12-17 free coast from 1.0 Hz')
ax.plot(f15, g15, '-', lw=0.9, color=BLUE, label='12-20 free coast from 1.88 Hz')
bc = 0.5 * (bands[:, 0] + bands[:, 1])
ax.plot(bc, bands[:, 5], 'o', ms=6, mfc='white', mec=INK, mew=1.4, zorder=5, label='band median (between peaks)')
for n_ in range(7, 33):
    fc = NF / n_
    if 0.39 < fc < 1.9:
        ax.axvline(fc, color=INK2, lw=0.6, ls=(0, (2, 3)), zorder=0)
        if n_ <= 20: ax.text(fc, 1.005, f'{n_}', transform=ax.get_xaxis_transform(), fontsize=8, color=INK2, ha='center', va='bottom')
for fx, lab, xt in ((1.491, '1.49 Hz: not on 12.77/n', 1.30), (1.704, '1.70 Hz: not on 12.77/n', 1.63)):
    i = np.argmin(np.abs(f15 - fx)); y = g15[max(0, i - 30):i + 30].max()
    ax.annotate(lab, (fx, min(y, 640)), xytext=(xt, 665), fontsize=9, color=RED, ha='left',
                arrowprops=dict(arrowstyle='-', color=RED, lw=0.8))
ax.set_xlim(0.39, 1.9); ax.set_ylim(100, 700)
ax.set_xlabel('rotation rate f (Hz)'); ax.set_ylabel('local damping γ = −d ln f/dt (µHz)')
ax.legend(loc='upper left', bbox_to_anchor=(0.03, 0.98), frameon=False, fontsize=9.5)
ax.text(0.99, -0.13, 'dotted: f = 12.77 Hz / n (n labelled on top).  15-turn smoothing.  Field off, laser off.', transform=ax.transAxes,
        ha='right', fontsize=8.5, color=INK2)
fig.tight_layout(); fig.savefig(f'{OUT}/spin2hz_gamma.png', dpi=160); plt.close(fig)

# ---------- figure 2: noise vs speed, at a fixed time window ----------
# (a fixed number of turns is a shorter time at higher speed, which by itself inflates the scatter of a slope)
# gamma from a straight-line fit of ln f over consecutive 30-s blocks; blocks within 0.012 Hz of a known peak marked;
# turn-period jitter = robust sd of (turn period - 31-turn running mean), ms
T, fr = tr[:, 0], tr[:, 1]
PK = [NF / n for n in range(6, 33)] + [1.078, 1.619, 1.491, 1.704, 1.8015]
G, FF = [], []
for a in np.arange(T[0], T[-1] - 30, 30):
    m = (T >= a) & (T < a + 30)
    if m.sum() < 5: continue
    G.append(-1e6 * np.polyfit(T[m] - T[m].mean(), np.log(fr[m]), 1)[0]); FF.append(fr[m].mean())
G, FF = np.array(G), np.array(FF); near = np.array([min(abs(x - q) for q in PK) < 0.012 for x in FF])
dT = np.diff(T); jit = 1e3 * (dT - np.convolve(dT, np.ones(31) / 31, 'same'))
mad = lambda x: 1.4826 * np.median(np.abs(x - np.median(x)))
rows = []
for lo in np.arange(0.4, 1.88, 0.1):
    k = (FF >= lo) & (FF < lo + 0.1) & ~near; j = (fr[1:] >= lo) & (fr[1:] < lo + 0.1); j[:15] = j[-15:] = False
    rows.append((lo + 0.05, k.sum(), np.median(G[k]) if k.sum() else np.nan, mad(G[k]) if k.sum() >= 3 else np.nan, mad(jit[j])))
rows = np.array(rows)
np.savetxt(f'{OUT}/spin2hz_noise.csv', rows, delimiter=',', fmt='%.4f',
           header='f_center,n_30s_blocks_offpeak,median_gamma30_uHz,robust_sd_gamma30_uHz,robust_sd_turn_period_ms')
fig, ax = plt.subplots(1, 3, figsize=(14, 4.4))
ax[0].plot(FF[near], G[near], 'o', color='#c4c4c4', ms=4, label='within 0.012 Hz of a peak')
ax[0].plot(FF[~near], G[~near], 'o', color=BLUE, ms=4.5, label='between peaks')
ax[0].set_ylim(150, 450); ax[0].set_xlabel('rotation rate f (Hz)'); ax[0].set_ylabel('γ over 30-s blocks (µHz)')
ax[0].set_title('Damping in fixed 30-s blocks', fontsize=11, color=INK, loc='left'); ax[0].legend(frameon=False, fontsize=9, loc='upper right')
ok = np.isfinite(rows[:, 4])
ax[1].plot(rows[ok, 0], rows[ok, 4], 'o-', color=BLUE, lw=2, ms=6, mec='white')
ax[1].set_ylim(0, 0.3); ax[1].set_xlabel('rotation rate f (Hz)'); ax[1].set_ylabel('turn-period jitter (ms)')
ax[1].set_title('Turn-time jitter', fontsize=11, color=INK, loc='left')
ax[2].plot(mod[:, 1], mod[:, 4], '.', color=BLUE, ms=5); ax[2].plot(mod[:, 1], mod[:, 5], '.', color=ORANGE, ms=5)
ax[2].text(0.62, 45, '1× per turn', color=BLUE, fontsize=10); ax[2].text(0.62, 4, '2× per turn', color=ORANGE, fontsize=10)
ax[2].set_ylim(0, 55); ax[2].set_xlabel('rotation rate f (Hz)'); ax[2].set_ylabel('within-turn rate modulation (deg/s)')
ax[2].set_title('Within-turn modulation of the angle', fontsize=11, color=INK, loc='left')
fig.tight_layout(); fig.savefig(f'{OUT}/spin2hz_noise.png', dpi=160); plt.close(fig)
print('f   n30  median   robust_sd_g30   jitter_ms')
for r in rows: print(f'{r[0]:.2f} {r[1]:3.0f} {r[2]:6.1f} {r[3]:6.1f} {r[4]:6.3f}')
