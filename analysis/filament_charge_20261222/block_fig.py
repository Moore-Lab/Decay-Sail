"""Block-interleaved charge runs, new rotor, 2026-12-22 (filament on/off, unbiased and biased).

Ratio rho = A(4000)/A(1000) per adjacent pair vs time, from the raw FE data, with the source-ON blocks shaded, and a fit
rho(t) = a + b t + step x ON. Same lock-in as analysis/uv_charge_20261222/uv_fig.py (reused).
Run: python3 analysis/filament_charge_20261222/block_fig.py [run ...]   (default: all runs in RUNS whose data exist)
"""
import os
import sys
import importlib.util
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('uv', os.path.join(HERE, '..', 'uv_charge_20261222', 'uv_fig.py'))
uv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(uv)

PV = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-22/zres_newrotor/postvent')
LAG = 3   # caget stamps lag the data by ~3 s (worker2)
RUNS = {
    'filament2': dict(dir=f'{PV}/filament2', f=33.31, title='Filament, no bias (0.65 V / 1.9 A), 18:17 EST',
                      on=[(1482037548, 1482037725), (1482037907, 1482038081), (1482038269, 1482038447)]),
    'filament_bias': dict(dir=f'{PV}/filament_bias', f=33.31,
                          title='Filament + bias -10 V (heater 0.65 V / 1.9 A), 18:58 EST',
                          on=[(1482040029, 1482040202), (1482040390, 1482040562), (1482040727, 1482040936)]),
    'filament_persist': dict(dir=f'{PV}/filament_persist', f=33.31, lag=0, persist=True,
                             title='Scripted: filament + bias -10 V once (0.65 V / 1.9 A), 20:09 EST',
                             on=[(1482044903, 1482045063)]),   # bias on/off = AC start + 800 / 960 s (script log)
}
BLUE, ORANGE, AQUA, GREY, INK, INK2 = uv.BLUE, uv.ORANGE, uv.AQUA, uv.GREY, uv.INK, uv.INK2


def run_one(name, cfg):
    uv.D = os.path.dirname(cfg['dir'])
    uv.F_DRIVE = cfg['f']
    sub = os.path.basename(cfg['dir'])
    t0, res = uv.analyse(dict(dir=sub))
    lag = cfg.get('lag', LAG)
    on = [(a - lag, b - lag) for a, b in cfg['on']]
    fig, ax = plt.subplots(2, 1, figsize=(11, 6.6), sharex=True)
    tref = res['YAW']['t'][0]
    tm = lambda t: (np.asarray(t) - tref) / 60
    print(name)
    for ch, col in (('YAW', INK), ('PIT', INK2)):
        rr = res[ch]['rho']
        t, r = rr[:, 0], rr[:, 1]
        x = np.array([any(a + 20 <= ti <= b for a, b in on) for ti in t], float)   # skip the ~20 s hand ramp
        if cfg.get('persist'):
            # persistent step: charge stays after the source goes off. Model rho = a + b t + s * [t > ON start];
            # pairs inside the ON window are left out (transient), sham-free check below
            keep = ~np.array([any(a <= ti <= b + 20 for a, b in on) for ti in t])
            t, r = t[keep], r[keep]
            x = (t > on[0][0]).astype(float)
        A = np.c_[np.ones_like(t), (t - t.mean()) / 100, x]
        p, *_ = np.linalg.lstsq(A, r, rcond=None)
        resid = r - A @ p
        cov = np.linalg.inv(A.T @ A) * resid.var(ddof=3)
        e = np.sqrt(np.diag(cov))
        # robust version: drop pairs more than 3 MAD from the fit
        mad = np.median(np.abs(resid - np.median(resid))) * 1.4826
        k = np.abs(resid) < 3 * mad
        p2, *_ = np.linalg.lstsq(A[k], r[k], rcond=None)
        res2 = r[k] - A[k] @ p2
        e2 = np.sqrt(np.diag(np.linalg.inv(A[k].T @ A[k]) * res2.var(ddof=3)))
        print(f'  {ch}: mean rho {r.mean():.2f}; ON step {p[2]:+.2f} +- {e[2]:.2f} ({p[2]/e[2]:+.1f} sigma); '
              f'without {np.sum(~k)} outliers {p2[2]:+.2f} +- {e2[2]:.2f} ({p2[2]/e2[2]:+.1f} sigma); n {len(r)}')
        lab = f'{ch}: ON step {p2[2]:+.2f} ± {e2[2]:.2f} (outliers removed)'
        if cfg.get('persist'):
            # the linear-drift + step fit is unstable here (drift and a late step are degenerate, and the last two
            # pairs carry a disturbed 1000 step); quote robust medians of the 5 min before and after instead
            def med(lo, hi):
                k = (t >= lo) & (t < hi)
                x = r[k]; m0 = np.median(x); mad = 1.4826 * np.median(np.abs(x - m0))
                x = x[np.abs(x - m0) < 3 * mad]
                g = np.random.default_rng(0)
                bs = [np.median(g.choice(x, len(x))) for _ in range(1000)]
                return np.median(x), np.std(bs)
            a0, b0 = on[0]
            mb, eb = med(a0 - 300, a0 - 15)
            mc, ec = med(b0 + 20, b0 + 320)
            lab = f'{ch}: median after − before {mc - mb:+.2f} ± {np.hypot(eb, ec):.2f}'
            print(f'  {ch}: robust medians before {mb:.2f} ± {eb:.2f}, after {mc:.2f} ± {ec:.2f}')
        ax[0].plot(tm(t), r, 'o' if ch == 'YAW' else 's', ms=5, color=col, label=lab)
        ax[0].plot(tm(t[~k]), r[~k], 'x', ms=8, color=ORANGE)
    for a, b in on:
        for axx in ax:
            axx.axvspan(tm(a), tm(b), color=AQUA, alpha=0.18, lw=0)
    ax[0].set(ylabel='ratio A(4000) / A(1000)', title=f'{cfg["title"]}: charge indicator (shaded = source ON)')
    ax[0].legend(frameon=False, fontsize=8)
    y = res['YAW']
    for lev, col in ((4000, ORANGE), (1000, BLUE)):
        m = y['lev'] == lev
        ax[1].plot(tm(y['t'][m]), y['amp'][m], 'o', ms=4, color=col, label=f'YAW at V_dc {lev}')
    ax[1].set(xlabel='minutes from AC start', ylabel='LES YAW at f_drive (counts)', ylim=(0, None))
    ax[1].legend(frameon=False, fontsize=8)
    fig.text(0.01, 0.005, 'x = pair excluded as > 3 MAD from the fit. ON times typed (±~5 s); first 20 s of each ON '
             'block (hand ramp) not counted as ON. Labels: M lock-in amplitudes; D fit.', color=INK2, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    out = os.path.join(HERE, f'{name}_20261222.png')
    fig.savefig(out, dpi=140)
    print('  wrote', out)


if __name__ == '__main__':
    for n in (sys.argv[1:] or RUNS):
        if os.path.isdir(RUNS[n]['dir'] + '/fe'):
            run_one(n, RUNS[n])
