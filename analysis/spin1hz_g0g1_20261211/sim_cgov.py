#!/usr/bin/env python3
"""G0/G1 (2026-12-11, Mac only, sim; D, not reviewed). Can an in-model (C) push-map governor take the rotor from 0.5 Hz to 1 Hz
and hold +-1 %?  Plant = ../spinup_g2_20261203/sim_g2.py (post-knock trap, g2 push map x k x (level/1600)^2, per-electrode
amplitude x (1 + 0.1 N(0,1)), damping 3.5e-4 /s on energy). The controller re-decides every plant step (2 ms) from an ANGLE
ESTIMATE; what differs between runs is only how that estimate is made:
  G0  'ideal': theta_hat = theta(t - delay) + slowly varying error (OU, rms sigma, 50 ms correlation)   -> the angle budget
  G1  'epics': 50 fps tracker (noise 0.3 deg) -> worker2 quadratic fit over 8 frames after L_proc -> EPICS write, lands on the
               next 8 Hz intake + C; the block predicts from the frame time with its own model (trap M4 + its own pushes at k 0.7)
      'adc'  : same frames, each landing L_proc + 1 ms after the frame (DAC -> ADC), same predictor
      'kin'  : like epics but the block predicts with the quadratic only (no trap model)
Governor (in-model): mean rate over the last turn of theta_hat (brake_offsets.mean_rate); along d: the electrode with the most
push at theta_hat; brake: most push against the motion. 'bang': full level outside a +-tol/2 deadband; 'prop': level so that the
push (V^2) is proportional to the rate error, saturating at LEVEL at err = pband.
Start: free coast along d at 0.5 Hz, random phase. Pass (plan G0/G1): reach 1 Hz (3 turns within 1 %) by 300 s, then every turn of
the next 300 s within 1 % of 1 Hz (true angle, turn-timed). Gate pass: >= 8 of the 12 cells of a setting."""
import json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
G2D = os.path.join(HERE, '..', 'spinup_g2_20261203')
os.environ.setdefault('ALT_LAB_UTILS', '/private/tmp/claude-501/s/528826441494/scratchpad/altorder')
sys.path.insert(0, G2D)
import sim_g2 as S  # noqa: E402  (plant tables, coast_start, brake_offsets as S.B with map 'g2')
B = S.B
TRAPS = {m: (lambda TR: (lambda a: a - a.mean())(np.interp(S.TH, TR['theta_deg'], TR['acc'], period=360.0)))(
    json.load(open(os.path.join(G2D, f'trap_postknock_{m}.json')))) for m in ('M4', 'M12')}
LEVEL, FT = 3200.0, 1.0
PLANTS = [('M4', 0.7), ('M12', 0.5), ('M4', 1.0)]          # (trap, push scale k): nominal, other trap + weak, strong


def mean_rate_interp(trail, t_now, th_now, d):
    """Rate over the last full turn along d, with the 360-deg-back crossing interpolated between trail samples
    (an in-model block at 2048/s would resolve it; the 20 ms-sampled live version biases the rate low by up to 2 %)."""
    for j in range(len(trail) - 1, 0, -1):
        t1, a1 = trail[j - 1]; t2, a2 = trail[j]
        if d * (th_now - a1) >= 360.0:
            x2, x1 = d * (th_now - a2), d * (th_now - a1)
            tc = t1 + (t2 - t1) * (x1 - 360.0) / (x1 - x2) if x1 != x2 else t1
            return 1.0 / max(t_now - tc, 1e-3)
    return B.mean_rate(trail, t_now, th_now, d)


def cells(setting):
    return [dict(setting, d=d, trap=tp, k=k, seed=sd) for d in (1, -1) for tp, k in PLANTS for sd in (0, 1)]


