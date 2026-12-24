"""Free-line frequency per segment of the Pb-212 tracking run, to test whether the rotor's resonance moved (12-24).

For each segment file (LES_YAW / LES_PIT / LES_SUM, as saved by charge_track_loop), Welch PSD with 40 s segments
(0.025 Hz bins); the free line is the PSD-weighted centroid of the peak in 33.25-34.3 Hz (well clear of the 33.05 Hz drive,
whose leakage is checked against the bin at 33.25), and its amplitude is the band rms above the local floor. The drive
response at 33.05 Hz is the PSD peak within +-0.03 Hz. LES_SUM is the segment median.
Usage: python3 analysis/charge_vstar/freeline_track.py FE_DIR [--out PNG]
"""
import argparse
import datetime as dt
import glob
import os
import re
import h5py
import numpy as np
from scipy.signal import welch
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

FE_T0 = 1482104327
T0_EST = dt.datetime(2026, 12, 23, 12, 52, 0)
BAND = (33.25, 34.3)
F_DRIVE = 33.05
BLUE, ORANGE, INK = '#257de0', '#f47230', '#191919'


def read(fn):
    with h5py.File(fn) as f:
        g = float(f['segments/gps_start'][0])
        x = f['data'][:].astype(float)
        fs = float(f['data'].attrs.get('sample_rate', 0)) or None
    return g, x, fs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('fe')
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'freeline_track.png'))
    a = ap.parse_args()
    rows = []
    for fy in sorted(glob.glob(f'{a.fe}/seg*_Y1_RDS-LES_YAW_*.h5')):
        seg = int(re.search(r'seg(\d+)_', fy).group(1))
        r = dict(seg=seg)
        for ch in ('YAW', 'PIT', 'SUM'):
            fn = fy.replace('LES_YAW', f'LES_{ch}')
            if not os.path.exists(fn):
                break
            g, x, _ = read(fn)
            g1, g2 = map(int, re.search(r'_(\d{10})_(\d{10})\.h5$', fn).groups())   # file spans g1-g2 (FE GPS)
            fs = 2 ** round(np.log2(len(x) / (g2 - g1)))                              # front-end rates are powers of 2
            r['gps'], r['fs'], r['dur'] = g, fs, len(x) / fs
            if ch == 'SUM':
                r['SUM'] = np.median(x)
                continue
            f, p = welch(x - x.mean(), fs=fs, nperseg=int(40 * fs))
            df = f[1] - f[0]
            band = (f >= BAND[0]) & (f <= BAND[1])
            floor = np.median(p[(f >= 35.5) & (f <= 37.5)])
            pk = p[band] - floor
            pk[pk < 0] = 0
            i = np.argmax(p[band])
            lo, hi = max(i - 4, 0), i + 5          # +-0.1 Hz around the peak
            w = pk[lo:hi]
            r[f'{ch}_f'] = np.sum(f[band][lo:hi] * w) / np.sum(w) if w.sum() > 0 else np.nan
            r[f'{ch}_fpk'] = f[band][i]
            r[f'{ch}_rms'] = np.sqrt(pk.sum() * df)
            r[f'{ch}_peak_over_floor'] = p[band][i] / floor
            d = (f > F_DRIVE - 0.03) & (f < F_DRIVE + 0.03)
            r[f'{ch}_drive'] = np.sqrt(p[d].max() * df * 1.5)   # Hann ENBW 1.5 bins
        else:
            rows.append(r)
    if not rows:
        raise SystemExit('no complete segments')
    keys = list(rows[0])
    csv = os.path.splitext(a.out)[0] + '.csv'
    with open(csv, 'w') as fo:
        fo.write(','.join(keys) + '\n')
        for r in rows:
            fo.write(','.join(f'{r[k]:.6g}' for k in keys) + '\n')
    t = [T0_EST + dt.timedelta(seconds=r['gps'] + r['dur'] / 2 - FE_T0) for r in rows]
    fig, ax = plt.subplots(4, 1, figsize=(11, 10), sharex=True)
    for ch, col, mk in (('YAW', BLUE, 'o'), ('PIT', ORANGE, 's')):
        ax[0].plot(t, [r[f'{ch}_f'] for r in rows], mk + '-', ms=4, lw=1, color=col, label=f'{ch} free line (centroid)')
        ax[1].plot(t, [r[f'{ch}_rms'] for r in rows], mk + '-', ms=4, lw=1, color=col, label=f'{ch} free-line rms, {BAND[0]}-{BAND[1]} Hz')
        ax[2].plot(t, [r[f'{ch}_drive'] for r in rows], mk + '-', ms=4, lw=1, color=col, label=f'{ch} response at {F_DRIVE} Hz (both levels mixed)')
    ax[3].plot(t, [r['SUM'] for r in rows], 'o-', ms=4, lw=1, color=INK, label='LES_SUM median')
    ax[0].axhline(F_DRIVE, color='#00b894', lw=1)
    ax[0].set_ylabel('frequency (Hz)')
    ax[1].set_ylabel('counts rms'); ax[1].set_yscale('log')
    ax[2].set_ylabel('counts (sine amplitude)')
    ax[3].set_ylabel('LES_SUM')
    for x in ax:
        x.legend(fontsize=8, loc='best'); x.grid(alpha=.3)
    ax[3].xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
    ax[3].set_xlabel('time (EST, 12-23 to 12-24), segment centres')
    ax[0].set_title('Pb-212 tracking run: free-line frequency, its size, the driven response and the light level, per segment', fontsize=10)
    fig.text(.01, .005, 'M: LES spectra per segment (Welch, 40 s, Hann). The free line is the undriven motion near the resonance; '
             'its frequency is a proxy for f0 (offset from f0 not known).', fontsize=7, color='#666')
    fig.tight_layout(rect=(0, .015, 1, 1))
    fig.savefig(a.out, dpi=130)
    print('wrote', a.out, csv, len(rows), 'segments')


if __name__ == '__main__':
    main()
