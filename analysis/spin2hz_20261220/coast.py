#!/usr/bin/env python3
"""2026-12-20 free coast from 1.88 Hz (field off, + dir, laser off): local gamma vs speed against f = NF/n,
and the within-turn rate modulation vs speed. Read-only. usage: python3 coast.py  (writes figures + coast_*.csv here)"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(REPO, 'analysis', 'tilt_tuning_20261123'))
from tilt_readout import read_window, turns, FPS
DB = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup')
TRK = f'{DB}/2026-12-20/spin2hz/tracker/blob_live_gps1481829256.csv'
FREE17 = f'{DB}/2026-12-17/coast_1hz/tracker/blob_live_gps1481599212.csv'
T0, T1 = 1797794469.0 + 2, 1797800884.0      # run_log: stage 3 from 14:21:09, coast end 16:08:04 (host, EST)
NF = 12.77                                    # main series n*f from the 12-17 coast (night_gov1hz_20261217 README)

def load(path, t0, t1, d=1):
    R = read_window(path, t0, t1); k, h, a, rr, n = R.T[:5]
    t = k / FPS; t = t + np.median(h - t) - t0                 # frame-count clock, anchored to host time
    th = np.degrees(np.unwrap(np.radians(a)))
    tr, drop = turns(t, th, d, n >= 0.5)
    return t, th, n, tr, drop

def local(T, F, w=15):
    Fs = np.convolve(F, np.ones(w) / w, 'valid'); return Fs, -1e6 * np.gradient(np.log(Fs), T[w // 2:-(w // 2)])

t, th, ncc, tr, drop = load(TRK, T0, T1)
print(f'{len(t)} frames, {len(tr)} turns ({drop} dropped), f {tr[0,1]:.4f} -> {tr[-1,1]:.4f} Hz, {t[-1]:.0f} s')
f15, g15 = local(tr[:, 0], tr[:, 1], 15); f5, g5 = local(tr[:, 0], tr[:, 1], 5)
_, _, _, tr17, _ = load(FREE17, 1797564000, 1797567250)
f17, g17 = local(tr17[:, 0], tr17[:, 1], 15)

# bands: median local gamma (15-turn) and sem from 60-s blocks
edges = np.array([0.40, 0.45, 0.50, 0.55, 0.60, 0.70, 0.80, 0.90, 1.00, 1.10, 1.20, 1.30, 1.40, 1.50, 1.60, 1.70, 1.80, 1.89])
rows = []
for lo, hi in zip(edges[:-1], edges[1:]):
    m = (tr[:, 1] >= lo) & (tr[:, 1] < hi); T, F = tr[m, 0], tr[m, 1]
    if m.sum() < 30: continue
    p = np.polyfit(T - T.mean(), np.log(F), 1); g = -1e6 * p[0]
    blk = [(-1e6 * np.polyfit(T[s], np.log(F[s]), 1)[0]) for s in np.array_split(np.arange(len(T)), max(2, int((T[-1] - T[0]) // 60)))]
    rows.append((lo, hi, m.sum(), g, np.std(blk, ddof=1) / np.sqrt(len(blk)), np.median(g15[(f15 >= lo) & (f15 < hi)])))
np.savetxt(f'{HERE}/coast_bands.csv', rows, delimiter=',', fmt='%.4f', header='f_lo,f_hi,turns,gamma_linfit_uHz,sem_60s_blocks,median_local15')
print('band        turns  gamma(lin fit)  sem   median local15')
for r in rows: print(f'{r[0]:.2f}-{r[1]:.2f}  {r[2]:5.0f}   {r[3]:7.1f}      {r[4]:5.1f}  {r[5]:7.1f}')

# peaks: local gamma (5-turn) / running median (+-0.03 f) near each NF/n
print('n   NF/n   max local5 / running median within +-0.004 Hz')
pk = []
for n_ in range(6, 33):
    fc = NF / n_
    if not (tr[-1, 1] + 0.005 < fc < tr[0, 1] - 0.01): continue
    near = np.abs(f5 - fc) < 0.004; ref = (np.abs(f5 - fc) > 0.01) & (np.abs(f5 - fc) < 0.04)
    if near.sum() < 3: continue
    r_ = np.max(g5[near]) / np.median(g5[ref]); pk.append((n_, fc, r_, f5[near][np.argmax(g5[near])]))
    print(f'{n_:2d}  {fc:.3f}  {r_:4.2f}  at {pk[-1][3]:.4f}')
ctl = []
for n_ in range(6, 32):
    fc = NF / (n_ + 0.5)                      # control: midway between neighbouring NF/n
    if not (tr[-1, 1] + 0.005 < fc < tr[0, 1] - 0.01): continue
    near = np.abs(f5 - fc) < 0.004; ref = (np.abs(f5 - fc) > 0.01) & (np.abs(f5 - fc) < 0.04)
    if near.sum() >= 3: ctl.append((n_ + 0.5, fc, np.max(g5[near]) / np.median(g5[ref])))
ctl = np.array(ctl); print('control (NF/(n+0.5)):', ' '.join(f'{r[0]:.1f}:{r[2]:.2f}' for r in ctl))
for lo, hi in ((0.66, 1.9), (0.39, 0.66)):
    a_ = [p[2] for p in pk if lo < p[1] < hi]; b_ = ctl[(ctl[:, 1] > lo) & (ctl[:, 1] < hi), 2]
    print(f'{lo}-{hi} Hz: at NF/n median {np.median(a_):.2f} (n={len(a_)}), control median {np.median(b_):.2f} (n={len(b_)}), control max {b_.max():.2f}')
np.savetxt(f'{HERE}/coast_peaks_control.csv', ctl, delimiter=',', fmt='%.4f', header='n_plus_half,f,max_local5_over_median')
np.savetxt(f'{HERE}/coast_peaks.csv', pk, delimiter=',', fmt='%.4f', header='n,NF_over_n,max_local5_over_median,f_at_max')

# within-turn modulation: 1x and 2x harmonics of angle residual in 30 s windows -> rate amplitude (deg/s)
mod = []
for s in np.arange(0, t[-1] - 30, 30):
    m = (t >= s) & (t < s + 30) & (ncc >= 0.5); tt, y = t[m], th[m]
    if len(tt) < 500: continue
    p = np.polyfit(tt - tt.mean(), y, 3); res = y - np.polyval(p, tt - tt.mean()); ph = np.radians(np.polyval(p, tt - tt.mean()))
    X = np.column_stack([np.cos(ph), np.sin(ph), np.cos(2 * ph), np.sin(2 * ph), np.ones_like(ph)])
    c, *_ = np.linalg.lstsq(X, res, rcond=None); f = np.polyval(np.polyder(p), 0) / 360
    A1, A2 = np.hypot(c[0], c[1]), np.hypot(c[2], c[3])
    mod.append((s, f, A1, A2, 2 * np.pi * f * A1, 2 * np.pi * 2 * f * A2, np.std(res - X @ c)))
mod = np.array(mod)
np.savetxt(f'{HERE}/coast_modulation.csv', mod, delimiter=',', fmt='%.5f', header='t_s,f_hz,A1_deg,A2_deg,rate1_degps,rate2_degps,resid_rms_deg')

fig, ax = plt.subplots(3, 1, figsize=(13, 11))
ax[0].plot(f15, g15, '-', lw=0.7, color='C0', label='12-20 free coast from 1.88 Hz (15-turn)')
ax[0].plot(f17, g17, '-', lw=0.7, color='C1', alpha=0.7, label='12-17 free coast from 1 Hz (15-turn)')
for a_, lo, hi in ((ax[0], 0.39, 1.9), (ax[1], 0.85, 1.9)):
    for n_ in range(6, 33):
        if lo < NF / n_ < hi: a_.axvline(NF / n_, color='r', lw=0.5, ls=':'); a_.text(NF / n_, 0.97, f'{n_}', transform=a_.get_xaxis_transform(), fontsize=7, color='r', ha='center')
    a_.set_xlim(lo, hi); a_.set_ylabel('local γ (µHz)')
ax[0].set_ylim(100, 700); ax[0].legend(fontsize=8, loc='upper right')
ax[0].set_title(f'local γ = −d ln f/dt vs speed; red: f = {NF} Hz / n')
ax[1].plot(f5, g5, '-', lw=0.5, color='C0'); ax[1].set_ylim(0, 900); ax[1].set_title('12-20 coast, 5-turn smoothing, above 0.85 Hz')
ax[2].plot(mod[:, 1], mod[:, 4], '.', label='1× per turn'); ax[2].plot(mod[:, 1], mod[:, 5], '.', label='2× per turn')
ax[2].set_xlabel('rotation rate f (Hz)'); ax[2].set_ylabel('rate modulation amplitude (deg/s)'); ax[2].legend(fontsize=8)
ax[2].set_title('within-turn rate modulation from tracker angle (30 s windows)')
fig.tight_layout(); fig.savefig(f'{HERE}/coast_spin2hz.png', dpi=110)
print('modulation (f, rate1, rate2):'); [print(f'  {r[1]:.2f}  {r[4]:5.1f}  {r[5]:5.1f}') for r in mod[::12]]

# all strong peaks in the 15-turn local gamma (> 1.6x the running median over +-0.05 Hz), with n*f for the nearest NF/n
from scipy.signal import find_peaks
med = np.array([np.median(g15[np.abs(f15 - x) < 0.05]) for x in f15])
ix, _ = find_peaks(g15 / med, height=1.6, distance=40)
print('strong peaks (15-turn): f, gamma, ratio, f*n for n = round(NF/f), f*(n+0.5) nearest')
with open(f'{HERE}/coast_strong_peaks.csv', 'w') as fh:
    fh.write('f_hz,local15_uHz,ratio_to_median,n_nearest,n_times_f\n')
    for i in ix:
        n_ = round(NF / f15[i]); print(f'  {f15[i]:.4f}  {g15[i]:6.0f}  {g15[i]/med[i]:4.2f}  n={n_:2d} n*f={n_*f15[i]:.3f}   2f*m: m={round(2*NF/f15[i])} -> {round(2*NF/f15[i])*f15[i]:.3f}')
        fh.write(f'{f15[i]:.4f},{g15[i]:.1f},{g15[i]/med[i]:.2f},{n_},{n_*f15[i]:.4f}\n')
