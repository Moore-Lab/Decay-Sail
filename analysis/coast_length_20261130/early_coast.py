#!/usr/bin/env python3
"""Is there extra drag / torque / scatter early in each coast, right after the spin-up and field off? (2026-11-30)

For every coast of every run: gamma in consecutive BIN-s windows from field off + 5 s (straight line in ln f vs t over
the turns in that window, uHz). Per run and window: mean gamma (average of + and -), dgamma = gamma(-) - gamma(+) for
laser-off pairs, and the pair scatter of dgamma in that window (pooled sd about each laser state's mean).
Pair/dir from series.csv (pair column, else (n+1)//2 for + - order); laser state from laser.csv (coast_start rows, or
the pair's 'set' row; none -> off). Reads Dropbox copies only. Writes early_coast.csv and plots/early_coast.png.
"""
import csv, glob, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tilt_tuning_20261123'))
from tilt_readout import read_window, turns, FPS  # noqa: E402

D = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/')
RUNS = [  # tag, run dir, tracker dir, note
    ('11-14', '2026-11-14/overnight/series', '2026-11-14/overnight/tracker', '600 s, slow spin-up, untuned, no laser'),
    ('11-17', '2026-11-17/laser/nd3_night', None, '600 s, slow, untuned, ND3'),
    ('11-18', '2026-11-18/laser/nd2_run', None, '600 s, slow, untuned, ND2'),
    ('11-22', '2026-11-22/fast_5min', None, '300 s, fast, untuned, no laser'),
    ('11-24', '2026-11-24/laser/nd2_fast_tuned', None, '300 s, fast, tuned, ND2 mis-aimed'),
    ('11-27', '2026-11-27/laser/nd2_tuned_420_reaimed', None, '420 s, fast, tuned, ND2'),
    ('11-28', '2026-11-28/laser/nd2_alt_420', None, '420 s, fast, tuned, ND2, alt order'),
]
BIN, NBIN = 60.0, 10


def coasts(run):
    st, pst = {}, {}
    lp = os.path.join(run, 'laser.csv')
    if os.path.exists(lp):
        for r in csv.DictReader(open(lp)):
            if r['event'].startswith('coast_start'):
                st[r['event'].split()[1]] = r['state']
            elif r['event'] == 'set' and r.get('pair'):
                pst[int(float(r['pair']))] = r['state']
    out = []
    for r in csv.DictReader(open(os.path.join(run, 'series.csv'))):
        if not r.get('coast_end_host') or not r.get('field_off_host'):
            continue
        n = r['name']; pair = int(r['pair']) if r.get('pair') else (int(n[1:]) + 1) // 2
        out.append(dict(name=n, pair=pair, dir=int(r['dir']), t_off=float(r['field_off_host']), t_end=float(r['coast_end_host']),
                        spin=float(r['field_off_host']) - float(r['spin_start_host']),
                        state=st.get(n, pst.get(pair, 'off')) or 'off'))
    return out


def bins(csvp, c):
    t0, t1 = c['t_off'] + 5, c['t_end'] - 2
    R = read_window(csvp, t0, t1)
    g = np.full(NBIN, np.nan)
    if len(R) < 500:
        return g, np.nan
    k, h, a, r, n = R.T
    t = k / FPS; t = t + np.median(h - t) - t0
    tr, _ = turns(t, np.degrees(np.unwrap(np.radians(a))), c['dir'], n >= 0.5)
    for j in range(NBIN):
        s = (tr[:, 0] >= j * BIN) & (tr[:, 0] < (j + 1) * BIN)
        if s.sum() >= 15 and tr[s, 0].max() - tr[s, 0].min() > 0.8 * BIN:
            g[j] = -1e6 * np.polyfit(tr[s, 0], np.log(tr[s, 1]), 1)[0]
    return g, tr[0, 1] if len(tr) else np.nan


def main():
    rows, res = [], {}
    for tag, rd, td, note in RUNS:
        run = D + rd
        csvp = sorted(glob.glob(os.path.join(D + td if td else run, 'tracker' if not td else '', 'blob_live_gps*.csv')))[-1]
        C = coasts(run)
        G = {}
        for c in C:
            g, f0 = bins(csvp, c); G[c['name']] = (c, g, f0)
        P = {}
        for c, g, f0 in G.values():
            P.setdefault(c['pair'], []).append((c, g))
        dg, state, spin = [], [], []
        for k, v in sorted(P.items()):
            if len(v) != 2 or v[0][0]['state'] != v[1][0]['state'] or {x[0]['dir'] for x in v} != {1, -1}:
                continue
            gp = [x[1] for x in v if x[0]['dir'] == 1][0]; gm = [x[1] for x in v if x[0]['dir'] == -1][0]
            dg.append(gm - gp); state.append(v[0][0]['state']); spin.append([x[0]['spin'] for x in v])
        dg = np.array(dg); state = np.array(state)
        allg = np.array([g for _, g, _ in G.values()])
        print(f'== {tag} ({note}): {len(C)} coasts, {len(dg)} pairs')
        print('   window(s)   n_pairs  mean_gamma  dgamma_off  scatter   (uHz)')
        for j in range(NBIN):
            ok = ~np.isnan(dg[:, j])
            if ok.sum() < 6:
                continue
            r_ = []
            for s in ('on', 'off'):
                m = ok & (state == s)
                if m.sum() > 1:
                    r_.append(dg[m, j] - dg[m, j].mean())
            r_ = np.concatenate(r_); sc = np.sqrt(np.sum(r_ ** 2) / (len(r_) - len(set(state[ok]))))
            off = dg[ok & (state == 'off'), j]
            mg = np.nanmean(allg[:, j])
            print(f'   {5 + j * BIN:4.0f}-{5 + (j + 1) * BIN:4.0f}  {ok.sum():5d}   {mg:9.1f}   {off.mean() if len(off) else np.nan:+8.2f}   {sc:6.2f}')
            rows.append(dict(run=tag, t0=5 + j * BIN, n_pairs=int(ok.sum()), mean_gamma=round(mg, 2),
                             dgamma_off=round(float(off.mean()) if len(off) else np.nan, 3), scatter=round(sc, 3)))
        res[tag] = (dg, state, note)
    with open(os.path.join(HERE, 'early_coast.csv'), 'w') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    os.makedirs(os.path.join(HERE, 'plots'), exist_ok=True)
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.5))
    for tag in res:
        R = [r for r in rows if r['run'] == tag]; x = [r['t0'] + BIN / 2 for r in R]
        ax[0].plot(x, [r['mean_gamma'] - R[-1]['mean_gamma'] for r in R], 'o-', label=tag)
        ax[1].plot(x, [r['dgamma_off'] for r in R], 'o-', label=tag)
        ax[2].plot(x, [r['scatter'] for r in R], 'o-', label=tag)
    ax[0].set_ylabel('mean gamma minus last window (uHz)'); ax[1].set_ylabel('dgamma, laser-off pairs (uHz)')
    ax[2].set_ylabel('pair scatter of dgamma in window (uHz)')
    for a in ax:
        a.set_xlabel('time since field off (s), 60 s windows'); a.grid(alpha=.3)
    ax[2].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, 'plots', 'early_coast.png'), dpi=120)


if __name__ == '__main__':
    main()
