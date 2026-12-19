#!/usr/bin/env python3
"""Overnight coast series: repeat (spin-up +, coast, spin-up -, coast) pairs for damping stability over hours (2026-11-14).

    python3 coast_series.py --pairs 25 --outdir ~/spinup/2026-11-14/overnight            # dry: brake_offsets without --live
    python3 coast_series.py --pairs 25 --outdir ~/spinup/2026-11-14/overnight --live     # Molly's go, typed on worker2

Launch detached on worker2 (tmux does not work there), so a closed terminal or Claude session cannot kill it:
    setsid nohup python3 lab_utils/coast_series.py --pairs 40 --outdir DIR --live > DIR/series_console.txt 2>&1 &
    watch: tail -f DIR/series_console.txt        end early: touch DIR/STOP
brake_offsets.py turns the field off on SIGTERM/SIGHUP as on Ctrl-C (2026-11-14). If this script itself is killed
mid-run, series.csv lacks that step's row: the console files have it. If the series stopped early, check the
tracker first (a dead tracker stops the next spin-up on stale frames, safely).

Needs the tracker running first, publishing to 127.0.0.1:5005 (from ~/wt_fb):
    camera_utils/tracking/live_blob_track.py --centre 131.03,178.79 --publish 127.0.0.1:5005 --video-every 10 --outdir DIR

Each step is one brake_offsets.py run, the same settings as the 11-12 coast pairs C1-C6:
    run --map g1 --level 800 --w-push-max 120 --spin-to 0.5 --dir D --stop-on-target 3 --stop-tol 0.01
        --duration 360 --ncc-min 0.70 --enable-outputs [--live] --outdir OUTDIR
then --coast s (default 600) of free coast with nothing written. Directions alternate +1, -1, +1, ... The spin-up
against the current rotation brakes first (brake_offsets' reversal), as in C2/C4/C6.

THIS SCRIPT WRITES NO EPICS CHANNEL. All writes are brake_offsets.py's own (field off in its finally block on every
exit). Here: subprocess runs, read-only cagets (front-end GPS, OFFSET/SW2R/TRAMP/OUTMON per channel) and files.

Stops:
  - spin-up 'on target'                 -> coast, continue
  - spin-up 'duration' (not on target)  -> the field is off anyway: coast, logged as not on target, continue
  - anything else (ncc, stale tracker, speed cap, error, refusal, Ctrl-C, nonzero OFFSET after a run)
                                        -> STOP THE SERIES. No more runs, no final brake; the rotor coasts free.
  - --pairs done, or the file OUTDIR/STOP exists (checked once a second during coasts and before each spin-up),
    or free disk below --min-free-gb    -> the current coast finishes, then one final brake (as D6 on 11-12:
    --level 1600 --spin-to 0.001, --duration 300) and exit.

Files in OUTDIR, per step n (O01, O02, ...; odd = +1, even = -1):
  console_On.txt   brake_offsets output        brake_<host>.csv  brake_offsets log
  coast_On.txt     field_off_host, end_state, coast_end_host, fe_gps (coast_pairs.py format, plus extras)
  series.csv       one row per step: name, dir, start/field-off/coast-end host times, FE GPS, stop reason, last turns

LASER INTERLEAVING (2026-11-16, branch laser-interleave; optional, off unless --laser-pattern is given):
    --laser-pattern off,on,on,off   cycled, one entry per PAIR. Before each pair's + spin-up the script writes
                                    Y1:RDS-OUTS_LASER_OFFSET = --laser-on (default 1000) or --laser-off (default 0),
                                    waits --laser-settle s (default 30), then spins up. The laser never changes during
                                    a pair. The beam path (ND filter, block) is untouched: set it by hand.
    This is the ONLY EPICS write this script makes, and only with --live (dry: printed, not written). On every exit
    (end, STOP, safety stop, error, Ctrl-C, SIGTERM/SIGHUP) the laser offset is restored to the value read at the
    start. laser.csv: one row per switch and per coast start/end: host, FE GPS, pair, state, setpoint, readback, PD.

COAST ORDER (2026-11-27, branch alt-order):
    --order fixed   (default) directions alternate every coast: + - + - ... Every spin-up after the first is a reversal.
                    Hardware command sequence identical to before this option existed (checked with the stub brake).
    --order alt     pairs alternate their internal order: pair 1 is + then -, pair 2 is - then +, pair 3 + then -, ...
                    so the coasts run + - - + + - - + ... Within each pair there is one reversal; at each pair boundary
                    the next spin-up continues in the direction the rotor is already coasting (a same-direction
                    spin-up). brake_offsets' --spin-to governor uses the same recipe for both: it pushes below target
                    and brakes above, and --fast-handover only acts while something turns against --dir. The laser
                    pattern stays per pair, so with a 4-entry pattern and the 2-pair order cycle each laser state sees
                    both orders equally (the run plan printout counts this).
    --plan          print the planned sequence (step, pair, position, direction, spin-up type, laser state) and exit.
                    No EPICS, no files.
GOVERNOR TO --gov-to Hz (2026-12-17, branch cgov; off unless --gov-to is given):
    After each spin-up, govern_feed.py (the y1rds GOV block, outputs on) takes the rotor to --gov-to along the step's
    direction in --gov-s s, then the coast starts. Same-direction steps (--order alt) skip brake_offsets: the governor
    raises the rate the rotor already has (it must be above --gov-fmin; if not, brake_offsets runs first after all).
    Before a reversal, and before the final brake, the governor brakes the current rotation to --gov-brake-to Hz in
    --gov-brake-s s, so brake_offsets reverses from a speed it can handle. A governor run that stops on anything but its
    duration stops the series, and so do two steps in a row short of 0.9 x --gov-to. govern_feed sets and restores the V2/V3/V4 output bits itself.
    12-17 live: dir +1 with --lead 0.03,0.03 took 0.544 -> 1.002 Hz in 7 turns (G-c2); --lead 0.10 braked (G-c).
    --gov-pattern on,off,... (2026-12-19, branch cgov-pattern; needs --gov-to): the governor state per PAIR, cycled like
    --laser-pattern. An 'on' pair is as above. An 'off' pair is the no-governor recipe (12-04/12-06, day_nogov 12-19):
    brake_offsets spin-up or reversal to --spin-to, no governor at all, and a same-direction step is a brake_offsets
    spin-up, not the governor. series.csv gets a 'gov' column (on/off; '-' without --gov-to). With --order alt and
    --laser-pattern off,on,on,off use on,on,off,off so laser x gov, order x gov and laser x order are each balanced per
    4-pair cycle (--plan prints the tables and warns if a pairwise table is unbalanced).
    Both orders write the same files. series.csv has five extra columns (pair, pos, order, spinup_type, spinup_s) and
    coast_On.txt five extra lines; readouts must take a coast's direction from its `dir` column / line, not from the
    step number's parity (lab_utils/coast_readout/ does).
"""
import argparse
import csv
import os
import re
import shutil
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PREFIX = 'Y1:RDS-OUTS'
GPS_PV = 'Y1:DAQ-DC0_GPS'
CHANS = (2, 3, 4)
SPIN = ['--map', 'g1', '--level', '800', '--w-push-max', '120', '--spin-to', '0.5', '--stop-on-target', '3',
        '--stop-tol', '0.01', '--duration', '360', '--enable-outputs']