def run(c, dt=0.002, T=600.0):
    rng = np.random.default_rng(1000 * c['seed'] + 7 * (c['d'] + 2) + int(10 * c['k']))
    B.set_map('g2'); d = c['d']
    S.TRAP = TRAPS[c['trap']]                                    # coast_start uses S.TRAP
    TRAP = TRAPS[c['trap']]
    FP = S.tables(c['k'] * (LEVEL / 1600.0) ** 2 * (1 + 0.1 * rng.standard_normal(3)))    # plant push at full LEVEL
    FM = S.tables(0.7 * (LEVEL / 1600.0) ** 2 * np.ones(3)); TM = TRAPS['M4']              # the block's own model
    th, w = S.coast_start(0.5, d, rng.uniform(), sg=d)
    mode = c['est']; tol = c.get('tol', 0.01); pband = c.get('pband', 0.12); gov = c.get('gov', 'prop')
    nfr = int(round(0.02 / dt)); Lp = c.get('lproc', 0.025); Cl = 0.015; tick0 = rng.uniform(0, S.INTAKE)
    frames = []                       # (t_frame, measured angle)
    pend = []                         # (t_land, t_frame, th_f, w_f, al_f) waiting to land in the block
    have = None                       # latest landed sample in the block
    cmdlog = []                       # (t, q, level) the block's own outputs (for its predictor)
    n_ou = 0.0; a_ou = math.exp(-dt / 0.05)
    hist_true = []                    # delayed-truth buffer for 'ideal'
    trail = []; TT = B.TurnTimer(d); kfr = 0; t_reach = None; q_on, lev = -1, 0.0
    errs = []; wmax = 0.0; reach_rates = []
    last_write = -1.0
    for i in range(int(T / dt)):
        t = i * dt
        # ---- sensing ----
        if mode == 'ideal':
            hist_true.append((t, th, w))
            k_del = int(round(c['delay'] / dt))
            tt_, th_d, w_d = hist_true[max(0, len(hist_true) - 1 - k_del)]
            hist_true = hist_true[-(k_del + 2):]
            n_ou = a_ou * n_ou + math.sqrt(1 - a_ou * a_ou) * c['sigma'] * rng.standard_normal()
            th_hat = th_d + n_ou
        else:
            if i % nfr == 0:
                frames.append((t, th + rng.normal(0, 0.3))); frames = frames[-8:]
                if len(frames) >= 5:
                    tt = np.array([f[0] for f in frames]) - t; yy = np.array([f[1] for f in frames])
                    p = np.polyfit(tt, yy, 2); samp = (t + c.get('tfbias', 0.0), p[2], p[1], 2 * p[0])   # frame time as the block believes it (tfbias = timestamp error)
                    t_ready = t + Lp
                    if mode == 'adc':
                        pend.append((t_ready + 0.001 + rng.uniform(0, c.get('jit', 0.0)),) + samp)
                    else:                                                           # EPICS: lands on the 8 Hz intake grid
                        land = math.ceil((t_ready + rng.uniform(0, c.get('jit', 0.0)) + Cl - tick0) / S.INTAKE) * S.INTAKE + tick0
                        if rng.uniform() > 1 / 400: pend.append((land,) + samp)
                pend.sort(key=lambda x: x[0])
            newest = None
            while pend and pend[0][0] <= t:
                newest = pend.pop(0)
            if newest is not None:
                have = newest[1:]                                   # last write before the intake wins
                tf, thf, wf, alf = have
                mx, mv, ms = thf, math.radians(wf), tf              # block model state restarts at the frame time
            if have is None:
                th_hat = th
            elif mode == 'kin':
                tf, thf, wf, alf = have; h = t - tf
                th_hat = thf + wf * h + 0.5 * alf * h * h
            else:                                                   # advance the block's model (trap M4 + own pushes, k 0.7) to now
                j = len(cmdlog) - 1
                while j > 0 and cmdlog[j][0] > ms: j -= 1
                while ms < t - 1e-9:
                    while j + 1 < len(cmdlog) and cmdlog[j + 1][0] <= ms: j += 1
                    q, lv = (cmdlog[j][1], cmdlog[j][2]) if cmdlog else (-1, 0.0)
                    acc = S.look(TM, mx) - 0.5 * S.GAMMA * mv + (S.look(FM[q], mx) * (lv / LEVEL) ** 2 if q >= 0 else 0.0)
                    st = min(0.002, t - ms); mv += acc * st; mx += math.degrees(mv * st); ms += st
                th_hat = mx
        errs.append(th_hat - th)
        # ---- governor (in-model, every step) ----
        if i % nfr == 0:
            if not trail or t - trail[-1][0] >= 0.02: trail.append((t, th_hat))
            trail = [p for p in trail if t - p[0] <= 10.0]
        f_mean = mean_rate_interp(trail, t, th_hat, d)
        e = FT - f_mean
        wsgn = math.copysign(1.0, w) if mode == 'ideal' else math.copysign(1.0, (th_hat - errs_prev) if i else d)
        if gov == 'bang':
            want = 1 if e > tol / 2 * FT else (-1 if e < -tol / 2 * FT else 0); lev = LEVEL if want else 0.0
        else:
            want = int(np.sign(e)); lev = LEVEL * math.sqrt(min(1.0, abs(e) / (pband * FT))) if want else 0.0
        q_new = -1
        if want != 0:
            vals = [(d if want > 0 else -d) * B.push(q, th_hat % 360.0) for q in range(3)]
            qb = int(np.argmax(vals))
            if vals[qb] > 0.15: q_new = qb
        if q_new != q_on or (cmdlog and abs(cmdlog[-1][2] - lev) > 1.0):
            cmdlog.append((t, q_new, lev if q_new >= 0 else 0.0)); cmdlog = cmdlog[-400:]
        q_on = q_new
        errs_prev = th_hat
        if 'trace' in c and i % 5 == 0: c['trace'].append((t, f_mean, q_on, lev, math.degrees(w), th))
        # ---- plant ----
        a_f = S.look(FP[q_on], th) * (lev / LEVEL) ** 2 if q_on >= 0 else 0.0
        w += (S.look(TRAP, th) + a_f - 0.5 * S.GAMMA * w) * dt; th += math.degrees(w * dt)
        wmax = max(wmax, abs(math.degrees(w)))
        if i % nfr == 0:
            kfr += 1
            if TT.add(kfr, th) is not None and t_reach is None and TT.on_target(FT, 0.01, 3):
                t_reach = t; n_at_reach = len(TT.rates)
    rates = np.array(TT.rates)
    ok = False; frac1 = frac5 = 0.0; worst = (0.0, 0.0); hold = np.array([])
    if t_reach is not None and t_reach <= 300.0:
        # turns completed in the 300 s after reaching: approximate by turn count ~ 300 s at ~1 Hz
        hold = rates[n_at_reach:]
        cum = np.cumsum(1.0 / np.maximum(hold, 1e-3)); hold = hold[cum <= 300.0]
        if hold.size > 50:
            frac1 = float(np.mean(abs(hold / FT - 1) < 0.01)); frac5 = float(np.mean(abs(hold / FT - 1) < 0.05))
            worst = (float(hold.min()), float(hold.max())); ok = frac1 == 1.0
    E = np.array(errs[int(10 / dt):])
    c.pop('trace', None)
    return dict(c, t_reach=t_reach, ok=ok, frac1=frac1, frac5=frac5, worst=worst, n_hold=int(hold.size),
                err_rms=float(E.std()), err_p95=float(np.percentile(abs(E - E.mean()), 95)), err_bias=float(E.mean()), wmax=wmax)


