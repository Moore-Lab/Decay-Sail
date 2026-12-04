#!/usr/bin/env python3
"""Gate B (2026-12-03, Mac session): simulate the live spin governor on the rotor as it is now. Sim only, no hardware. D, not reviewed.
Loop copied from ../spinup_phaseC_20261121/sim_c.py (calibrated pre-knock: 50 fps frames, 8-frame quadratic fit, 125 ms writes landing on
the front-end grid after latency C, 1/400 lost writes, start = free coast against d at 0.44 Hz, random phase, or rest), with:
  - controller: choose_spin of branch alt-order (copy in the session scratchpad, path below), fast-handover state on, as SPIN_FAST;
  - plant trap: post-knock full-circle trap (trap_postknock.json, 12-01 night coasts, M 12); damping gamma from the old sim (3.5e-4);
  - plant push: g2 map in rad/s^2 at 1600 (pushmap_g2.json), scaled (level/1600)^2, per-electrode amplitude x (1 + 0.1 N(0,1)) per run.
Controller map: 'g1' (as live) or 'g2' (g2 shape in g1 normalisation). Times from field on; stop on 3 turns within 5 % of 0.5 Hz, or 300 s.
usage: python3 sim_g2.py   -> sim_g2_result.json + printed table"""
import json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ALT = os.environ.get('ALT_LAB_UTILS', '/private/tmp/claude-501/-Users-mollywatts-Desktop-VSCode-decay-sail/193db8b5-2157-4a92-9c35-be0b0e3a906b/scratchpad/altorder')
sys.path.insert(0, ALT)
import brake_offsets as B  # noqa: E402
G2 = json.load(open(os.path.join(HERE, 'pushmap_g2.json'))); TR = json.load(open(os.path.join(HERE, os.environ.get('TRAP', 'trap_postknock_M4.json'))))
B.MAPS['g2'] = dict(coef=G2['coef'], shift=tuple(G2['shift']), nodes=B.MAPS['g1']['nodes'], trap=B.MAPS['g1']['trap'], safe=(0, 360))
GRID = 0.5; TH = np.arange(0, 360, GRID)
TRAP = np.interp(TH, TR['theta_deg'], TR['acc'], period=360.0); TRAP -= TRAP.mean()
REST = TR['U_min_deg']; INTAKE = 0.125; GAMMA = 3.5e-4


def tables(amps):
    c = G2['coef_rad_s2_at_1600']; out = np.empty((3, TH.size))
    for q in range(3):
        x = np.radians(TH - G2['shift'][q])
        out[q] = amps[q] * (c['const'] + c['c8'] * np.cos(8 * x) + c['s8'] * np.sin(8 * x) + c['c16'] * np.cos(16 * x) + c['s16'] * np.sin(16 * x))
    return out


look = lambda tab, th: tab[int(round((th % 360.0) / GRID)) % TH.size]


def turn_time(w0, sg, dt=0.004):
    th, w, t = REST, sg * w0, 0.0
    while sg * (th - REST) < 360.0 and t < 40:
        w += (look(TRAP, th) - 0.5 * GAMMA * w) * dt; th += math.degrees(w * dt); t += dt
        if sg * w < 0.05: return 99.0
    return t


def coast_start(f, d, u, sg=None):
    sg = -d if sg is None else sg; lo, hi = 2 * math.pi * f, 2 * math.pi * f * 2.5
    for _ in range(14):
        mid = 0.5 * (lo + hi)
        if turn_time(mid, sg) > 1.0 / f: lo = mid
        else: hi = mid
    w0 = 0.5 * (lo + hi); T = turn_time(w0, sg); th, w, t, dt = REST, sg * w0, 0.0, 0.002
    while t < u * T:
        w += (look(TRAP, th) - 0.5 * GAMMA * w) * dt; th += math.degrees(w * dt); t += dt
    return th, w


