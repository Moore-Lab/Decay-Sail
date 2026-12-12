#!/usr/bin/env python3
"""Robustness scan for govern.c (Mac, sim only; D, not reviewed). Same closed loop as test_govern.py (600 s, pass = reach 1 Hz by
300 s, then every turn of 300 s within 1 %), seed 0, 6 cells (dir +-1 x plants M4 k0.7, M12 k0.5, M4 k1.0), varying one thing:
  1. LEAD 0.010..0.050 s (the harness's true fixed delay is ~0.025-0.03 s);
  2. tracker noise 0.05 / 0.1 / 0.3 / 0.6 deg (measured 12-12 from the December logs: 0.05 typical, 0.11 near 1 Hz);
  3. EPICS write loss per channel 1/400 (default) vs 1/40 (watchdog margin, review L1).
usage: python3 scan_govern.py > scan_govern_result.txt"""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import test_govern as T

PL = [(d, tp, k) for tp, k in (('M4', 0.7), ('M12', 0.5), ('M4', 1.0)) for d in (1, -1)]


def one(c):
    c = dict(c); el = []; c['errlog'] = el
    r = T.closed(c)
    return r


if __name__ == '__main__':
    T.build()
    groups = []
    for lead in (0.010, 0.020, 0.025, 0.030, 0.035, 0.040, 0.050):
        groups.append((f'lead {lead:.3f}', [dict(d=d, trap=tp, k=k, seed=0, lead=lead) for d, tp, k in PL]))
    for nz in (0.05, 0.1, 0.3, 0.6):
        groups.append((f'lead 0.030 noise {nz:g} deg', [dict(d=d, trap=tp, k=k, seed=0, lead=0.03, noise=nz) for d, tp, k in PL]))
    groups.append(('lead 0.030 loss 1/40', [dict(d=d, trap=tp, k=k, seed=0, lead=0.03, loss=1 / 40) for d, tp, k in PL]))
    flat = [c for _, cs in groups for c in cs]
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(one, flat))
    i = 0
    print('%-36s %5s %8s %8s %8s %8s %8s %6s' % ('setting', 'pass', 'lo', 'hi', 'err_rsd', 'err_p99', 't_reach', 'trips'))
    for name, cs in groups:
        r = res[i:i + len(cs)]; i += len(cs)
        lo = min(x['lo'] for x in r); hi = max(x['hi'] for x in r)
        tr = [x['t_reach'] for x in r if x['t_reach'] is not None]
        print('%-36s %2d/%-2d %8.4f %8.4f %8.2f %8.2f %8s' % (name, sum(x['ok'] for x in r), len(r), lo, hi,
              np.median([x['err_rsd'] for x in r]), np.median([x['err_p99'] for x in r]),
              '%.1f' % np.median(tr) if tr else '-') + ' %6d' % sum(1 for x in r if x['state'] & 2), flush=True)