# --spin-fast (2026-11-21, Phase D on worker2: 6/6 reversals 29-45 s, spin-up from a swing 49 s, all on target):
SPIN_FAST = ['--map', 'g1', '--level', '1600', '--tol', '0.1', '--w-push-max', '140', '--spin-to', '0.5', '--stop-on-target',
             '3', '--stop-tol', '0.05', '--fast-handover', '--duration', '300', '--enable-outputs']
FINAL = ['--map', 'g1', '--level', '1600', '--w-push-max', '120', '--spin-to', '0.001', '--duration', '300',
         '--enable-outputs']
LASER_PV = 'Y1:RDS-OUTS_LASER_OFFSET'
PD_PV = 'Y1:RDS-PD_INMON'


class Laser:
    """Laser offset switching for --laser-pattern. Writes LASER_PV only when live; restore() puts back the start value."""

    def __init__(self, a, rd):
        self.a, self.rd = a, rd
        self.pattern = [s.strip() for s in a.laser_pattern.split(',')] if a.laser_pattern else []
        bad = [s for s in self.pattern if s not in ('on', 'off')]
        if bad:
            raise SystemExit(f'--laser-pattern entries must be on/off, got {bad}')
        self.start = rd.get(LASER_PV) if self.pattern else None
        self.state = None
        self.f = None
        if self.pattern:
            path = os.path.join(a.outdir, 'laser.csv')
            new = not os.path.exists(path)
            self.f = open(path, 'a', buffering=1)
            if new:
                self.f.write('host,fe_gps,pair,event,state,setpoint,readback,pd\n')
            self.log(0, 'start', None, self.start)

    def log(self, pair, event, state, setpoint):
        if self.f:
            self.f.write(f'{time.time():.3f},{self.rd.gps()},{pair},{event},{state or ""},'
                         f'{"" if setpoint is None else setpoint},{self.rd.get(LASER_PV)},{self.rd.get(PD_PV)}\n')

    def set_for_pair(self, pair):
        """pair counts from 1. Returns True if the laser changed (then settle)."""
        if not self.pattern:
            return False
        want = self.pattern[(pair - 1) % len(self.pattern)]
        val = self.a.laser_on if want == 'on' else self.a.laser_off
        changed = want != self.state
        if self.a.live:
            import epics
            epics.caput(LASER_PV, val, wait=True, timeout=3.0)
        else:
            print(f'  [dry] would write {LASER_PV} = {val:g}')
        self.state = want
        self.log(pair, 'set', want, val)
        print(f'  laser {want.upper()} for pair {pair} ({LASER_PV} = {val:g}, readback {self.rd.get(LASER_PV)})',
              flush=True)
        if changed and self.a.laser_settle > 0:
            time.sleep(self.a.laser_settle)
            self.log(pair, 'settled', want, val)
        return changed

    def restore(self):
        if not self.pattern or self.start is None:
            return
        if self.a.live:
            import epics
            epics.caput(LASER_PV, self.start, wait=True, timeout=3.0)
        self.log(0, 'restored', None, self.start)
        print(f'  laser offset restored to the start value {self.start:g} (readback {self.rd.get(LASER_PV)})')


