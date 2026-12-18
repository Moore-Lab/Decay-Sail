#!/usr/bin/env python3
"""Is there a ~12.8 Hz motion in LES/PD during the 12-17 free coast from 1 Hz? Spectrogram 8-18 Hz vs time and rotation rate,
and the amplitude of each rotation harmonic k*f that passes 10-16 Hz. usage: mode128.py OUT_PNG"""
import glob, sys, os
import numpy as np, h5py
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.signal import spectrogram
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'tilt_tuning_20261123'))
from tilt_readout import read_window, turns, FPS
DB = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-17/coast_1hz')
OFF = -315944593.0   # FE - host near 23:30 (worker2 session, live pair; drift 1.23e-3 s/s, ~±3 s over this window)
T0, T1 = 1797564000, 1797567250
R = read_window(f'{DB}/tracker/blob_live_gps1481599212.csv', T0, T1); k, h, a, rr, n = R.T; t = k / FPS; t = t + np.median(h - t)
tr, _ = turns(t - T0, np.degrees(np.unwrap(np.radians(a))), 1, n >= 0.5); Tt, Ft = tr[:, 0] + T0, tr[:, 1]   # host time, Hz
out = {}
for ch in ('LES_PIT', 'LES_YAW', 'LES_SUM', 'PD'):
    f = h5py.File(glob.glob(f'{DB}/fe/Y1_RDS-{ch}_IN1_DQ_*.h5')[0]); g0 = float(f['segments/gps_start'][0]); x = f['data'][:].astype(float)
    fr, ts, S = spectrogram(x - x.mean(), 1024, nperseg=8192, noverlap=4096)   # 8 s, 0.125 Hz
    th = g0 + ts - OFF; m = (th > Tt[0]) & (th < Tt[-1])
    out[ch] = (fr, th[m], S[:, m], np.interp(th[m], Tt, Ft))
fr, th, S, frot = out['LES_PIT']
fig, ax = plt.subplots(2, 1, figsize=(12, 9))
b = (fr > 8) & (fr < 18)
ax[0].pcolormesh(frot, fr[b], np.log10(S[b] + 1e-12), shading='auto', cmap='viridis')
for kk in range(8, 25): ax[0].plot(frot, kk * frot, 'w-', lw=0.3, alpha=0.5)
ax[0].axhline(12.8, color='r', lw=0.6, ls=':'); ax[0].set_xlim(frot.max(), frot.min()); ax[0].set_ylabel('LES PIT frequency (Hz)')
ax[0].set_xlabel('rotation rate (Hz)  (time runs left to right)'); ax[0].set_title('LES PIT spectrogram, 12-17 free coast; white: k·f; red: 12.8 Hz')
# harmonic amplitude vs its frequency: for each window, power at k*f (nearest bin) for k with 10<k f<16
for ch, col in (('LES_PIT', 'C0'), ('LES_SUM', 'C2'), ('PD', 'C3')):
    fr, th, S, frot = out[ch]; F, A = [], []
    for j in range(S.shape[1]):
        for kk in range(6, 40):
            fk = kk * frot[j]
            if 10 < fk < 16: i = np.argmin(abs(fr - fk)); F.append(fk); A.append(np.sqrt(S[i - 1:i + 2, j].sum()))
    F, A = np.array(F), np.array(A); o = np.argsort(F)
    ax[1].semilogy(F, A / np.median(A), '.', ms=2, color=col, label=ch)
ax[1].axvline(12.80, color='r', lw=0.6, ls=':'); ax[1].axvline(12.93, color='m', lw=0.6, ls=':')
ax[1].set_xlabel('harmonic frequency k·f (Hz)'); ax[1].set_ylabel('harmonic amplitude / median'); ax[1].legend(markerscale=6)
ax[1].set_title('rotation-harmonic amplitude vs its frequency (all k): a resonance shows as a peak at one frequency')
fig.tight_layout(); fig.savefig(sys.argv[1], dpi=110)
# numbers: amplitude ratio near 12.8 vs 11-12 and 13.5-15
for ch in out:
    fr, th, S, frot = out[ch]; F, A = [], []
    for j in range(S.shape[1]):
        for kk in range(6, 40):
            fk = kk * frot[j]
            if 10 < fk < 16: i = np.argmin(abs(fr - fk)); F.append(fk); A.append(np.sqrt(S[i - 1:i + 2, j].sum()))
    F, A = np.array(F), np.array(A); base = np.median(A[((F > 11) & (F < 12.3)) | ((F > 13.4) & (F < 15))])
    for lo, hi in ((12.70, 12.86), (12.86, 13.0)):
        print(f'{ch}: harmonics at {lo}-{hi} Hz: median amp {np.median(A[(F > lo) & (F < hi)]) / base:.1f}x the 11-12.3/13.4-15 Hz median')
