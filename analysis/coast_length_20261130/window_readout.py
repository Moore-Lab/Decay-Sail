#!/usr/bin/env python3
"""Coast-length readout (2026-11-30): gamma per coast from the first T s of each coast, pair dgamma, laser effect and
pair scatter vs T. Reads run folders only (Dropbox copies). Same turn finder as tilt_readout.py.

    python3 window_readout.py RUN_DIR [RUN_DIR ...] [--windows 180,300,420]

Per coast: window = field_off + 5 s to min(field_off + 5 + T, coast_end - 2); turns from the tracker angle; gamma =
-slope of a straight line in ln f vs t (uHz), at the window's mean frequency f_w. Pair and direction come from series.csv
(pair, dir columns; for runs without a pair column, pair = (n + 1) // 2, valid only for + - order). Laser state from
laser.csv 'coast_start Oxx' rows. dgamma = gamma(-) - gamma(+). Laser effect = mean dgamma(on) - mean dgamma(off),
error sqrt(sem_on^2 + sem_off^2). Scatter = pooled sd of dgamma about each state's mean.
"""
import argparse, csv, glob, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tilt_tuning_20261123'))
from tilt_readout import read_window, turns, FPS  # noqa: E402


def coasts(run):
    S = list(csv.DictReader(open(os.path.join(run, 'series.csv'))))
    st = {}
    for r in csv.DictReader(open(os.path.join(run, 'laser.csv'))):
        if r['event'].startswith('coast_start'):
            st[r['event'].split()[1]] = r['state']
    out = []
    for r in S:
        if not r.get('coast_end_host'):
            continue
        n = r['name']
        pair = int(r['pair']) if r.get('pair') else (int(n[1:]) + 1) // 2
        out.append(dict(name=n, pair=pair, dir=int(r['dir']), t_off=float(r['field_off_host']),
                        t_end=float(r['coast_end_host']), state=st.get(n, '')))
    return out


def gamma_window(csvp, c, T, s0=5.0):
    t0 = c['t_off'] + s0; t1 = min(t0 + T, c['t_end'] - 2)
    R = read_window(csvp, t0, t1)
    if len(R) < 500:
        return None
    k, h, a, r, n = R.T
    t = k / FPS; t = t + np.median(h - t) - t0
    th = np.degrees(np.unwrap(np.radians(a)))
    tr, dropped = turns(t, th, c['dir'], n >= 0.5)
    if len(tr) < 10:
        return None
    p = np.polyfit(tr[:, 0], np.log(tr[:, 1]), 1)
    return dict(gamma=-1e6 * p[0], f_w=float(tr[:, 1].mean()), n_turns=len(tr), T_used=t1 - t0, t_mid=0.5 * (t0 + t1))


def summarise(rows):
    P = {}
    for x in rows:
        P.setdefault(x['pair'], []).append(x)
    pairs = []
    for k, v in sorted(P.items()):
        if len(v) != 2 or v[0]['state'] != v[1]['state'] or {x['dir'] for x in v} != {1, -1}:
            continue
        g = {x['dir']: x['gamma'] for x in v}
        pairs.append(dict(pair=k, state=v[0]['state'], dg=g[-1] - g[1], t=np.mean([x['t_mid'] for x in v]),
                          f=np.mean([x['f_w'] for x in v])))
    on = np.array([p['dg'] for p in pairs if p['state'] == 'on']); off = np.array([p['dg'] for p in pairs if p['state'] == 'off'])
    res = np.r_[on - on.mean(), off - off.mean()]
    sc = np.sqrt(np.sum(res ** 2) / (len(res) - 2))
    eff = on.mean() - off.mean(); err = np.hypot(on.std(ddof=1) / np.sqrt(len(on)), off.std(ddof=1) / np.sqrt(len(off)))
    return dict(n_on=len(on), n_off=len(off), off=off.mean(), on=on.mean(), effect=eff, err=err, scatter=sc,
                f=np.mean([p['f'] for p in pairs])), pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('runs', nargs='+')
    ap.add_argument('--windows', default='180,300,420')
    ap.add_argument('--starts', default='5', help='window start(s), s after field off')
    ap.add_argument('--out', default=os.path.dirname(os.path.abspath(__file__)))
    a = ap.parse_args()
    W = [float(x) for x in a.windows.split(',')]
    with open(os.path.join(a.out, 'window_summary.csv'), 'a') as fs:
        for run in a.runs:
            run = os.path.expanduser(run.rstrip('/'))
            csvp = (sorted(glob.glob(os.path.join(run, 'tracker', 'blob_live_gps*.csv'))) or sorted(glob.glob(os.path.join(run, 'tracker*', 'blob_live_gps*.csv'))))[-1]
            C = coasts(run); tag = '/'.join(run.split('/')[-3:])
            print(f'== {tag}: {len(C)} coasts')
            for s0 in [float(x) for x in a.starts.split(',')]:
             for T in W:
                rows = []
                for c in C:
                    g = gamma_window(csvp, c, T, s0)
                    if g:
                        rows.append({**c, **g})
                if not rows:
                    continue
                s, pairs = summarise(rows)
                print(f'  start {s0:3.0f}s T={T:4.0f}s f_w={s["f"]:.3f}  pairs on/off {s["n_on"]}/{s["n_off"]}  dgamma off {s["off"]:+.2f} on {s["on"]:+.2f}'
                      f'  laser {s["effect"]:+.2f} +- {s["err"]:.2f}  scatter {s["scatter"]:.2f} uHz')
                fs.write(f'{tag},{s0:.0f},{T:.0f},{s["f"]:.4f},{s["n_on"]},{s["n_off"]},{s["off"]:.3f},{s["on"]:.3f},{s["effect"]:.3f},{s["err"]:.3f},{s["scatter"]:.3f}\n')
                with open(os.path.join(a.out, f'pairs_{tag.replace("/", "_")}_s{s0:.0f}_T{T:.0f}.csv'), 'w') as fp:
                    w = csv.DictWriter(fp, fieldnames=list(pairs[0])); w.writeheader(); w.writerows(pairs)


if __name__ == '__main__':
    main()
