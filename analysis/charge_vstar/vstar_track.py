"""Phase-locked tracking of the charge null V* from V1 'kelvin' runs (two alternating DC levels plus a sine).

Model (D): the driven LES response at f is X = k (V_dc - V*), with V* set by the rotor charge (plus contact/patch
potentials). Two levels L < H give, per pair of adjacent windows,
    V* = (L X_H - H X_L) / (X_H - X_L),    k = (X_H - X_L) / (H - L).
X is the SIGNED in-phase component: the lock-in output is referenced to the phase of V1's own sine, then projected
onto a reference phase taken from the H-level windows (rolling circular median over +-REF_S). Unlike a magnitude
ratio this stays well defined when V* approaches or passes L (X_L goes through zero and changes sign).
Errors per pair come from the quadrature scatter (rolling MAD of Im at each level), propagated exactly.

Usage:
  python3 analysis/charge_vstar/vstar_track.py RUN_DIR [RUN_DIR ...] --f 33.31 [--levels 1000 4000] [--amp 400]
        [--vpc 0.0125] [--t0 GPS] [--event GPS1:GPS2:label ...] [--out PREFIX]
RUN_DIR holds fe/Y1_RDS-*.h5 (or the h5 files directly); several dirs (segments) are processed and joined.
Volts use --vpc (default 0.0125 V/count: measured on V2-V4 DC path, ASSUMED for V1).
"""
import argparse
import glob
import os
import h5py
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

FS = 1024
REF_S = 300.0
BLUE, ORANGE, AQUA, GREY, INK = '#257de0', '#f47230', '#00b894', '#9c9c9c', '#191919'


def load(d, chan):
    fs = sorted(glob.glob(f'{d}/fe/*Y1_RDS-{chan}_*.h5')) or sorted(glob.glob(f'{d}/*Y1_RDS-{chan}_*.h5'))   # charge_track_loop prefixes segNNNN_
    if not fs:
        raise FileNotFoundError(f'{chan} in {d}')
    out = []
    for fn in fs:
        with h5py.File(fn) as f:
            out.append((float(f['segments/gps_start'][0]), f['data'][:].astype(float)))
    return out


def windows(v1, levels, maxlen=10.0, drop=4.0, tol=150):
    b = FS // 4
    nb = len(v1) // b
    m = v1[:nb * b].reshape(nb, b).mean(1)
    lev = np.full(nb, -1.0)
    for L in levels:
        lev[np.abs(m - L) < tol] = L
    out, i = [], 0
    while i < nb:
        j = i
        while j < nb and lev[j] == lev[i]:
            j += 1
        if lev[i] >= 0:
            s, e = i * b + int(drop * FS), j * b - FS // 2
            k = s
            while e - k >= int(5 * FS):
                kk = min(k + int(maxlen * FS), e)
                out.append((k, kk, lev[i]))
                k = kk
        i = j
    return out


def lockin(x, v1, k, kk, f):
    t = np.arange(k, kk) / FS
    w = np.hanning(kk - k)
    e = np.exp(-2j * np.pi * f * t) * w
    X = 2 * np.sum((x[k:kk] - x[k:kk].mean()) * e) / w.sum()
    V = 2 * np.sum((v1[k:kk] - v1[k:kk].mean()) * e) / w.sum()
    return X * np.exp(-1j * np.angle(V)), abs(V)


def circ_med(z):
    u = z / np.abs(z)
    return np.angle(np.median(u.real) + 1j * np.median(u.imag))


def mad(x):
    return 1.4826 * np.median(np.abs(x - np.median(x))) if len(x) > 2 else np.nan


def track(dirs, f, L, H, amp):
    res = {}
    for ch in ('PIT', 'YAW'):
        T, Z, LV = [], [], []
        for d in dirs:
            for (t0, v1), (_, x) in zip(load(d, 'OUTS_V1_OUT_DQ'), load(d, f'LES_{ch}_IN1_DQ')):
                for k, kk, lv in windows(v1, (L, H)):
                    z, va = lockin(x, v1, k, kk, f)
                    if abs(va - amp) < 0.03 * amp:
                        T.append(t0 + (k + kk) / 2 / FS); Z.append(z); LV.append(lv)
        T, Z, LV = map(np.array, (T, Z, LV))
        o = np.argsort(T); T, Z, LV = T[o], Z[o], LV[o]
        h = LV == H
        ref = np.array([circ_med(Z[h & (np.abs(T - t) < REF_S)]) if np.any(h & (np.abs(T - t) < REF_S)) else np.nan
                        for t in T])
        P = Z * np.exp(-1j * ref)
        X, Q = P.real, P.imag
        sq = {lv: np.array([mad(Q[(LV == lv) & (np.abs(T - t) < REF_S)]) for t in T]) for lv in (L, H)}
        rows = []
        for i in np.where(h)[0]:
            nb = [j for j in (i - 1, i + 1) if 0 <= j < len(T) and LV[j] == L and abs(T[j] - T[i]) < 30]
            if not nb:
                continue
            xl, xh = X[nb].mean(), X[i]
            sl, sh = sq[L][nb].mean() / np.sqrt(len(nb)), sq[H][i]
            D = xh - xl
            vs = (L * xh - H * xl) / D
            dl, dh = xh * (L - H) / D ** 2, xl * (H - L) / D ** 2
            rows.append((T[i], vs, np.hypot(dl * sl, dh * sh), D / (H - L), xl, xh, np.degrees(ref[i])))
        res[ch] = np.array(rows)
    return res


