#!/usr/bin/env python3
"""Readout of every finished coast not yet in <run>/tilt_log.csv, then a per-pair table with laser state, coast order
and the tracking rule.   usage: pair_readout.py RUN_DIR [NOTE]

Pairs come from series.csv: the `pair` column when present (coast_series --order), else step parity (O01+O02, ...).
Inside a pair the + coast is the one with dir == 1 and the - coast the one with dir == -1, WHATEVER their order, so
split = g+ - g- and dgamma = g- - g+ do not depend on --order. Needs tilt_readout.py (env TILT_READOUT, default
~/wt_main/analysis/tilt_tuning_20261123/tilt_readout.py) and pin_fit.py next to this file."""
import csv, glob, os, subprocess, sys

D = sys.argv[1]; NOTE = sys.argv[2] if len(sys.argv) > 2 else ''
RO = os.environ.get('TILT_READOUT', os.path.expanduser('~/wt_main/analysis/tilt_tuning_20261123/tilt_readout.py'))
PF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pin_fit.py')


def pairs_from_series(rows):
    """[(pair_no, order, plus_name, minus_name)] from series.csv rows (finished coasts only)."""
    groups = {}
    for r in rows:
        try:
            k = int(r['pair']) if r.get('pair') else (int(r['name'][1:]) + 1) // 2
        except ValueError:
            k = (int(r['name'][1:]) + 1) // 2
        groups.setdefault(k, []).append(r)
    out = []
    for k in sorted(groups):
        g = groups[k]
        if len(g) != 2:
            continue
        plus = [r for r in g if int(r['dir']) == 1]; minus = [r for r in g if int(r['dir']) == -1]
        if len(plus) != 1 or len(minus) != 1:
            print(f'pair {k}: directions {[r["dir"] for r in g]} are not one + and one -, skipped'); continue
        order = g[0].get('order') or ('+-' if int(g[0]['dir']) == 1 else '-+')
        out.append((k, order, plus[0]['name'], minus[0]['name']))
    return out


trk = glob.glob(D + '/tracker/blob_live_gps*.csv')[0]
ser = [r for r in csv.DictReader(open(D + '/series.csv')) if r.get('coast_end_host')]
laser = {}
if os.path.exists(D + '/laser.csv'):
    for r in csv.DictReader(open(D + '/laser.csv')):
        if r['event'].startswith('coast_start'):
            laser[r['event'].split()[1]] = r['state']
done = set()
if os.path.exists(D + '/tilt_log.csv'):
    done = {r['coast'] for r in csv.DictReader(open(D + '/tilt_log.csv'))}
pins = {}
if os.path.exists(D + '/pin_fits.txt'):
    for l in open(D + '/pin_fits.txt'):
        if l.startswith('pin_fit'):
            pins[l.split()[1].rstrip(':')] = l.strip()
for r in ser:
    c = r['name']
    if c in done:
        continue
    if 'on target' not in r['stop_reason']:
        print(f"{c}: not on target, skipped ({r['stop_reason'][:40]})"); continue
    note = f"{NOTE}; laser {laser.get(c, '?')}".strip('; ')
    out = subprocess.run(['nice', '-n', '19', 'python3', RO, '--run-dir', D, '--coast', c, '--tracker-csv', trk,
                          '--note', note], capture_output=True, text=True).stdout.strip().splitlines()
    if not out or 'gamma' not in out[-1]:
        print(f"{c}: readout failed: {out[-1:]}"); continue
    pf = subprocess.run(['nice', '-n', '19', 'python3', PF, D, trk, c], capture_output=True, text=True).stdout
    pf = [l for l in pf.strip().splitlines() if l.startswith('pin_fit')]
    if pf:
        pins[c] = pf[-1]; open(D + '/pin_fits.txt', 'a').write(pf[-1] + '\n')
tl = {}
for r in (csv.DictReader(open(D + '/tilt_log.csv')) if os.path.exists(D + '/tilt_log.csv') else []):
    try:
        float(r['gamma_uHz']); tl[r['coast']] = r
    except (ValueError, TypeError):
        print(f"{r['coast']}: no gamma (f_start {r.get('f_start')}, n_turns_band {r.get('n_turns_band')}); pair invalid")


def A1(c):
    try: return float(pins[c].split('A1')[1].split()[0])
    except Exception: return float('nan')


def frac(c):
    try: return float(pins[c].split('ncc<0.8:')[1].split()[0])
    except Exception: return float('nan')


def spin(r):
    try: return f"{float(r['field_off_host']) - float(r['spin_start_host']):.0f}"
    except (ValueError, KeyError): return '?'


byname = {r['name']: r for r in ser}
print(f"{'pair':>4} {'laser':5} {'order':5} {'g+':>7} {'g-':>7} {'mean':>7} {'split':>6} {'ncc+':>5} {'ncc-':>5} "
      f"{'f<.8+':>6} {'f<.8-':>6} {'drop':>4} {'A1+':>5} {'A1-':>5} {'depth+':>8} {'h1deg+':>7} {'spin+':>5} {'spin-':>5}  flags")
for k, order, a, b in pairs_from_series(ser):
    if a not in tl or b not in tl:
        continue
    ga, gb = float(tl[a]['gamma_uHz']), float(tl[b]['gamma_uHz'])
    fl = []
    for c in (a, b):
        t = tl[c]
        if int(t['dropped_turns']) > 0: fl.append(f'{c} dropped {t["dropped_turns"]}')
        if float(t['ncc_med']) < 0.90: fl.append(f'{c} ncc_med {t["ncc_med"]}')
        if frac(c) > 1.0: fl.append(f'{c} frac<0.8 {frac(c):.2f}%')
        if A1(c) > 1.0: fl.append(f'{c} A1 {A1(c):.2f}')
    print(f"{k:4d} {laser.get(a, '?'):5} {order:5} {ga:7.2f} {gb:7.2f} {(ga + gb) / 2:7.2f} {ga - gb:6.2f} "
          f"{float(tl[a]['ncc_med']):5.3f} {float(tl[b]['ncc_med']):5.3f} {frac(a):6.2f} {frac(b):6.2f} "
          f"{int(tl[a]['dropped_turns']) + int(tl[b]['dropped_turns']):4d} {A1(a):5.2f} {A1(b):5.2f} "
          f"{float(tl[a]['depth_J']):8.2e} {float(tl[a]['h1_deg']):7.1f} {spin(byname[a]):>5} {spin(byname[b]):>5}  "
          f"{'; '.join(fl) if fl else 'ok'}")
