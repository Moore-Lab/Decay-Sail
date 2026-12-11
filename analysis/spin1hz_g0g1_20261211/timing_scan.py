"""Fine scan of the timing-error tolerance (G0: uncompensated delay, ideal angle; G1: EPICS route, frame-timestamp error)."""
import json, pandas as pd, sim_cgov as M
from concurrent.futures import ProcessPoolExecutor
if __name__ == '__main__':
    S_ = [dict(est='ideal', delay=dl, sigma=0.0, gov='prop', pband=0.12, tfbias=0.0) for dl in (0.004, 0.008, 0.012, 0.016)]
    S_ += [dict(est='epics', delay=0.0, gov='prop', pband=0.12, tfbias=tb, jit=0.03) for tb in (-0.01, -0.005, 0.005, 0.01)]
    allc = [c for s in S_ for c in M.cells(s)]
    with ProcessPoolExecutor() as ex: rows = list(ex.map(M.run, allc, chunksize=1))
    json.dump(rows, open('g0g1_timing_cells.json', 'w'), indent=0, default=float)
    R = pd.DataFrame(rows)
    g = R.groupby(['est', 'delay', 'tfbias']).agg(n=('ok', 'size'), passed=('ok', 'sum'), reached=('t_reach', lambda v: int(v.notna().sum())),
                                                  t_reach_med=('t_reach', 'median'), frac1=('frac1', 'mean'), wmax=('wmax', 'max')).round(3)
    s = g.to_string(); open('g0g1_timing_summary.txt', 'w').write(s + '\n'); print(s)
