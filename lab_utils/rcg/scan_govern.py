#!/usr/bin/env python3
"""Robustness scan for govern.c (Mac, sim only; D, not reviewed). Same closed loop as test_govern.py (600 s, pass = reach 1 Hz by
300 s, then every turn of 300 s within 1 %), seed 0, 6 cells (dir +-1 x plants M4 k0.7, M12 k0.5, M4 k1.0):
  1. LEAD error: LEAD 0.02..0.04 s (true fixed delay in the harness ~0.025-0.03 s), quadratic (MODEL_ON 0) vs model (MODEL_ON 1);
  2. wrong model (MODEL_ON 1, LEAD 0.03): the block's trap rotated 20 deg, or scaled 0.7 / 1.3; push scale KPUSH x 0.5 / 1.5.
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
    for mo in (0, 1):
        for lead in (0.02, 0.025, 0.03, 0.035, 0.04):
            groups.append((f'model {mo} lead {lead:.3f}', [dict(d=d, trap=tp, k=k, seed=0, model=mo, lead=lead) for d, tp, k in PL]))
    for name, kw in (('trap +20 deg', dict(mshift=20.0)), ('trap x0.7', dict(mscale=0.7)), ('trap x1.3', dict(mscale=1.3)),
                     ('KPUSH x0.5', dict(kpush=0.5)), ('KPUSH x1.5', dict(kpush=1.5))):
        groups.append((f'model 1 lead 0.030 {name}', [dict(d=d, trap=tp, k=k, seed=0, model=1, lead=0.03, **kw) for d, tp, k in PL]))
    flat = [c for _, cs in groups for c in cs]
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(one, flat))
    i = 0
    print('%-36s %5s %8s %8s %8s %8s %8s' % ('setting', 'pass', 'lo', 'hi', 'err_rsd', 'err_p99', 't_reach'))
    for name, cs in groups:
        r = res[i:i + len(cs)]; i += len(cs)
        lo = min(x['lo'] for x in r); hi = max(x['hi'] for x in r)
        tr = [x['t_reach'] for x in r if x['t_reach'] is not None]
        print('%-36s %2d/%-2d %8.4f %8.4f %8.2f %8.2f %8s' % (name, sum(x['ok'] for x in r), len(r), lo, hi,
              np.median([x['err_rsd'] for x in r]), np.median([x['err_p99'] for x in r]),
              '%.1f' % np.median(tr) if tr else '-'), flush=True)
