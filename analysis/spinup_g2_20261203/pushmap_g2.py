#!/usr/bin/env python3
"""Gate A (2026-12-03, Mac session): push map 'g2' for the rotor as it is now, from the 12-03 G1 re-measure. Read-only. D, not reviewed.
Model (time-resolved, the rotor moves 0-20 deg during a 0.25 s pulse; reviewer's weak-form fit, review_20261203/pushmap.py):
  theta'' = F_trap(theta) - gam theta' + [field on] * s(lvl) * F(theta - shift_el),
  F(x) = const + c8 cos 8x + s8 sin 8x + c16 cos 16x + s16 sin 16x   (same form as brake_offsets.py MAPS).
Fits: (1) shape from 1600 only; (2) both levels with s = (lvl/1600)^2 (V^2) or (lvl/1600) (V), compared by 5-fold CV over pulses;
shifts of B and C on a 0.5 deg grid (A = 0 by definition). Null: same fit on fake pulses in quiet windows.
Prints coefficients in rad/s^2 at 1600 counts and in g1's normalisation (rms of F equal to g1's) for the governor.
usage: python3 pushmap_g2.py"""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'spinup_g1_20261111', 'review_20261203'))
from integ import *   # noqa: F401,F403  (window, cumint, design, analyse, pulses, track, H, np, pd)
G1 = dict(c8=0.2197, s8=-0.1149, c16=-0.4549, s16=-0.2857, const=-0.0292); G1_SHIFT = (0.0, -15.37, 13.83)
K = ['const', 'c8', 's8', 'c16', 's16']
rng = np.random.default_rng(3)


def basis(x):
    return np.vstack([np.ones_like(x), np.cos(8 * x), np.sin(8 * x), np.cos(16 * x), np.sin(16 * x)]).T


def block(t, th, on, off, kn, c, W=1.0):
    """Returns (thu - pulse indicator weighting on the fine grid) pieces needed to build design columns for any shift."""
    w = window(t, th, on - W, off + W)
    if w is None: return None
    tt, y, tau, thu = w
    X, Y = design(w, kn); res = Y - X @ c
    pu = np.clip((np.minimum(tau + H / 2, off) - np.maximum(tau - H / 2, on)) / H, 0, 1)
    idx = np.clip(np.round((tt - tau[0]) / H).astype(int), 0, len(tau) - 1)
    Q, _ = np.linalg.qr(np.vstack([np.ones_like(tt), tt - tt[0]]).T)
    return dict(tau=tau, thu=thu, pu=pu, idx=idx, Q=Q, res=res)


def cols(b, shift, scale):
    B = b['pu'][:, None] * basis(b['thu'] - shift) * scale
    G = cumint(cumint(B, b['tau']), b['tau'])[b['idx']]
    return G - b['Q'] @ (b['Q'].T @ G)


def build(blocks, els, lvls, sh, law):
    S = {'A': 0.0, 'B': np.deg2rad(sh[0]), 'C': np.deg2rad(sh[1])}
    sc = {'V2': lambda l: (l / 1600) ** 2, 'V': lambda l: l / 1600}[law]
    return [cols(b, S[e], sc(l)) for b, e, l in zip(blocks, els, lvls)]


def lsq(Gs, Rs):
    G = np.vstack(Gs); r = np.concatenate(Rs); q, *_ = np.linalg.lstsq(G, r, rcond=None)
    return q, ((r - G @ q) ** 2).sum(), (r ** 2).sum()


def cv(blocks, els, lvls, sh, law, k=5):
    """5-fold CV over pulses: fraction of residual variance removed on held-out pulses."""
    Gs = build(blocks, els, lvls, sh, law); Rs = [b['res'] for b in blocks]
    idx = rng.permutation(len(blocks)); f = np.array_split(idx, k); num = den = 0.0
    for test in f:
        tr = np.setdiff1d(idx, test); q, _, _ = lsq([Gs[i] for i in tr], [Rs[i] for i in tr])
        for i in test: num += ((Rs[i] - Gs[i] @ q) ** 2).sum(); den += (Rs[i] ** 2).sum()
    return 1 - num / den


def rmsF(q):
    x = np.linspace(0, 2 * np.pi, 3601)[:-1]; return np.sqrt(np.mean((basis(x) @ q) ** 2))


p = pulses('1203'); t, th, _ = track('1203'); P, N, info = analyse('1203'); kn, c = info['knots'], info['c']
bl = [block(t, th, r.t_on, r.t_off, kn, c) for _, r in p.iterrows()]
ok = [i for i, b in enumerate(bl) if b is not None]; bl = [bl[i] for i in ok]; p = p.iloc[ok].reset_index(drop=True)
print(f'{len(bl)} pulses; theta at pulse middle {P.th_mid.min():.0f}-{P.th_mid.max():.0f} deg')
els, lvls = list(p.el), list(p.lvl)
m16 = [i for i, l in enumerate(lvls) if l == 1600]