def _sigexit(signum, frame):
    raise SystemExit(f'killed ({signal.Signals(signum).name})')


class Reader:
    """Read-only cagets. None everywhere when EPICS is unavailable (--no-epics, Mac tests)."""

    def __init__(self, on):
        self.e = None
        if on:
            import epics
            self.e = epics

    def get(self, pv):
        return self.e.caget(pv, timeout=3.0, use_monitor=False) if self.e else None

    def gps(self):
        return self.get(GPS_PV)

    def state(self):
        out = {}
        for n in CHANS:
            out[n] = tuple(self.get(f'{PREFIX}_V{n}_{f}') for f in ('OFFSET', 'SW2R', 'TRAMP', 'OUTMON'))
        return out


def fmt_state(st):
    return ' '.join(f'V{n}:' + ','.join('' if v is None else f'{v:g}' for v in st[n]) for n in sorted(st))


def offsets_zero(st):
    return all(st[n][0] is None or abs(st[n][0]) < 0.5 for n in st)


def stop_requested(a):
    return os.path.exists(os.path.join(a.outdir, 'STOP'))


def free_gb(path):
    return shutil.disk_usage(path).free / 1e9


def plan_steps(pairs, first_dir, order):
    """The coast sequence as a list of dicts: i (1-based step), name, pair, pos (1/2 in the pair), dir, order ('+-'/'-+'
    for the pair), spin_type ('first' for step 1, then 'reversal' if the direction changes, else 'same').
    fixed: dir alternates every step (today's behaviour). alt: pair k runs (first, -first) for odd k, (-first, first) for
    even k, so the direction is the same across every pair boundary."""
    steps = []
    prev = None
    for i in range(1, 2 * pairs + 1):
        pair, pos = (i + 1) // 2, 2 - (i % 2)
        if order == 'same':
            d = first_dir
        elif order == 'fixed':
            d = first_dir if i % 2 == 1 else -first_dir
        else:
            lead = first_dir if pair % 2 == 1 else -first_dir
            d = lead if pos == 1 else -lead
        lead = d if pos == 1 else -d
        steps.append(dict(i=i, name=f'O{i:02d}', pair=pair, pos=pos, dir=d,
                          order=('+-' if lead > 0 else '-+'),
                          spin_type=('same' if order == 'same' else 'first') if prev is None
                          else ('reversal' if d != prev else 'same')))
        prev = d
    return steps


def gov_pattern_list(a):
    """--gov-pattern as a list of 'on'/'off' (empty: no pattern). Validates; requires --gov-to."""
    pat = [s.strip() for s in a.gov_pattern.split(',')] if a.gov_pattern else []
    bad = [s for s in pat if s not in ('on', 'off')]
    if bad:
        raise SystemExit(f'--gov-pattern entries must be on/off, got {bad}')
    if pat and not a.gov_to:
        raise SystemExit('--gov-pattern needs --gov-to')
    return pat


def gov_state(a, gpat, pair):
    """'on' / 'off' for this pair ('-' when the governor is not in use at all)."""
    if not a.gov_to:
        return '-'
    if not gpat:
        return 'on'
    return gpat[(pair - 1) % len(gpat)]


def _table(keys, counts):
    return ', '.join(f'{" ".join(k)}: {counts.get(k, 0)}' for k in keys)