def run(a, dt=0.002, T=300.0):
    d, level, cmap, ca, C, start, seed, k = a[:8]; f0 = a[8] if len(a) > 8 else 0.39
    rng = np.random.default_rng(seed); B.set_map(cmap)
    FP = tables(k * (level / 1600.0) ** 2 * (1 + 0.1 * rng.standard_normal(3)))
    if start == 'rev': th, w = coast_start(f0, d, rng.uniform())
    elif start == 'same': th, w = coast_start(f0, d, rng.uniform(), sg=d)
    else: th, w = REST + rng.uniform(-3, 3), 0.0
    tick0 = rng.uniform(0, INTAKE); hist, trail, pending = [], [], []; cmd = np.zeros(3, bool); last_write = -1.0
    TT = B.TurnTimer(d); state = {}; kfr = 0; nfr = int(round(0.02 / dt)); pushed = 0.0; t_stop = None; f_mean = 0.0; fm_max = 0.0
    for i in range(int(T / dt)):
        t = i * dt
        if i % nfr == 0:
            ang = th + rng.normal(0, 0.05); hist.append((t, ang)); hist = hist[-8:]
            if not trail or t - trail[-1][0] >= 0.1: trail.append((t, ang))
            trail = [p for p in trail if t - p[0] <= 30.0]
            f_mean = B.mean_rate(trail, t, ang, d); f_ag = B.mean_rate(trail, t, ang, -d); fm_max = max(fm_max, f_mean)
            kfr += 1; r_new = TT.add(kfr, ang)
            if r_new is not None and TT.on_target(0.5, 0.05, 3): t_stop = t; break
            if t - last_write >= INTAKE - 1e-9 and len(hist) >= 5:
                last_write = t
                o, est = B.choose_spin(hist, t, level, d, f_mean, 0.5, 0.1, 140.0, ca, 0.15, f_against=f_ag, state=state)
                land = math.ceil((t + C - tick0) / INTAKE) * INTAKE + tick0
                if rng.uniform() > 1 / 400: pending.append((land, np.array(o) > 0))
        while pending and pending[0][0] <= t: cmd = pending.pop(0)[1]
        a_f = sum(look(FP[q], th) for q in range(3) if cmd[q])
        if cmd.any(): pushed += dt
        w += (look(TRAP, th) + a_f - 0.5 * GAMMA * w) * dt; th += math.degrees(w * dt)
    return dict(k=k, d=d, level=level, map=cmap, ca=ca, C=C, start=start, seed=seed, t_stop=t_stop, f_end=f_mean, fm_max=fm_max,
                pushed=pushed, rates=[float(x) for x in TT.rates[-3:]])


if __name__ == '__main__':
    import pandas as pd
    mode = sys.argv[1] if len(sys.argv) > 1 else 'calib'
    if mode == 'calib':   # live 12-01 night settings: g1, ca 0.030, 1600; starts rev / same from a 0.39 Hz coast
        ks = [float(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [0.5, 0.7, 1.0, 1.4]
        cells = [(d, 1600.0, 'g1', 0.030, C, st, sd, k) for k in ks for d in (1, -1) for C in (0.015, 0.030) for st in ('rev', 'same') for sd in range(4)]
        keys = ['k', 'start', 'd']
    else:                 # prediction at k given: levels 1600 / 3200, g1 / g2, ca 0.030 / 0.0
        k = float(sys.argv[2])
        cells = [(d, lv, mp, ca, C, st, sd, k) for lv in (1600.0, 3200.0) for mp in ('g1', 'g2') for ca in (0.030, 0.0) for d in (1, -1)
                 for C in (0.015, 0.030) for st in ('rev', 'same', 'rest') for sd in range(3)]
        keys = ['level', 'map', 'ca', 'start', 'd']
    with ProcessPoolExecutor() as ex: rows = list(ex.map(run, cells))
    R = pd.DataFrame(rows); R['ok'] = R.t_stop.notna(); R['t'] = R.t_stop.fillna(300.0)
    R['rate'] = (0.5 - 0.39) / R.pushed.where(R.ok)   # Hz per pushed second (approx: from 0.39 Hz along d; rest/rev starts differ)
    R.to_json(os.path.join(HERE, f'sim_g2_{mode}_{os.environ.get("TRAP", "trap_postknock_M4.json")[:-5]}.json'), orient='records')
    g = R.groupby(keys).agg(n=('ok', 'size'), fails=('ok', lambda v: int((~v).sum())), t_med=('t', 'median'), t_p90=('t', lambda v: v.quantile(0.9)),
                            pushed_med=('pushed', 'median'), fm_max=('fm_max', 'max'))
    pd.set_option('display.width', 200); print(g.round(2).to_string())
