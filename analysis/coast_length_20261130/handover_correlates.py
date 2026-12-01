#!/usr/bin/env python3
"""Per-coast gamma residual vs spin-up / handover / tracking / position variables (Mac session, 2026-12-01). Read-only.
usage: python3 handover_correlates.py RUN_DIR COASTS_CSV [TEMPS_CSV]
COASTS_CSV from readout_fixed_f.py (gc = gamma at 0.485 Hz, method B). Residual = gc minus (dir x laser) means and a
quadratic drift over the night. Each variable gets the same treatment; prints Pearson r and Spearman rho with n.
Handover angle = rotor angle (tracker) at field_off_host; circular variables tested via cos/sin."""
import csv, glob, os, sys
import numpy as np
run, cpath = os.path.expanduser(sys.argv[1]), sys.argv[2]
C = list(csv.DictReader(open(cpath)))
S = {r['name']: r for r in csv.DictReader(open(os.path.join(run, 'series.csv')))}
TL = {r['coast']: r for r in csv.DictReader(open(os.path.join(run, 'tilt_log.csv')))}
trk = sorted(glob.glob(os.path.join(run, 'tracker', 'blob_live_gps*.csv')))[-1]
import pandas as pd_
A = pd_.read_csv(trk, comment='#', usecols=['host_time', 'angle_deg', 'r_px', 'ncc'])
ht, ang, rpx, ncc = (A[k].to_numpy(float) for k in ('host_time', 'angle_deg', 'r_px', 'ncc'))
pd = np.genfromtxt(os.path.join(run, 'laser_pd_log.csv'), delimiter=',', names=True)
pcol = [n for n in pd.dtype.names if 'pd' in n.lower()][0]; hcol = pd.dtype.names[0]
V = {}
def add(k, i, x): V.setdefault(k, np.full(len(C), np.nan))[i] = x
for i, c in enumerate(C):
    s = S[c['name']]; fo, ce = float(s['field_off_host']), float(s['coast_end_host'])
    j = np.searchsorted(ht, fo); w = slice(j - 25, j + 25)          # +-0.5 s around field off
    good = ncc[w] > 0.8
    if good.sum() > 5:
        a = np.radians(np.angle(np.mean(np.exp(1j * np.radians(ang[w][good]))), deg=True))
        add('handover angle cos', i, np.cos(a)); add('handover angle sin', i, np.sin(a))
        add('handover angle mod45 cos', i, np.cos(8 * a)); add('handover angle mod45 sin', i, np.sin(8 * a))
    k = (ht > fo + 5) & (ht < ce - 2)
    add('r_px mean', i, np.nanmean(rpx[k])); add('ncc median', i, np.nanmedian(ncc[k]))
    add('spin-up s', i, float(s['spinup_s'])); add('reversal (1) vs same (0)', i, float(s['spinup_type'] == 'reversal'))
    add('f_start', i, float(c['f0']))
    p = (pd[hcol] > fo + 5) & (pd[hcol] < ce - 2); add('PD mean', i, np.nanmean(pd[pcol][p]))
    t = TL.get(c['name'], {})
    for key in ('h1_deg', 'depth_J', 'h1_J'):
        try: add('tilt_log ' + key, i, float(t[key]))
        except (KeyError, TypeError, ValueError): pass   # some tilt_log rows are shifted (short coasts); skipped
    add('jackknife (within-coast)', i, float(c['jk']))
if len(sys.argv) > 3:
    T = {r['name']: r for r in csv.DictReader(open(sys.argv[3]))}
    for i, c in enumerate(C):
        add('ext_T0', i, float(T[c['name']]['ext_T0'])); add('int_T', i, float(T[c['name']]['int_T']))
g = np.array([float(c['gc']) for c in C]); d = np.array([int(c['dir']) for c in C]); on = np.array([c['state'] == 'on' for c in C])
t = np.array([float(c['t_mid']) for c in C]); t = (t - t[0]) / 3600
X = np.column_stack([(d == 1) & on, (d == 1) & ~on, (d == -1) & on, (d == -1) & ~on, t, t ** 2]).astype(float)
def resid(y, m):
    b = np.linalg.lstsq(X[m], y[m], rcond=None)[0]; return y[m] - X[m] @ b
def rank(x): return np.argsort(np.argsort(x)).astype(float)
print(f'{run}\nper-coast gamma residual sd {resid(g, np.ones(len(g), bool)).std():.2f} uHz, n {len(g)}')
print(f'{"variable":32s} {"n":>4s} {"r":>6s} {"rho":>6s} {"sd(var)":>10s} {"uHz per sd":>10s}')
out = []
for k, x in V.items():
    m = np.isfinite(x)
    if m.sum() < 20 or np.nanstd(x[m]) == 0: continue
    rg, rx = resid(g, m), resid(x, m)
    if rx.std() == 0: continue
    r = np.corrcoef(rg, rx)[0, 1]; rho = np.corrcoef(rank(rg), rank(rx))[0, 1]
    out.append((k, m.sum(), r, rho, rx.std(), r * rg.std()))
    print(f'{k:32s} {m.sum():4d} {r:+6.2f} {rho:+6.2f} {rx.std():10.4g} {r * rg.std():+10.2f}')
print('|r| > %.2f is p < 0.05 for n = %d (single test; %d variables tested)' % (1.96 / np.sqrt(len(g)), len(g), len(out)))