def print_plan(steps, pattern, gpat=None, a=None):
    """One line per step, then the laser-state x order balance (for the run plan / --plan); with a governor pattern
    also the (laser, gov), (order, gov) and (laser, gov, order) tables, a warning for any unbalanced pairwise table, and
    what the first step of a pair does at each gov on/off transition."""
    gpat = gpat or []
    gov_of = (lambda pair: gov_state(a, gpat, pair)) if a is not None else (lambda pair: '-')
    print(f'  plan: {len(steps)} coasts, order {"".join("+" if s["dir"] > 0 else "-" for s in steps)}')
    for s in steps:
        las = pattern[(s['pair'] - 1) % len(pattern)] if pattern else '-'
        print(f'    {s["name"]} pair {s["pair"]:2d} pos {s["pos"]} dir {s["dir"]:+d} order {s["order"]} '
              f'spin-up {s["spin_type"]:8s} laser {las}' + (f' gov {gov_of(s["pair"])}' if gpat else ''))
    if pattern:
        combos = {}
        for s in steps:
            if s['pos'] == 1:
                key = (pattern[(s['pair'] - 1) % len(pattern)], s['order'])
                combos[key] = combos.get(key, 0) + 1
        print('  pairs per (laser, order): ' + ', '.join(f'{k[0]} {k[1]}: {v}' for k, v in sorted(combos.items())))
    if gpat:
        firsts = [s for s in steps if s['pos'] == 1]
        las = (lambda pair: pattern[(pair - 1) % len(pattern)] if pattern else '-')
        c3, c_lg, c_og, c_lo = {}, {}, {}, {}
        for s in firsts:
            l, g, o = las(s['pair']), gov_of(s['pair']), s['order']
            for dct, key in ((c3, (l, g, o)), (c_lg, (l, g)), (c_og, (o, g)), (c_lo, (l, o))):
                dct[key] = dct.get(key, 0) + 1
        lv = sorted(set(las(s['pair']) for s in firsts)); gv = sorted(set(gov_of(s['pair']) for s in firsts))
        ov = sorted(set(s['order'] for s in firsts))
        print('  pairs per (laser, gov): ' + _table([(l, g) for l in lv for g in gv], c_lg))
        print('  pairs per (order, gov): ' + _table([(o, g) for o in ov for g in gv], c_og))
        print('  pairs per (laser, order): ' + _table([(l, o) for l in lv for o in ov], c_lo))
        print('  pairs per (laser, gov, order): ' + _table([(l, g, o) for l in lv for g in gv for o in ov], c3))
        for nm, keys, cnt in (('laser x gov', [(l, g) for l in lv for g in gv], c_lg),
                              ('order x gov', [(o, g) for o in ov for g in gv], c_og),
                              ('laser x order', [(l, o) for l in lv for o in ov], c_lo)):
            vals = [cnt.get(k, 0) for k in keys]
            if len(set(vals)) > 1:
                print(f'  ! WARNING: {nm} is unbalanced over the planned pairs ({_table(keys, cnt)}): choose the pair count '
                      f'as a multiple of the pattern periods')
        seen = set()
        print('  gov transitions (first step of a pair, from the previous coast\'s end state):')
        for s in firsts:
            if s['pair'] == 1:
                continue
            key = (gov_of(s['pair'] - 1), gov_of(s['pair']))
            if key in seen:
                continue
            seen.add(key)
            g = key[1]
            if s['spin_type'] == 'same':
                what = ('governor only from the coast\'s end rate (brake_offsets spin-up first if below 0.9 x --gov-to, '
                        'then the governor)' if g == 'on' else
                        'brake_offsets spin-up to --spin-to from the coast\'s end rate (no governor)')
            else:
                what = ('governor brake to --gov-brake-to (skipped with --gov-brake-s 0), brake_offsets reversal, '
                        'governor run-up to --gov-to' if g == 'on' else 'brake_offsets reversal to --spin-to (no governor)')
            print(f'    {key[0]} -> {key[1]} (e.g. {s["name"]}, {s["spin_type"]}): {what}')
    n_same = sum(s['spin_type'] == 'same' for s in steps)
    n_rev = sum(s['spin_type'] == 'reversal' for s in steps)
    print(f'  spin-ups: 1 first, {n_rev} reversal, {n_same} same-direction')


def run_brake(a, args, console):
    """One brake_offsets run; output to the terminal and the console file. -> (stop reason, last-turns text, rc)."""
    cmd = [sys.executable, a.brake_script, 'run'] + args + (['--live'] if a.live else []) + ['--outdir', a.outdir]
    with open(console, 'w') as fh:
        fh.write('# ' + ' '.join(cmd) + '\n'); fh.flush()
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        txt = []
        for line in p.stdout:
            sys.stdout.write(line); fh.write(line); txt.append(line)
        rc = p.wait()
    txt = ''.join(txt)
    if not a.live and 'dry: nothing written' in txt:
        return 'dry', '', rc
    m = re.search(r'stop: ([^;\n]*)', txt)
    reason = m.group(1).strip() if m else f'no stop line (rc {rc})'
    turns = re.search(r'\(([0-9., ]+)\)', reason)
    return reason, (turns.group(1) if turns else ''), rc


def outputs_off(st):
    return all(st[n][1] is None or (int(st[n][1]) & 1024) == 0 for n in st)


def settled_state(rd, wait=3.0):
    """Read the V2-V4 state; if an output bit still reads on, re-read for up to `wait` s (govern_feed's restoring
    SW2S puts take a moment to show in SW2R: 12-17 23:39 the series stopped on a read made right at govern_feed's exit)."""
    t_end = time.time() + wait
    st = rd.state()
    while not outputs_off(st) and time.time() < t_end:
        time.sleep(0.25); st = rd.state()
    return st