def binned(t, v, s, width):
    edges = np.arange(t.min(), t.max() + width, width)
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        k = (t >= a) & (t < b)
        if k.sum() >= 3:
            x = v[k]; m = np.median(x)
            g = np.random.default_rng(0)
            bs = [np.median(g.choice(x, len(x))) for _ in range(500)]
            out.append(((a + b) / 2, m, np.std(bs), k.sum()))
    return np.array(out)


def robust_slope(t, v, n=1000):
    g = np.random.default_rng(1)
    p = np.polyfit(t, v, 1)
    bs = []
    for _ in range(n):
        i = g.integers(0, len(t), len(t))
        bs.append(np.polyfit(t[i], v[i], 1)[0])
    return p[0], np.std(bs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dirs', nargs='+')
    ap.add_argument('--f', type=float, required=True)
    ap.add_argument('--levels', type=float, nargs=2, default=(1000, 4000))
    ap.add_argument('--amp', type=float, default=400)
    ap.add_argument('--vpc', type=float, default=0.0125)
    ap.add_argument('--t0', type=float, default=None)
    ap.add_argument('--bin-s', type=float, default=300)
    ap.add_argument('--event', action='append', default=[], help='GPS1:GPS2:label (shaded)')
    ap.add_argument('--title', default='')
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    L, H = a.levels
    res = track(a.dirs, a.f, L, H, a.amp)
    t0 = a.t0 if a.t0 is not None else min(r[0, 0] for r in res.values())
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vstar_' + os.path.basename(a.dirs[0].rstrip('/')))
    fig, ax = plt.subplots(3, 1, figsize=(11, 8.5), sharex=True, gridspec_kw=dict(height_ratios=[3, 1.2, 1.2]))
    hdr = 'gps,t_min,channel,vstar_counts,sigma_counts,vstar_V,sigma_V,k_counts_per_count,X_L,X_H,ref_phase_deg\n'
    lines = []
    for ch, col, mk in (('YAW', INK, 'o'), ('PIT', GREY, 's')):
        r = res[ch]
        t, vs, sg, k, xl, xh, ph = r.T
        tm = (t - t0) / 60
        good = np.isfinite(vs) & (np.abs(vs - np.median(vs)) < 5 * mad(vs))
        vV, sV = vs * a.vpc, sg * a.vpc
        ax[0].errorbar(tm[good], vV[good], sV[good], fmt=mk, ms=4, color=col, alpha=.5, lw=.6)
        b = binned(tm[good] * 60, vV[good], sV[good], a.bin_s)
        sl, se = robust_slope(tm[good] / 60, vV[good])
        if len(b):
            ax[0].errorbar(b[:, 0] / 60, b[:, 1], b[:, 2], fmt='-', color=BLUE if ch == 'YAW' else ORANGE, lw=2,
                           label=f'{ch}: median V* {np.median(vV[good]):+.2f} V; slope {sl:+.2f} ± {se:.2f} V/h; '
                                 f'{(~good).sum()} pairs > 5 MAD dropped')
        ax[1].plot(tm, k, mk, ms=3, color=col, label=ch)
        ax[2].plot(tm, ph, mk, ms=3, color=col, label=ch)
        print(f'{ch}: n {len(vs)}, median V* {np.median(vs[good]):+.0f} counts = {np.median(vV[good]):+.2f} V '
              f'(pair scatter {mad(vV[good]):.2f} V, median per-pair sigma {np.median(sV):.2f} V); '
              f'slope {sl:+.2f} +- {se:.2f} V/h; k median {np.median(k):.4f}')
        for row, g_ in zip(r, good):
            lines.append(f'{row[0]:.1f},{(row[0]-t0)/60:.3f},{ch},{row[1]:.1f},{row[2]:.1f},{row[1]*a.vpc:.3f},'
                         f'{row[2]*a.vpc:.3f},{row[3]:.6f},{row[4]:.3f},{row[5]:.3f},{row[6]:.2f}\n')
    for e in a.event:
        g1, g2, lab = e.split(':', 2)
        for x in ax:
            x.axvspan((float(g1) - t0) / 60, (float(g2) - t0) / 60, color=AQUA, alpha=.18, lw=0)
        ax[0].text((float(g1) - t0) / 60, ax[0].get_ylim()[1], lab, fontsize=8, va='top', color=INK)
    ax[0].set_ylabel(f'V* (V, at {a.vpc} V/count, A)')
    ax[0].legend(fontsize=8, loc='lower left')
    ax[0].set_title(a.title or f'Phase-locked charge null V*: {", ".join(os.path.basename(d.rstrip("/")) for d in a.dirs)} '
                    f'(f {a.f} Hz, levels {L:.0f}/{H:.0f})', fontsize=10)
    ax[1].set_ylabel('gain k\n(LES counts / V1 count)', fontsize=8)
    ax[2].set_ylabel('H-level phase\n(deg, vs V1)', fontsize=8)
    ax[2].set_xlabel('minutes from t0')
    ax[1].legend(fontsize=7); ax[2].legend(fontsize=7)
    fig.text(.01, .005, 'Signed in-phase lock-in, referenced to V1 then to the rolling H-level phase (±5 min). '
             'Lines: 5-min bootstrap medians. Labels: M lock-in, D V* model, A V/count.', fontsize=7, color='#666')
    fig.tight_layout(rect=(0, .02, 1, 1))
    fig.savefig(out + '.png', dpi=130)
    with open(out + '.csv', 'w') as fh:
        fh.write(hdr); fh.writelines(lines)
    print('wrote', out + '.png', out + '.csv')


if __name__ == '__main__':
    main()
