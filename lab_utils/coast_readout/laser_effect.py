#!/usr/bin/env python3
"""Laser-injection convention summary for an interleaved run:  laser_effect.py RUN_DIR
dgamma = gamma(-) - gamma(+) per pair (the + and - coasts found by their `dir` in series.csv, whatever their order);
effect = mean dgamma(on) - mean dgamma(off) +/- sem; ABBA per off,on,on,off block aligned by pair number;
scatter = SD of dgamma with its laser-state mean removed; heating check = pair-mean on - off; with --order alt runs,
the effect is also given per pair order (+- / -+) and the order difference per laser state."""
import csv, sys, numpy as np

D = sys.argv[1]
tl = {}
for r in csv.DictReader(open(D + '/tilt_log.csv')):
    try:
        float(r['gamma_uHz']); tl[r['coast']] = r
    except (ValueError, TypeError):
        print(f"{r['coast']}: no gamma (n_turns_band {r.get('n_turns_band')}), pair excluded")
laser = {r['event'].split()[1]: r['state'] for r in csv.DictReader(open(D + '/laser.csv'))
         if r['event'].startswith('coast_start')}
ser = [r for r in csv.DictReader(open(D + '/series.csv')) if r.get('coast_end_host')]
groups = {}
for r in ser:
    try:
        k = int(r['pair']) if r.get('pair') else (int(r['name'][1:]) + 1) // 2
    except ValueError:
        k = (int(r['name'][1:]) + 1) // 2
    groups.setdefault(k, []).append(r)
P = []   # (pair, state, dgamma, pair mean, order)
for k in sorted(groups):
    g = groups[k]
    plus = [r['name'] for r in g if int(r['dir']) == 1]; minus = [r['name'] for r in g if int(r['dir']) == -1]
    if len(plus) != 1 or len(minus) != 1 or plus[0] not in tl or minus[0] not in tl:
        continue
    gp, gm = float(tl[plus[0]]['gamma_uHz']), float(tl[minus[0]]['gamma_uHz'])
    order = g[0].get('order') or ('+-' if int(g[0]['dir']) == 1 else '-+')
    P.append((k, laser[plus[0]], gm - gp, (gp + gm) / 2, order))
st = np.array([p[1] for p in P]); dg = np.array([p[2] for p in P]); pm = np.array([p[3] for p in P])
od = np.array([p[4] for p in P])
on = dg[st == 'on']; off = dg[st == 'off']


def sem(x):
    return x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else float('nan')


eff = on.mean() - off.mean(); e = np.sqrt(sem(on) ** 2 + sem(off) ** 2)
print(f"pairs {len(P)} (on {len(on)}, off {len(off)}); dgamma = gamma(-) - gamma(+)")
print(f"dgamma off: mean {off.mean():+.2f} sd {off.std(ddof=1):.2f} sem {sem(off):.2f}")
print(f"dgamma on : mean {on.mean():+.2f} sd {on.std(ddof=1):.2f} sem {sem(on):.2f}")
print(f"LASER EFFECT (on - off) = {eff:+.2f} +/- {e:.2f} uHz   (expected +5.3 at ND2; 11-18: +7.4 +/- 2.6)")
blocks = []; byn = {p[0]: p for p in P}
for b in range(1, max(byn) + 1, 4):
    q = [byn.get(b + j) for j in range(4)]
    if all(q) and [x[1] for x in q] == ['off', 'on', 'on', 'off']:
        blocks.append((q[1][2] + q[2][2]) / 2 - (q[0][2] + q[3][2]) / 2)
blocks = np.array(blocks)
if len(blocks) > 1:
    print(f"ABBA: {len(blocks)} complete blocks, effect {blocks.mean():+.2f} +/- {sem(blocks):.2f} uHz "
          f"(block values {', '.join(f'{b:+.1f}' for b in blocks)})")
res = dg.copy(); res[st == 'on'] -= on.mean(); res[st == 'off'] -= off.mean()
print(f"pair scatter (SD of dgamma, laser-state mean removed): {res.std(ddof=1):.2f} uHz   (11-22 fast_5min: 4.15)")
X = np.column_stack([np.ones(len(dg)), np.arange(len(dg)), (st == 'on').astype(float)])
c, _, _, _ = np.linalg.lstsq(X, dg, rcond=None)
r = dg - X @ c; s2 = r.var(ddof=3); cov = s2 * np.linalg.inv(X.T @ X)
print(f"linear-drift fit: effect {c[2]:+.2f} +/- {np.sqrt(cov[2, 2]):.2f} uHz, drift {c[1] * len(dg):+.2f} uHz over the run")
hon = pm[st == 'on']; hoff = pm[st == 'off']
print(f"heating check (pair-mean gamma, on - off): {hon.mean() - hoff.mean():+.2f} +/- "
      f"{np.sqrt(sem(hon) ** 2 + sem(hoff) ** 2):.2f} uHz (off {hoff.mean():.2f}, on {hon.mean():.2f})")
if len(set(od)) > 1:
    for o in ('+-', '-+'):
        m = od == o; on_o = dg[m & (st == 'on')]; off_o = dg[m & (st == 'off')]
        if len(on_o) > 1 and len(off_o) > 1:
            print(f"order {o}: {m.sum()} pairs, dgamma off {off_o.mean():+.2f} on {on_o.mean():+.2f}, "
                  f"effect {on_o.mean() - off_o.mean():+.2f} +/- {np.sqrt(sem(on_o) ** 2 + sem(off_o) ** 2):.2f}")
    for s_ in ('off', 'on'):
        a_ = dg[(st == s_) & (od == '+-')]; b_ = dg[(st == s_) & (od == '-+')]
        if len(a_) > 1 and len(b_) > 1:
            print(f"order difference, laser {s_}: dgamma(+-) - dgamma(-+) = {a_.mean() - b_.mean():+.2f} +/- "
                  f"{np.sqrt(sem(a_) ** 2 + sem(b_) ** 2):.2f}")
print("per pair (state/order, dgamma): " + ", ".join(f"{p[0]}{'+' if p[1] == 'on' else '-'}{p[4]}{p[2]:+.1f}" for p in P))
