#!/usr/bin/env python3
"""Per-coast gamma for the 12-18 governed night, 12-19 day block and 12-19/20 interleaved night, with the
scatter_budget_20261218 s1_tracker.py readout. usage: python3 coasts.py KEY   (KEY: 1218, 1219d, 1220n)
Writes coasts_s1_KEY.csv here. Coasts without a coast_start laser event (incomplete) are dropped first."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, '..', 'scatter_budget_20261218'); sys.path.insert(0, B)
import common, pandas as pd
R = common.R
common.RUNS.update({
    '1218': dict(night='1218', d=f"{R}/2026-12-18/laser/night_gov048", trk='tracker/blob_live_gps1481688459.csv', fe='', off=0, target=0.48, les=False, hz1=False),
    '1219d': dict(night='1219d', d=f"{R}/2026-12-19/laser/day_nogov", trk='tracker/blob_live_gps1481722110.csv', fe='', off=0, target=0.5, les=False, hz1=False),
    '1220n': dict(night='1220n', d=f"{R}/2026-12-19/laser/night_govpat", trk='tracker/blob_live_gps1481778601.csv', fe='', off=0, target=0.48, les=False, hz1=False)})
common.CACHE = os.path.join(HERE, 'cache')        # gitignored-size intermediates (series_trim, turns npz)
os.makedirs(common.CACHE, exist_ok=True)
_orig = common.series
def series(r):
    s = pd.read_csv(r['d'] + '/series.csv'); l = pd.read_csv(r['d'] + '/laser.csv')
    started = {e.split()[1] for e in l.event.astype(str) if e.startswith('coast_start')}
    tmp = f"{common.CACHE}/series_trim_{r['night']}"; os.makedirs(tmp, exist_ok=True)
    s[s.name.isin(started)].to_csv(tmp + '/series.csv', index=False); l.to_csv(tmp + '/laser.csv', index=False)
    return _orig(dict(r, d=tmp))
common.series = series
src = open(B + '/s1_tracker.py').read().replace('f"{HERE}/cache/coasts_s1_{key}.csv"', 'f"{OUT}/coasts_s1_{key}.csv"')
src = src.replace('from common import *', 'from common import *\nimport common\nseries = common.series\nCACHE = common.CACHE')
key = sys.argv[1]; sys.argv = ['s1', key]
exec(compile(src, 's1', 'exec'), {'__name__': '__main__', '__file__': B + '/s1_tracker.py', 'OUT': HERE})