def run_gov(a, d, ftarget, fmin, secs, console, lead=None, level=None, pband=None):
    """One govern_feed run, outputs on. -> (stop reason, last turn rates along d, rc).
    level / pband (None = govern_feed's own defaults) are passed as --level / --pband; a.gov_wdog (None = govern_feed's
    own default, 0.5 s) as --wdog on every run (run-up and brake)."""
    cmd = [sys.executable, a.gov_script, 'run', '--enable', '--enable-outputs', '--dir', str(d), '--ftarget', f'{ftarget:g}',
           '--fmin', f'{fmin:g}', '--lead', lead or a.gov_lead, '--duration', f'{secs:g}', '--ncc-min', f'{a.gov_ncc_min:g}',
           '--outdir', a.outdir] + (['--live'] if a.live else [])
    if level is not None:
        cmd += ['--level', f'{level:g}']
    if pband is not None:
        cmd += ['--pband', f'{pband:g}']
    if a.gov_wdog is not None:
        cmd += ['--wdog', f'{a.gov_wdog:g}']
    with open(console, 'w') as fh:
        fh.write('# ' + ' '.join(cmd) + '\n'); fh.flush()
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        txt = []
        for line in p.stdout:
            sys.stdout.write(line); fh.write(line); txt.append(line)
        rc = p.wait()
    txt = ''.join(txt)
    if not a.live and 'dry: nothing written' in txt:
        return 'dry', [], rc
    m = re.search(r'stop: ([^;\n]*); last turn rates \[([^\]]*)\]', txt)
    if not m:
        return f'no stop line (rc {rc})', [], rc
    rates = [float(x) for x in m.group(2).split(',') if x.strip()]
    return m.group(1).strip(), rates, rc


