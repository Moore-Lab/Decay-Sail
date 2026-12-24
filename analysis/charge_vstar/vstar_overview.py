"""Overview of the Pb-212 charge tracking: V* (phase-locked lock-in null) against clock time, with the source's calculated
activity for comparison.

Input: one or more pair CSVs written by vstar_track.py (columns gps, t_min, channel, vstar_V, sigma_V, ...).
Bins: robust medians in --bin-min windows, error = 1.4826 MAD / sqrt(n).
Activity (D): Pb-212 (T1/2 10.64 h) collected until 12:20 EST, then decaying; Bi-212 (60.55 min) grows in from zero at 12:20
(Bateman, no Bi-212 on the foil at 12:20, A). The alpha rate follows Bi-212. Shown normalised, for shape only.
Usage: python3 analysis/charge_vstar/vstar_overview.py PAIRS.csv [...] [--out PNG] [--bin-min 20]
"""
import argparse
import datetime as dt
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

FE_T0 = 1482104327          # FE GPS of foil-in, 12:52:00 EST 12-23 (worker2, read live)
T0_EST = dt.datetime(2026, 12, 23, 12, 52, 0)
T_COLLECT_END = dt.datetime(2026, 12, 23, 12, 20, 0)
EVENTS = [(dt.datetime(2026, 12, 23, 18, 13), dt.datetime(2026, 12, 23, 18, 24), 'OOM, seg 14 (not yet analysed), switch'),
          (dt.datetime(2026, 12, 23, 18, 21), dt.datetime(2026, 12, 23, 18, 44), ''),
          (dt.datetime(2026, 12, 23, 18, 44), dt.datetime(2026, 12, 23, 18, 47), '')]
# charge per volt of V* (D): Delta q = C_sum Delta V* / kappa; FEM review 12-22 (old rotor geometry, gap 0.37 mm):
# C_sum 0.458 pF, kappa 0.73 -> 3.9e6 e per V (gap 0.25-0.50 mm: 2.4e6-7.2e6 e per V). New rotor's gap not measured.
E_PER_V = 0.458e-12 / 0.73 / 1.602e-19
BLUE, ORANGE, GREY, INK, AQUA = '#257de0', '#f47230', '#9c9c9c', '#191919', '#00b894'


def est(gps):
    return [T0_EST + dt.timedelta(seconds=float(g) - FE_T0) for g in np.atleast_1d(gps)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('csv', nargs='+')
    ap.add_argument('--bin-min', type=float, default=20)
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vstar_overview.png'))
    a = ap.parse_args()
    rows = []
    for fn in a.csv:
        r = np.genfromtxt(fn, delimiter=',', names=True, dtype=None, encoding=None)
        rows.append(r)
    r = np.concatenate(rows)
    fig, ax = plt.subplots(2, 1, figsize=(11, 7.5), sharex=True, gridspec_kw=dict(height_ratios=[3, 1.1]))
    tmax = r['gps'].max()
    V0 = []
    for ch, col, mk in (('YAW', BLUE, 'o'), ('PIT', ORANGE, 's')):
        k = r['channel'] == ch
        g, v = r['gps'][k], r['vstar_V'][k]
        ax[0].plot(est(g), v, mk, ms=2.5, color=col, alpha=.18, lw=0)
        edges = np.arange(g.min(), g.max() + a.bin_min * 60, a.bin_min * 60)
        bc, bm, be = [], [], []
        for lo, hi in zip(edges[:-1], edges[1:]):
            x = v[(g >= lo) & (g < hi)]
            if len(x) >= 5:
                m = np.median(x)
                bc.append((lo + hi) / 2); bm.append(m); be.append(1.4826 * np.median(np.abs(x - m)) / np.sqrt(len(x)))
        p = np.polyfit((g - FE_T0) / 3600, v, 1)
        if ch == 'YAW':
            V0.append(bm[0])
        ax[0].errorbar(est(bc), bm, be, fmt=mk + '-', ms=5, lw=1.8, color=col, capsize=0,
                       label=f'{ch}: {a.bin_min:.0f}-min medians (straight-line slope {p[0]:+.2f} V/h overall)')
    for t1, t2, lab in EVENTS:
        if (t1 - T0_EST).total_seconds() + FE_T0 < tmax:
            for x in ax:
                x.axvspan(t1, t2, color=GREY, alpha=.25, lw=0)
            if lab: ax[0].text(t1 + (t2 - t1) / 2, ax[0].get_ylim()[0], ' ' + lab, rotation=90, fontsize=6.5, va='bottom', ha='center', color='#666')
    ax[0].set_ylabel('V* (V)\n0.0125 V/count assumed for V1')
    v0 = V0[0]
    sec = ax[0].secondary_yaxis('right', functions=(lambda v: (v - v0) * E_PER_V / 1e6, lambda q: q * 1e6 / E_PER_V + v0))
    sec.set_ylabel(f'charge change since 13:30 (10$^6$ e)\n{E_PER_V/1e6:.1f}×10$^6$ e per V, D; range 2.4–7.2', fontsize=8)
    ax[0].legend(fontsize=8, loc='upper left')
    ax[0].set_title('Charge null V* on the new rotor with the Pb-212 foil (phase-locked lock-in, drive 33.05 Hz)', fontsize=11)
    # calculated activity, normalised
    tt = np.linspace(0, (tmax - FE_T0) / 3600 + (T0_EST - T_COLLECT_END).total_seconds() / 3600, 400)   # h since 12:20
    lp, lb = np.log(2) / 10.64, np.log(2) / (60.55 / 60)
    pb = np.exp(-lp * tt)
    bi = lb / (lb - lp) * (np.exp(-lp * tt) - np.exp(-lb * tt))
    tx = [T_COLLECT_END + dt.timedelta(hours=h) for h in tt]
    ax[1].plot(tx, pb / pb.max(), '-', color=INK, lw=1.5, label='Pb-212 (betas)')
    ax[1].plot(tx, bi / bi.max(), '--', color=INK, lw=1.5, label='Bi-212 = alpha rate')
    ax[1].axvline(T0_EST, color=AQUA, lw=1.5)
    ax[1].text(T0_EST, 0.05, ' foil in 12:52', fontsize=8, color=INK)
    ax[1].set_ylabel('calculated activity\n(each normalised to 1)', fontsize=8)
    ax[1].set_ylim(0, 1.1)
    ax[1].legend(fontsize=8, loc='lower right')
    ax[1].xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
    ax[1].set_xlabel('time (EST, 12-23 to 12-24)')
    fig.text(.01, .005, 'M: lock-in (worker2 runs of vstar_track.py). D: V* model, activity curves (collection ended 12:20; '
             'no Bi-212 at 12:20 assumed). A: V/count. Not interpreted: whether V* follows the source is open.',
             fontsize=7, color='#666')
    fig.tight_layout(rect=(0, .02, 1, 1))
    fig.savefig(a.out, dpi=140)
    print('wrote', a.out)


if __name__ == '__main__':
    main()
