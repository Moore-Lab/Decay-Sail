#!/usr/bin/env python3
"""Does gamma depend on speed? Within-coast vs across-coast slope d gamma/d f, and speed vs time since field-off (Mac, 2026-12-07).
Read-only. usage: python3 gamma_vs_f.py RUN_DIR REPO_DIR [--win 60]
Model df/dt = -a f - b gives gamma(f) = a + b/f; a pure constant torque (a = 0) gives d gamma/d f = -gamma/f (~ -536 uHz/Hz at
0.485 Hz, gamma 260 uHz); a pure exponential gives 0.
 (1) across coasts: whole-coast linear ln f gamma vs coast mean f, all coasts and per start type x dir (start type from series.csv
     spinup_type when present, else from the previous coast's dir: reversal / same / first);
 (2) within coasts: WIN-s window gammas, each coast's mean removed from gamma_w and f_w, pooled slope (coast fixed effects);
 (3) joint over windows without coast effects: gamma_w = c + s_f (f_w - 0.485) + s_t t_w (+ dir offset), and corr(f_w, t_w).
Errors: across-coast and joint from a bootstrap over coasts (windows within a coast are not independent)."""
import argparse, csv, glob, os, sys
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('run'); ap.add_argument('repo'); ap.add_argument('--win', type=float, default=60)
a = ap.parse_args()
sys.path.insert(0, os.path.join(a.repo, 'analysis', 'tilt_tuning_20261123'))
from tilt_readout import read_window, turns, FPS
FE = 0.485
trk = sorted(glob.glob(os.path.join(a.run, 'tracker', 'blob_live_gps*.csv')))[-1]
rows = [r for r in csv.DictReader(open(os.path.join(a.run, 'series.csv'))) if r.get('coast_end_host')]
C = []; prev = None
for r in rows:
    d = int(r['dir'])
    typ = r.get('spinup_type') or ('first' if prev is None else ('reversal' if d != prev else 'same'))
    prev = d
    t0 = float(r['field_off_host']) + 5; R = read_window(trk, t0, float(r['coast_end_host']) - 2)
    if len(R) < 500: continue
    k, h, ang, rr, n = R.T; t = k / FPS; t = t + np.median(h - t) - t0
    tr, _ = turns(t, np.degrees(np.unwrap(np.radians(ang))), d, n >= 0.5)
    if len(tr) < 20: continue
    T, F = tr[:, 0], tr[:, 1]
    g = -1e6 * np.polyfit(T, np.log(F), 1)[0]
    W = []
    for w0 in np.arange(0, T.max() - a.win + 1e-9, a.win):
        m = (T >= w0) & (T < w0 + a.win)
        if m.sum() >= 10:
            W.append((T[m].mean() + 5, F[m].mean(), -1e6 * np.polyfit(T[m], np.log(F[m]), 1)[0]))
    C.append(dict(name=r['name'], dir=d, typ='reversal' if typ.startswith('rev') else typ, g=g, fm=F.mean(), f0=F[0], W=np.array(W)))
print(f'{os.path.basename(a.run.rstrip("/"))}: {len(C)} coasts, f start {min(c["f0"] for c in C):.3f}-{max(c["f0"] for c in C):.3f}, '
      f'mean f {min(c["fm"] for c in C):.3f}-{max(c["fm"] for c in C):.3f} Hz; window {a.win:.0f} s')
rng = np.random.default_rng(0)

def boot(fn, idx, n=500):
    v = [fn(rng.choice(idx, len(idx))) for _ in range(n)]; return np.nanstd(v)

def across(ix):
    x = np.array([C[i]['fm'] for i in ix]); y = np.array([C[i]['g'] for i in ix]); dd = np.array([C[i]['dir'] for i in ix])
    A = np.c_[np.ones_like(x), x - FE, dd]; return np.linalg.lstsq(A, y, rcond=None)[0][1]

idx = np.arange(len(C)); gm = np.mean([c['g'] for c in C])
print(f'  mean gamma {gm:.1f} uHz; constant-torque prediction -gamma/f = {-gm / FE:.0f} uHz/Hz')
print(f'  (1) across coasts (dir offset fitted): {across(idx):+.0f} ± {boot(across, idx):.0f} uHz/Hz')
for typ in ('reversal', 'same'):
    for d in (1, -1):
        ix = np.array([i for i, c in enumerate(C) if c['typ'] == typ and c['dir'] == d])
        if len(ix) < 6: continue
        x = np.array([C[i]['fm'] for i in ix]); y = np.array([C[i]['g'] for i in ix])
        s = np.polyfit(x, y, 1)[0]; e = boot(lambda j: np.polyfit([C[i]['fm'] for i in j], [C[i]['g'] for i in j], 1)[0], ix)
        print(f'      {typ:8s} dir {d:+d}: n {len(ix):3d}, mean f {x.min():.3f}-{x.max():.3f}, slope {s:+.0f} ± {e:.0f}')

def within(ix):
    X, Y = [], []
    for i in ix:
        W = C[i]['W']
        if len(W) < 3: continue
        X.append(W[:, 1] - W[:, 1].mean()); Y.append(W[:, 2] - W[:, 2].mean())
    X, Y = np.concatenate(X), np.concatenate(Y); return (X @ Y) / (X @ X)
print(f'  (2) within coasts (coast means removed): {within(idx):+.0f} ± {boot(within, idx):.0f} uHz/Hz')

def joint(ix, ret='both'):
    A, Y = [], []
    for i in ix:
        W = C[i]['W']
        for t, f, g in W:
            A.append([1, f - FE, t, C[i]['dir']]); Y.append(g)
    p = np.linalg.lstsq(np.array(A), np.array(Y), rcond=None)[0]; return p
p = joint(idx); e = np.std([joint(rng.choice(idx, len(idx))) for _ in range(300)], axis=0)
allW = np.concatenate([c['W'] for c in C])
print(f'  (3) joint over windows: s_f {p[1]:+.0f} ± {e[1]:.0f} uHz/Hz, s_t {p[2] * 60:+.2f} ± {e[2] * 60:.2f} uHz/min; '
      f'corr(f_w, t_w) {np.corrcoef(allW[:, 1], allW[:, 0])[0, 1]:+.3f}')
# (4) gamma and deceleration (gamma*f, i.e. -df/dt in uHz*Hz) in speed bins, all windows pooled (mean ± sem over coasts' windows)
print('  (4) by speed bin: f range | n windows | gamma (uHz) | -df/dt = gamma*f (uHz Hz) | local -gamma/f')
for lo, hi in ((0.36, 0.39), (0.39, 0.42), (0.42, 0.45), (0.45, 0.48), (0.48, 0.52)):
    m = (allW[:, 1] >= lo) & (allW[:, 1] < hi)
    if m.sum() < 20: continue
    g, f = allW[m, 2], allW[m, 1]
    print(f'      {lo:.2f}-{hi:.2f} | {m.sum():4d} | {g.mean():6.1f} ± {g.std() / np.sqrt(m.sum()):.1f} | {(g * f).mean():6.1f} ± {(g * f).std() / np.sqrt(m.sum()):.1f} | {-g.mean() / f.mean():.0f}')