# shift grid, 1600 only, V^2 law irrelevant there (scale 1)
grid = np.arange(-25, 25.1, 0.5); best = None; SSE = np.zeros((len(grid), len(grid)))
for i, sb in enumerate(grid):
    for j, scc in enumerate(grid):
        q, sse, sst = lsq(build([bl[k] for k in m16], [els[k] for k in m16], [1600] * len(m16), (sb, scc), 'V2'), [bl[k]['res'] for k in m16])
        SSE[i, j] = sse
        if best is None or sse < best[0]: best = (sse, sb, scc, q, sst)
sse, sb, scc, q16, sst = best
n_obs = sum(len(bl[k]['res']) for k in m16)
# approximate 1-sigma region: SSE within (1 + 1/n_eff) ... report the curvature-free range where SSE < min * (1 + 2/len(m16))
reg = SSE < sse * (1 + 2.0 / len(m16)); ib, jc = np.nonzero(reg)
print(f'1600 only (n {len(m16)}): best shifts B {sb:+.1f} C {scc:+.1f} deg (loose range B {grid[ib].min():+.1f}..{grid[ib].max():+.1f}, '
      f'C {grid[jc].min():+.1f}..{grid[jc].max():+.1f}); g1 shifts {G1_SHIFT[1]:+.1f} / {G1_SHIFT[2]:+.1f}; variance removed {1 - sse / sst:.3f}')
for sh_name, sh in (('fitted', (sb, scc)), ('g1 shifts', G1_SHIFT[1:]), ('reviewer -15/+15', (-15, 15))):
    print(f'  CV variance removed, 1600 only, {sh_name}: {cv([bl[k] for k in m16], [els[k] for k in m16], [1600] * len(m16), sh, "V2"):.3f}')
for law in ('V2', 'V'):
    print(f'  CV both levels, law {law}, fitted shifts: {cv(bl, els, lvls, (sb, scc), law):.3f}')
qa, _, _ = lsq(build(bl, els, lvls, (sb, scc), 'V2'), [b['res'] for b in bl])

# null: fake pulses (0.25 s) in quiet windows, random electrode, scale 1
nb, ne = [], []
for s in N.t_on.values:
    b = block(t, th, s, s + 0.25, kn, c)
    if b is not None: nb.append(b); ne.append(rng.choice(list('ABC')))
qn, ssen, sstn = lsq(build(nb, ne, [1600] * len(nb), (sb, scc), 'V2'), [b['res'] for b in nb])
boot = []
for _ in range(300):
    ii = rng.choice(len(nb), len(m16), replace=False)
    boot.append(rmsF(lsq(build([nb[i] for i in ii], [ne[i] for i in ii], [1600] * len(ii), (sb, scc), 'V2'), [nb[i]['res'] for i in ii])[0]))
bs = []
for _ in range(300):
    ii = rng.integers(0, len(m16), len(m16)); kk = [m16[i] for i in ii]
    bs.append(rmsF(lsq(build([bl[k] for k in kk], [els[k] for k in kk], [1600] * len(kk), (sb, scc), 'V2'), [bl[k]['res'] for k in kk])[0]))
print(f'rms F at 1600: map {rmsF(q16):.3f} rad/s^2 (68 % boot {np.percentile(bs, 16):.3f}..{np.percentile(bs, 84):.3f}); '
      f'null, {len(m16)} fake pulses: median {np.median(boot):.3f}, 95 % {np.percentile(boot, 95):.3f}')
print(f'both levels (V^2) rms F at 1600: {rmsF(qa):.3f}')

# compare to g1 shape (per electrode, over one 45 deg period)
g1q = np.array([G1[k] for k in K]); x = np.linspace(0, 2 * np.pi, 3601)[:-1]
for e, s2, s1 in (('A', 0.0, 0.0), ('B', sb, G1_SHIFT[1]), ('C', scc, G1_SHIFT[2])):
    f2 = basis(x - np.deg2rad(s2)) @ q16; f1 = basis(x - np.deg2rad(s1)) @ g1q
    print(f'  shape correlation g2 vs g1, electrode {e}: {np.corrcoef(f1, f2)[0, 1]:+.2f}')
norm = rmsF(g1q) / rmsF(q16)
out = dict(note='g2: 12-03 G1 re-measure, 1600 counts, DC path; coef in g1 normalisation (rms F equal to g1); D, not reviewed',
           coef={k: round(float(v * norm), 4) for k, v in zip(K, q16)}, shift=[0.0, float(sb), float(scc)],
           coef_rad_s2_at_1600={k: round(float(v), 4) for k, v in zip(K, q16)},
           coef_both_levels_V2_rad_s2_at_1600={k: round(float(v), 4) for k, v in zip(K, qa)},
           theta_range_deg=[float(P.th_mid.min()), float(P.th_mid.max())])
fn = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pushmap_g2.json'); json.dump(out, open(fn, 'w'), indent=1)
print(json.dumps(out, indent=1)); print('->', fn)
