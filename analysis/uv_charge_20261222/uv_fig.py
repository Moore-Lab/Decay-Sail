"""New rotor, 2026-12-22: did the UV LED change the rotor charge? Two runs (UV run 1, sham + UV run 2).

Method (D): drive V1 at 33.34 Hz (amp 400 counts) while stepping V_dc between 1000 and 4000. The driven force is
proportional to (V_dc - V*), with V* set by the rotor charge, so the amplitude ratio rho = A(4000)/A(1000) moves if the
charge moves. A gain change (beam, alignment, Q) scales both levels together and leaves rho alone.

Lock-in of LES YAW and PIT at the drive frequency, from the raw front-end data (Dropbox charge_newrotor/uv*/fe),
constant-V_dc stretches found from V1_OUT_DQ, first 4 s of each stretch dropped, Hann windows of <= 10 s.
Run: python3 analysis/uv_charge_20261222/uv_fig.py
"""
import os
import glob
import h5py
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

D = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-22/charge_newrotor')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uv_charge_20261222.png')
F_DRIVE, FS = 33.34, 1024
BLUE, ORANGE, AQUA, GREY, INK, INK2 = '#257de0', '#f47230', '#00b894', '#9c9c9c', '#191919', '#666666'

# LED and sham times, FE GPS. From the worker2 event logs (uv*_events_20261222.csv); typed times, so +-~5 s (A).
RUNS = {
    'UV run 1 (14:22 EST)': dict(dir='uv', led=[(1482023437, 1482023640)], sham=[],
                                 note='LED times uncertain: on soon after 1482023437, off between 1482023625 and 1482023656'),
    'Sham + UV run 2 (15:23 EST)': dict(dir='uv2', led=[(1482027591, 1482027843)],
                                        sham=[(1482027108, 1482027288)],
                                        note='sham: same cues, nothing switched'),
}


def load(run_dir, chan):
    fn = glob.glob(f'{D}/{run_dir}/fe/Y1_RDS-{chan}_*.h5')[0]
    with h5py.File(fn) as f:
        return f['segments/gps_start'][0], f['data'][:].astype(float)


def windows(v1, t0, maxlen=10.0, drop=4.0):
    """Constant-V_dc stretches from V1 (0.25 s block means), split into windows of <= maxlen s."""
    b = FS // 4
    nb = len(v1) // b
    lev = np.round(v1[:nb * b].reshape(nb, b).mean(1) / 1000) * 1000   # 1000 / 4000 / 0
    out, i = [], 0
    while i < nb:
        j = i
        while j < nb and lev[j] == lev[i]:
            j += 1
        if lev[i] in (1000, 4000):
            s, e = (i * b + int(drop * FS)), j * b - FS // 2
            n = int(maxlen * FS)
            k = s
            while e - k >= int(5 * FS):
                kk = min(k + n, e)
                out.append((k, kk, lev[i]))
                k = kk
        i = j
    return out


def lockin(x, v1, k, kk):
    seg = slice(k, kk)
    t = np.arange(k, kk) / FS
    w = np.hanning(kk - k)
    e = np.exp(-2j * np.pi * F_DRIVE * t) * w
    X = 2 * np.sum((x[seg] - x[seg].mean()) * e) / w.sum()
    V = 2 * np.sum((v1[seg] - v1[seg].mean()) * e) / w.sum()
    return X * np.exp(-1j * np.angle(V)), abs(V)                          # phase referenced to V1


def analyse(cfg):
    t0, v1 = load(cfg['dir'], 'OUTS_V1_OUT_DQ')
    res = {}
    for ch in ('YAW', 'PIT'):
        _, x = load(cfg['dir'], f'LES_{ch}_IN1_DQ')
        wins = windows(v1, t0)
        tm = np.array([t0 + (k + kk) / 2 / FS for k, kk, _ in wins])
        lv = np.array([l for _, _, l in wins])
        li = [lockin(x, v1, k, kk) for k, kk, _ in wins]
        # keep only windows with the full AC drive throughout (drops the ring-up at AC start and the AC-off edge)
        ok = np.array([abs(va - 400) < 10 for _, va in li]) & (tm > tm[0] + 10)
        wins = [w for w, o in zip(wins, ok) if o]
        tm, lv = tm[ok], lv[ok]
        amp = np.array([abs(X) for (X, _), o in zip(li, ok) if o])
        # rho for each 4000 window: against the 1000 windows just before and just after it
        rho = []
        for i in np.where(lv == 4000)[0]:
            nb = [j for j in (i - 1, i + 1) if 0 <= j < len(lv) and lv[j] == 1000]
            if nb:
                rho.append((tm[i], amp[i] / np.mean(amp[nb])))
        res[ch] = dict(t=tm, lev=lv, amp=amp, rho=np.array(rho))
    return t0, res