def coast(a, secs):
    """Sleep secs, nothing written; True if a STOP file appeared (the coast still runs to the end)."""
    t_end = time.time() + secs
    asked = False
    while time.time() < t_end:
        time.sleep(min(1.0, max(0.0, t_end - time.time())))
        if not asked and stop_requested(a):
            asked = True
            print(f'  STOP file seen: finishing this coast ({t_end - time.time():.0f} s left), then the final brake')
    return asked


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--pairs', type=int, required=True, help='number of (+, -) pairs (about 24 min each)')
    p.add_argument('--coast', type=float, default=600.0, help='s of free coast after each spin-up (11-12: 600)')
    p.add_argument('--outdir', required=True)
    p.add_argument('--live', action='store_true', help='pass --live to brake_offsets (Molly\'s go)')
    p.add_argument('--ncc-min', type=float, default=0.70, help='tracker match stop for every brake_offsets run (11-12: '
                   '0.70; a lost dot reads ~0.5, ncc_elsewhere)')
    p.add_argument('--spin-fast', action='store_true', help='Phase D spin recipe (level 1600, tol 0.1, w-push-max 140, '
                   'stop-tol 0.05, --fast-handover); default: the 11-12 recipe above')
    p.add_argument('--first-dir', type=int, default=1, choices=(1, -1))
    p.add_argument('--min-free-gb', type=float, default=5.0)
    p.add_argument('--no-final-brake', action='store_true', help='end without the final brake')
    p.add_argument('--no-epics', action='store_true', help='skip read-only cagets (Mac tests)')
    p.add_argument('--brake-script', default=os.path.join(HERE, 'brake_offsets.py'), help=argparse.SUPPRESS)
    p.add_argument('--laser-pattern', default='', help='per-pair laser states, cycled, e.g. off,on,on,off (default: '
                   'laser untouched)')
    p.add_argument('--laser-on', type=float, default=1000.0, help='LASER_OFFSET for "on" (default 1000)')
    p.add_argument('--laser-off', type=float, default=0.0, help='LASER_OFFSET for "off" (default 0)')
    p.add_argument('--laser-settle', type=float, default=30.0, help='s to wait after a laser change (default 30)')
    p.add_argument('--order', choices=('fixed', 'alt', 'same'), default='fixed',
                   help='fixed: + - + - ... (default, as before); alt: + - - + + - - + ... (pairs alternate their order, '
                        'same direction across each pair boundary); same: every coast along --first-dir, no reversals '
                        '(with --gov-to: each step is the governor only, from the rate the last coast left; 2026-12-17)')
    p.add_argument('--plan', action='store_true', help='print the planned sequence and exit (no EPICS, no files)')
    p.add_argument('--spin-to', type=float, default=None,
                   help='override the spin-up target (Hz) in the spin recipe (default: the recipe value, 0.5); the final brake is unchanged')
    p.add_argument('--c-assumed', type=float, default=None,
                   help='pass --c-assumed S (s of delay beyond the intake wait) to every spin-up brake_offsets run '
                        '(default: brake_offsets\' own default, 0.030); the final brake is unchanged')
    p.add_argument('--level', type=float, default=None,
                   help='brake_offsets --level (counts) for every spin-up (default: the recipe value, 1600 for --spin-fast, 800 otherwise); the final brake is unchanged')
    p.add_argument('--c-assumed-by-motion', type=c_pair_str, default=None, metavar='POS,NEG',
                   help='pass --c-assumed-by-motion POS,NEG to every spin-up brake_offsets run: delay POS s while the fitted '
                        'rotor velocity is positive (angle increasing), NEG s while negative (e.g. 0.030,0.0); the final brake '
                        'is unchanged (2026-12-04 draft)')
    p.add_argument('--gov-to', type=float, default=None, help='Hz: governor to this rate after each spin-up (default: off)')
    p.add_argument('--gov-s', type=float, default=30.0, help='s of governor run up to --gov-to (default 30)')
    p.add_argument('--gov-lead', default='0.03,0.03', help='govern_feed --lead POS,NEG (default 0.03,0.03, G-c2)')
    p.add_argument('--gov-fmin', type=float, default=0.48, help='govern_feed --fmin for the run up (default 0.48)')
    p.add_argument('--gov-level', type=float, default=None,
                   help='govern_feed --level (counts at full push) for the run up (default: its own, 3200); the governor brake is unchanged')
    p.add_argument('--gov-pband', type=float, default=None,
                   help='govern_feed --pband (Hz, fraction of ftarget) for the run up (default: its own, 0.12); the governor brake is unchanged')
    p.add_argument('--gov-wdog', type=float, default=None,
                   help='govern_feed --wdog (s without an accepted sample before the block trips) for every governor run (default: its own, 0.5)')
    p.add_argument('--gov-pattern', default='', help='per-pair governor states, cycled like --laser-pattern, e.g. on,on,off,off '
                   '(needs --gov-to; default: every pair on). off = the no-governor recipe for that pair (2026-12-19)')
    p.add_argument('--gov-brake-to', type=float, default=0.45, help='Hz: governor brake target before a reversal (default 0.45)')
    p.add_argument('--gov-brake-lead', default=None, help='govern_feed --lead for the governor brake (default: --gov-lead)')
    p.add_argument('--gov-brake-s', type=float, default=30.0, help='s of governor braking (default 30)')
    p.add_argument('--gov-ncc-min', type=float, default=0.8, help='govern_feed --ncc-min (default 0.8, its own default)')
    p.add_argument('--gov-script', default=os.path.join(HERE, 'govern_feed.py'), help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.plan:
        pattern = [s.strip() for s in a.laser_pattern.split(',')] if a.laser_pattern else []
        print(f'coast_series plan: {a.pairs} pairs, order {a.order}, first dir {a.first_dir:+d}, coast {a.coast:g} s'
              + (f', laser pattern {",".join(pattern)}' if pattern else ''))
        gpat = gov_pattern_list(a)
        if gpat:
            print(f'  governor pattern per pair {",".join(gpat)} (cycled)')
        print_plan(plan_steps(a.pairs, a.first_dir, a.order), pattern, gpat, a)
        return 0
    signal.signal(signal.SIGTERM, _sigexit)
    signal.signal(signal.SIGHUP, _sigexit)
    os.makedirs(os.path.abspath(os.path.expanduser(a.outdir)), exist_ok=True)
    rd = Reader(not a.no_epics)
    a.outdir = os.path.abspath(os.path.expanduser(a.outdir))
    laser = Laser(a, rd)
    try:
        return series(a, rd, laser)
    finally:
        laser.restore()


def spin_recipe(a):
    """Spin-up brake_offsets args: SPIN_FAST or SPIN, with --spin-to / --c-assumed / --level pass-through (2026-12-03)."""
    r = list(SPIN_FAST if a.spin_fast else SPIN)
    if getattr(a, 'spin_to', None) is not None:
        r[r.index('--spin-to') + 1] = f'{a.spin_to:g}'
    if getattr(a, 'c_assumed', None) is not None:
        r += ['--c-assumed', f'{a.c_assumed:g}']
    if getattr(a, 'level', None) is not None:
        r[r.index('--level') + 1] = f'{a.level:g}'
    if getattr(a, 'c_assumed_by_motion', None) is not None:
        r += ['--c-assumed-by-motion', a.c_assumed_by_motion]
    return r


def c_pair_str(s):
    """--c-assumed-by-motion POS,NEG: two floats >= 0, passed through as the string given."""
    v = [float(x) for x in s.split(',')]
    if len(v) != 2 or min(v) < 0.0:
        raise argparse.ArgumentTypeError(f'expected POS,NEG seconds >= 0, got {s!r}')
    return s


def series(a, rd, laser):
    n_steps = 2 * a.pairs
    print('=' * 72)
    print(f'  coast_series: {a.pairs} pairs ({n_steps} spin-ups + {a.coast:g} s coasts, ~{a.pairs * 24 / 60:.1f} h), '
          f'first dir {a.first_dir:+d}; ncc-min {a.ncc_min:g}; {"LIVE" if a.live else "DRY (brake_offsets without --live)"}')
    print('  spin: ' + ' '.join(spin_recipe(a)))
    if a.gov_to:
        lp = ''.join(f', {k} {v:g}' for k, v in (('level', a.gov_level), ('pband', a.gov_pband), ('wdog', a.gov_wdog)) if v is not None)
        print(f'  governor: to {a.gov_to:g} Hz in {a.gov_s:g} s (lead {a.gov_lead}, fmin {a.gov_fmin:g}{lp}); before reversals '
              f'and the final brake: brake to {a.gov_brake_to:g} Hz in {a.gov_brake_s:g} s (lead {a.gov_brake_lead or a.gov_lead})')
    print(f'  outdir {a.outdir}; free {free_gb(a.outdir):.1f} GB; touch {os.path.join(a.outdir, "STOP")} to end early')
    if laser.pattern:
        print(f'  laser pattern per pair {",".join(laser.pattern)} (cycled); on {a.laser_on:g} / off {a.laser_off:g}; '
              f'settle {a.laser_settle:g} s; start value {laser.start} (restored on exit)')
    gpat = gov_pattern_list(a)
    if gpat:
        print(f'  governor pattern per pair {",".join(gpat)} (cycled); off = no governor for that pair')
    steps = plan_steps(a.pairs, a.first_dir, a.order)
    if a.order != 'fixed' or gpat:
        if a.order != 'fixed':
            print(f'  order {a.order}: pairs alternate + - / - +; same direction across pair boundaries')
        print_plan(steps, laser.pattern, gpat, a)
    print('=' * 72)
    st0 = rd.state()
    if not offsets_zero(st0):
        print('! refusing: an OFFSET is nonzero before the series: ' + fmt_state(st0)); return 1
    sfile = os.path.join(a.outdir, 'series.csv')
    new = not os.path.exists(sfile)
    sf = open(sfile, 'a', buffering=1)
    if new:
        sf.write('name,dir,spin_start_host,field_off_host,coast_end_host,fe_gps_field_off,stop_reason,last_turns_hz,'
                 'on_target,free_gb,pair,pos,order,spinup_type,spinup_s,gov\n')
    end_why = 'pairs done'
    last_dir = a.first_dir
    last_gov = gov_state(a, gpat, 1)
    n_short = 0                                   # consecutive steps where the governor fell short of --gov-to
    for s in steps:
        i, name, d, pair = s['i'], s['name'], s['dir'], s['pair']
        gov = gov_state(a, gpat, pair)                # 'on': governor pair; 'off': no-governor recipe; '-': no --gov-to
        use_gov = gov == 'on'
        extra = f'{pair},{s["pos"]},{s["order"]},{s["spin_type"]}'
        if stop_requested(a):
            end_why = 'STOP file'; break
        if free_gb(a.outdir) < a.min_free_gb:
            end_why = f'free disk below {a.min_free_gb:g} GB'; break
        print(f'\n--- {name}: spin-up dir {d:+d}  ({time.strftime("%H:%M:%S")}, step {i}/{n_steps}'
              f'{"" if a.order == "fixed" else ", pair %d pos %d %s" % (pair, s["pos"], s["spin_type"])}'
              f'{"" if gov == "-" else ", gov " + gov}) ---', flush=True)
        if s['pos'] == 1:
            laser.set_for_pair(pair)
        t_start = time.time()
        gov_txt, reason, turns, ok, need_spin = '', '', '', True, True
        if use_gov and s['spin_type'] == 'reversal':      # brake the current rotation first
            r, rates, rc = run_gov(a, last_dir, a.gov_brake_to, min(0.40, a.gov_brake_to - 0.02), a.gov_brake_s,
                                   os.path.join(a.outdir, f'console_{name}_govbrake.txt'), lead=a.gov_brake_lead)
            gov_txt += f'brake {r} {rates[-1:]}; '
            if r not in ('duration', 'dry') or not outputs_off(settled_state(rd)):
                reason, ok = f'governor brake: {r}', False
        if ok and use_gov and s['spin_type'] == 'same':   # already turning this way: governor only
            r, rates, rc = run_gov(a, d, a.gov_to, a.gov_fmin, a.gov_s, os.path.join(a.outdir, f'console_{name}_gov.txt'),
                                   level=a.gov_level, pband=a.gov_pband)
            gov_txt += f'up {r} {rates[-1:]}; '
            if r not in ('duration', 'dry'):
                reason, ok = f'governor: {r}', False
            elif r == 'dry' or (rates and rates[-1] > 0.9 * a.gov_to):
                reason, need_spin = 'same direction: governor only', False
            else:
                print(f'  governor did not reach {a.gov_to:g} Hz ({rates[-1:]}): brake_offsets spin-up, then the governor again')
        if ok and need_spin:
            reason, turns, rc = run_brake(a, spin_recipe(a) + ['--ncc-min', f'{a.ncc_min:g}', '--dir', str(d)], os.path.join(a.outdir, f'console_{name}.txt'))
            ok = reason.startswith('on target') or reason in ('duration', 'dry')
            if ok and use_gov:
                r, rates, rc = run_gov(a, d, a.gov_to, a.gov_fmin, a.gov_s, os.path.join(a.outdir, f'console_{name}_gov.txt'),
                                   level=a.gov_level, pband=a.gov_pband)
                gov_txt += f'up {r} {rates[-1:]}; '
                if r not in ('duration', 'dry'):
                    reason, ok = f'governor: {r}', False
                elif r != 'dry' and not (rates and rates[-1] > 0.9 * a.gov_to):
                    reason = f'governor short of {a.gov_to:g} Hz'          # coast anyway, logged as not on target
        t_off = time.time()
        g_off = rd.gps()
        st = settled_state(rd)
        on_target = reason.startswith('on target') or reason.startswith('same direction')
        ok = ok and (on_target or reason in ('duration', 'dry') or reason.startswith('governor short'))
        if gov_txt:
            print(f'  governor: {gov_txt}')
            reason = reason + ' | gov ' + gov_txt.strip()
        if not outputs_off(st):
            reason, ok = reason + ' + OUTPUT BIT STILL ON: ' + fmt_state(st), False
        n_short = n_short + 1 if reason.startswith('governor short') else 0
        if n_short >= 2:
            reason, ok = reason + ' + GOVERNOR SHORT TWICE IN A ROW', False
        if not offsets_zero(st):
            reason, ok = reason + ' + OFFSET NONZERO AFTER RUN: ' + fmt_state(st), False
        last_dir = d
        last_gov = gov
        if not ok:
            sf.write(f'{name},{d},{t_start:.3f},{t_off:.3f},,{g_off},"{reason}","{turns}",0,{free_gb(a.outdir):.1f},'
                     f'{extra},{t_off - t_start:.1f},{gov}\n')
            print(f'\n! SERIES STOPPED at {name}: {reason}. No more runs and no final brake; the rotor coasts free.')
            print('  End state ' + fmt_state(st))
            return 2
        cf = open(os.path.join(a.outdir, f'coast_{name}.txt'), 'w')
        cf.write(f'field_off_host {t_off:.9f}\nfe_gps_field_off {g_off}\ndir {d}\nstop {reason}\n'
                 f'end_state {fmt_state(st)}\n' + (f'laser {laser.state}\n' if laser.pattern else '')
                 + f'pair {pair}\npos {s["pos"]}\norder {s["order"]}\nspinup_type {s["spin_type"]}\n'
                 f'spinup_s {t_off - t_start:.1f}\ngov {gov}\n'); cf.flush()
        laser.log(pair, f'coast_start {name}', laser.state, None)
        print(f'  {name}: {"on target" if on_target else reason}; coasting {a.coast:g} s (nothing written)', flush=True)
        asked = coast(a, a.coast)
        t_end = time.time()
        cf.write(f'coast_end_host {t_end:.9f}\nfe_gps_coast_end {rd.gps()}\n'); cf.close()
        laser.log(pair, f'coast_end {name}', laser.state, None)
        sf.write(f'{name},{d},{t_start:.3f},{t_off:.3f},{t_end:.3f},{g_off},"{reason}","{turns}",{int(on_target)},'
                 f'{free_gb(a.outdir):.1f},{extra},{t_off - t_start:.1f},{gov}\n')
        if asked:
            end_why = 'STOP file'; break
    print(f'\n--- series ends: {end_why} ({time.strftime("%H:%M:%S")}) ---')
    if a.no_final_brake:
        print('  no final brake (--no-final-brake): rotor left coasting'); return 0
    if last_gov == 'on':                          # governor brake only if the last pair used the governor
        r, rates, rc = run_gov(a, last_dir, a.gov_brake_to, min(0.40, a.gov_brake_to - 0.02), a.gov_brake_s,
                               os.path.join(a.outdir, 'console_final_govbrake.txt'), lead=a.gov_brake_lead)
        print(f'  final governor brake: {r} {rates[-1:]}')
        if r not in ('duration', 'dry') or not outputs_off(settled_state(rd)):
            print('! final governor brake did not end cleanly: no final brake; check the front end'); return 2
    reason, _, rc = run_brake(a, FINAL + ['--ncc-min', f'{a.ncc_min:g}', '--dir', str(last_dir)], os.path.join(a.outdir, 'console_final.txt'))
    st = rd.state()
    print(f'  final brake: {reason}; end state {fmt_state(st)}')
    if reason not in ('duration', 'dry') or not offsets_zero(st):
        print('! final brake did not end cleanly: check the front end')
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
