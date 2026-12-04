#!/usr/bin/env python3
"""T0 summary: clip-averaged z spectra from fz_sidecam.py, line search, and a synthetic-line injection for the
detection limit (Mac, 2026-12-04). Read-only.

usage: python3 fz_summary.py OUT_PNG LABEL=PREFIX [LABEL=PREFIX ...]
For each set: mean ASD of plate, screw and plate - screw; narrow lines 5-200 Hz in plate - screw (bin > 3x the running
median of the mean PSD) and whether screw alone has them; injection of a sine (0.2, 0.5, 1, 2 um amplitude,
random phase per clip, at 25 Hz away from the 33.5 Hz line) into the plate series, reported as the recovered peak SNR in the mean PSD.
"""
import sys
import numpy as np
from scipy.signal import welch
from scipy.ndimage import median_filter
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

FS, UM_PER_PX = 424.8, 1000 / 9.3


def psd(x):
    return welch((x - x.mean()) * UM_PER_PX, FS, nperseg=4096, detrend='linear')


def lines(f, p, lo=5, hi=200, k=3.0):
    base = median_filter(p, 41, mode='nearest')
    m = (f > lo) & (f < hi) & (p > k * base)
    return [(round(f[i], 2), round(p[i] / base[i], 1)) for i in np.where(m)[0]]


def main():
    out, sets = sys.argv[1], [s.split('=', 1) for s in sys.argv[2:]]
    fig, ax = plt.subplots(len(sets), 1, figsize=(10, 3.6 * len(sets)), squeeze=False)
    rng = np.random.default_rng(0)
    for (lab, pre), a in zip(sets, ax[:, 0]):
        S = np.load(pre + '_series.npz')
        n = len(S.files)
        P = {'plate': [], 'screw': [], 'diff': []}
        for k in S.files:
            pl, sc = S[k]
            for name, x in (('plate', pl), ('screw', sc), ('diff', pl - sc)):
                f, p = psd(x); P[name].append(p)
        M = {k: np.mean(v, 0) for k, v in P.items()}
        print(f'== {lab}: {n} clips')
        m = (f > 5) & (f < 200)
        for k in M:
            print(f'  {k:5s} median ASD 5-200 Hz {np.sqrt(np.median(M[k][m])):.3f} um/rtHz')
        ld, ls = lines(f, M['diff']), lines(f, M['screw'])
        print(f'  lines in plate-screw (f, x running median): {ld}')
        print(f'  lines in screw alone: {ls}')
        i33 = (f > 33.0) & (f < 34.2)
        base = median_filter(M['diff'], 41, mode='nearest')
        print(f'  33.0-34.2 Hz: max mean PSD / running median = {np.max(M["diff"][i33] / base[i33]):.2f}')
        print('  per clip: f_peak (Hz, 30 s FFT, Hann), line amplitude (um, Welch power 33.0-34.2 Hz above the 30-37 Hz median)')
        for k in S.files:
            pl, sc = S[k]; x = (pl - sc - np.mean(pl - sc)) * UM_PER_PX
            X = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2; ff = np.fft.rfftfreq(len(x), 1 / FS)
            j = (ff > 32.5) & (ff < 34.5); fpk = ff[j][np.argmax(X[j])]
            fw, pw = psd(pl - sc); b = np.median(pw[(fw > 30) & (fw < 37)])
            amp = np.sqrt(2 * max(np.sum(pw[(fw > 33.0) & (fw < 34.2)] - b) * (fw[1] - fw[0]), 0))
            print(f'    {k[:30]}  f_peak {fpk:.3f}  amp {amp:5.2f}')
        i25 = (f > 24.8) & (f < 25.2)
        for amp_nm in (200, 500, 1000, 2000):
            Q = []
            for k in S.files:
                pl, sc = S[k]
                tt = np.arange(len(pl)) / FS
                inj = pl + (amp_nm / 1000 / UM_PER_PX) * np.sin(2 * np.pi * 25.0 * tt + rng.uniform(0, 2 * np.pi))
                Q.append(psd(inj - sc)[1])
            q = np.mean(Q, 0)
            print(f'  injected {amp_nm} nm at 25 Hz: peak / running median = {np.max(q[i25] / base[i25]):.1f}')
        for k, c in (('diff', 'C0'), ('screw', 'C1'), ('plate', 'C2')):
            a.semilogy(f, np.sqrt(M[k]), c, lw=0.7, label=k if k != 'diff' else 'plate - screw')
        a.axvline(33.5, color='k', ls=':', lw=0.8)
        a.set_xlim(2, 212); a.set_ylabel('ASD (um/rtHz)'); a.set_title(f'{lab}: mean of {n} clips (30 s, 424.8 fps)')
        a.legend(loc='upper right', fontsize=8)
    ax[-1, 0].set_xlabel('frequency (Hz); dotted: 33.5 Hz LES line')
    fig.tight_layout(); fig.savefig(out, dpi=120); print('->', out)


if __name__ == '__main__':
    main()