def summarize(rows, keys):
    import pandas as pd
    R = pd.DataFrame(rows)
    g = R.groupby(keys).agg(n=('ok', 'size'), passed=('ok', 'sum'), reached=('t_reach', lambda v: int(v.notna().sum())),
                            t_reach_med=('t_reach', 'median'), frac1=('frac1', 'mean'), frac5=('frac5', 'mean'),
                            err_rms=('err_rms', 'median'), err_p95=('err_p95', 'median'), wmax=('wmax', 'max'))
    return g.round(3)


if __name__ == '__main__':
    import pandas as pd
    pd.set_option('display.width', 220)
    which = sys.argv[1]
    if which == 'smoke':
        print(run(dict(est='ideal', delay=0.0, sigma=0.0, gov='prop', d=1, trap='M4', k=0.7, seed=0), T=float(sys.argv[2])))
        sys.exit()
    if which == 'g0':
        S_ = [dict(est='ideal', delay=dl, sigma=sg, gov='prop', pband=0.12) for dl in (0.0, 0.025, 0.05, 0.1) for sg in (0.0, 3.0, 6.0, 12.0)]
        S_ += [dict(est='ideal', delay=dl, sigma=sg, gov=g, pband=pb) for g, pb in (('prop', 0.06), ('prop', 0.25), ('bang', 0.0))
               for dl in (0.0, 0.05) for sg in (0.0, 6.0)]
        keys = ['gov', 'pband', 'delay', 'sigma']
    else:
        S_ = [dict(est=e, gov='prop', pband=0.12, tfbias=tb, jit=jt) for e in ('epics', 'kin', 'adc')
              for tb, jt in ((0.0, 0.0), (0.0, 0.03), (0.02, 0.03), (-0.02, 0.03))]
        keys = ['est', 'tfbias', 'jit']
    allc = [c for s in S_ for c in cells(s)]
    with ProcessPoolExecutor() as ex:
        rows = list(ex.map(run, allc, chunksize=1))
    json.dump(rows, open(os.path.join(HERE, f'{which}_cells.json'), 'w'), indent=0, default=float)
    out = summarize(rows, keys).to_string()
    open(os.path.join(HERE, f'{which}_summary.txt'), 'w').write(out + '\n'); print(out)