def main():
    plt.rcParams.update({'font.size': 9, 'axes.edgecolor': GREY, 'axes.labelcolor': INK, 'xtick.color': INK2,
                         'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})
    fig, ax = plt.subplots(2, 2, figsize=(12, 7.6), gridspec_kw=dict(width_ratios=[1.6, 1]))
    for r, (name, cfg) in enumerate(RUNS.items()):
        t0, res = analyse(cfg)
        y = res['YAW']
        tmin = lambda t: (np.asarray(t) - y['t'][0]) / 60
        a = ax[r, 0]
        for lo, hi in cfg['led']:
            for axx in ax[r]:
                pass
            a.axvspan(tmin(lo), tmin(hi), color=AQUA, alpha=0.18, lw=0)
            a.text(tmin((lo + hi) / 2), 0.97, 'UV LED on', transform=a.get_xaxis_transform(), ha='center',
                   va='top', color=INK2, fontsize=8)
        for lo, hi in cfg['sham']:
            a.axvspan(tmin(lo), tmin(hi), color=GREY, alpha=0.15, lw=0)
            a.text(tmin((lo + hi) / 2), 0.97, 'sham (nothing switched)', transform=a.get_xaxis_transform(),
                   ha='center', va='top', color=INK2, fontsize=8)
        for lev, col in ((4000, ORANGE), (1000, BLUE)):
            m = y['lev'] == lev
            a.plot(tmin(y['t'][m]), y['amp'][m], 'o', ms=5, color=col, mec='white', mew=0.6,
                   label=f'V_dc {lev}')
        a.set(ylabel='LES YAW at 33.34 Hz (counts)', ylim=(0, None),
              title=f'{name}: driven amplitude')
        a.legend(frameon=False, fontsize=8, loc='center right')
        if r == 1:
            a.set_xlabel('minutes from start of run')

        b = ax[r, 1]
        before_after = []
        for ch, mk, col in (('YAW', 'o', INK), ('PIT', 's', INK2)):
            rr = res[ch]['rho']
            led_lo = cfg['led'][0][0]
            pre, post = rr[rr[:, 0] < led_lo, 1], rr[rr[:, 0] > led_lo, 1]
            if cfg['sham']:                    # run 2: before sham / between sham and UV / after UV
                s0 = cfg['sham'][0][0]
                grp = [rr[rr[:, 0] < s0, 1], rr[(rr[:, 0] > s0) & (rr[:, 0] < led_lo), 1], post]
                labs = ['before sham', 'after sham,\nbefore UV', 'after UV']
            else:
                grp, labs = [pre, post], ['before UV', 'after UV']
            xs = np.arange(len(grp)) + (0.12 if ch == 'PIT' else -0.12)
            for xi, g in zip(xs, grp):
                b.plot(np.full(len(g), xi) + np.random.default_rng(1).uniform(-0.04, 0.04, len(g)), g, mk,
                       ms=4, color=GREY, alpha=0.7, mec='none')
            mu = [g.mean() for g in grp]
            se = [g.std(ddof=1) / np.sqrt(len(g)) for g in grp]
            b.errorbar(xs, mu, se, fmt=mk, ms=7, color=col, capsize=3, lw=1.5, label=ch)
            before_after.append((ch, mu, se, [len(g) for g in grp]))
        b.set_xticks(range(len(labs)), labs)
        b.set(ylabel='ratio A(4000) / A(1000)', title='charge indicator: ratio of the two levels')
        b.legend(frameon=False, fontsize=8, loc='lower right')
        print(name)
        for ch, mu, se, n in before_after:
            print('  ', ch, '  '.join(f'{m:.2f}+-{s:.2f} (n{k})' for m, s, k in zip(mu, se, n)))
        amp = y['amp']; t = y['t']
        for lev in (1000, 4000):
            m = y['lev'] == lev
            lo = cfg['led'][0][0]
            pre_m = m & (t < lo) & (t > lo - 400); post_m = m & (t > cfg['led'][0][1])
            print(f'   YAW A({lev}) before {amp[pre_m].mean():.2f} after {amp[post_m].mean():.2f} '
                  f'change {100*(amp[post_m].mean()/amp[pre_m].mean()-1):+.1f}%')

    fig.suptitle('New rotor, 2026-12-22: UV and the charge indicator. Run 1 rose; run 2 (with a sham) did not reproduce it',
                 color=INK, fontsize=11, x=0.01, ha='left')
    fig.text(0.01, 0.005, 'Left: each point is a <=10 s lock-in window. Right: grey = each 4000 window over its '
             'neighbouring 1000 windows; black/dark = group mean +- standard error.\nIf UV changed the charge, the '
             'ratio would move; a change of the light/gain scales both levels and leaves the ratio alone. '
             'LED times are typed (+-~5 s). Data: Dropbox spinup/2026-12-22/charge_newrotor/.',
             color=INK2, fontsize=8)
    fig.tight_layout(rect=(0, 0.045, 1, 0.97))
    fig.savefig(OUT, dpi=150)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
