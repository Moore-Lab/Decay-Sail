"""Rotor charge probe on the centre electrode (V1). DRAFT 2026-12-04, not run anywhere.

V1 = V_dc (V1_OFFSET) + v sin(2 pi f t) (front-end AWG on V1_EXC). The vertical force goes as (V1 - V_r)^2, so the
rotor's z response at f is proportional to (V_dc - V_r) * v. Step V_dc, lock in at f (ctr_lockin.py, later):
the zero crossing is V_r. With f = f_z / 2, the charge-free v^2 term lands on f_z.
T0 (analysis/t0_fz_20261204): f_z candidate ~33.5 Hz, already ringing at ~10 um, wandering ~0.1 Hz per minute. A fixed f on
the line changes gain and phase between steps whatever the charge; a fixed f well below it (e.g. 10-20 Hz) is stable but
has no resonant gain. Which one: Molly's call. On the line, start at tiny --amp (Q unknown).
Departs from CHARGE_BRIEF.md: AWG sine on V1_EXC (never yet run on V1), not an EPICS square wave; no monitor mode,
no selftest, shorter log.

Sweep (changes approved by Molly 2026-12-16; docs/STATUS.md): one stepped-sine sweep per V_dc in --vdc (default 1200 and 4000
counts, either side of the rough V_r guess, so the driven response should flip phase between them if V_r lies between), each
swept up then down (the line wanders ~0.1 Hz/min; up vs down shows how far). AC is silent for GAP s between V_dc blocks while
V_dc ramps. Every frequency segment goes into a schedule CSV (FE GPS) for ctr_lockin.py, which reads LES and V1_OUT_DQ back
from NDS, read-only. Defaults: 2 x 2 x 41 x 15 s, about 41 min. Rotor at rest if possible (whether to brake first: Molly).

  python3 ctr_probe.py kelvin --freq 33.5                    # dry run: prints the plan and every write
  python3 ctr_probe.py kelvin --freq 33.5 --live             # writes land in the front end, outputs stay off
  python3 ctr_probe.py kelvin --freq 33.5 --live --enable-outputs     # Molly's typed go only
  python3 ctr_probe.py sweep                                 # dry run: V_dc 1200 then 4000, each swept up then down
  python3 ctr_probe.py sweep --live --enable-outputs         # stepped sine, to find f_z and Q (Molly's typed go only)
  python3 ctr_probe.py steps --live --enable-outputs         # DC steps only, no AC (as v1_steps.py)
"""
import argparse
import math
import os
import sys
import signal
import threading
import time

import numpy as np

try:
    from epics import caget, caput
except ImportError:
    caget = caput = None

V1 = 'Y1:RDS-OUTS_V1'
CAP = 4800          # counts (~60 V) until Molly raises it
TRAMP = 2.0         # s, V_dc ramp between steps
OUT_DIR = '/home/controls/wt_charge_out'
AUTOSTOP = 6.0      # LES_PIT counts rms in the --band, 2 readings in a row, stops the run (12-16 no drive: median 0.9, max 4.5)
BAND = (33.0, 35.0) # Hz, default --band: the old (sail) rotor's z line. Set --band around the line of the rotor in the chamber
NOREAD_S = 60       # stop if LES could not be read for this long
GAP = TRAMP + 8     # s of silent AC between sweep blocks: V_dc ramp plus the ~3 s lag of the FE GPS PV
SCHED_COLS = 'block,vdc,direction,freq,fe_gps_start,duration'


TRIPPED = threading.Event()     # set by the LES watcher before it interrupts the run
TIMEDOUT = threading.Event()    # set by the wall-clock limit before it interrupts the run
EXIT_TRIP, EXIT_TIMEOUT, EXIT_SIGNAL = 3, 4, 130


def say(*args):
    """print that can never raise: a full disk or a closed stdout must not keep a teardown write from happening."""
    try:
        print(*args, flush=True)
    except Exception:
        pass


def interrupt_run():
    """stop the run from another thread with a real SIGINT: it reaches the main thread even inside time.sleep. main() has
    installed stop_signal for SIGINT, so this works even when the process inherited SIGINT ignored (nohup, '&', a script).
    During the teardown SIGINT is ignored, so a late call cannot cut the teardown short."""
    os.kill(os.getpid(), signal.SIGINT)


def install_signals():
    """SIGINT, SIGTERM and SIGHUP all raise KeyboardInterrupt in the main thread. SIGINT is set explicitly: a process
    started in the background inherits it IGNORED, and Python then installs no handler, so the auto-stop did nothing."""
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, stop_signal)


def with_timeout(fn, seconds):
    """run fn() in a thread; raise TimeoutError if it has not returned in time (nds2 calls have no timeout of their own)."""
    out = {}

    def run():
        try:
            out['v'] = fn()
        except BaseException as err:
            out['e'] = err
    t = threading.Thread(target=run, daemon=True)
    t.start(); t.join(seconds)
    if t.is_alive():
        raise TimeoutError(f'no answer in {seconds:g} s')
    if 'e' in out:
        raise out['e']
    return out['v']


def put(pv, value, live):
    say(f'  {"" if live else "[dry] "}{pv} <- {value:g}')
    if live:
        caput(pv, value, wait=True, timeout=3.0)


def fe_gps():
    return float(caget('Y1:DAQ-DC0_GPS'))


def sweep_freqs(a):
    n = int(round((a.f2 - a.f1) / a.df)) + 1
    return [a.f1 + k * a.df for k in range(n)]


def sweep_schedule(a):
    """sweep segments, times relative to the AC start: dicts block, vdc, direction, freq, t_rel, duration."""
    up = sweep_freqs(a)
    legs = [('up', up)] + ([] if a.one_way else [('down', up[::-1])])
    legs = legs * a.repeats
    rows, t = [], 0.0
    if a.interleave:        # every frequency at each V_dc in turn, so timing and line drift cancel between V_dc
        for direction, fs in legs:
            for fk in fs:
                for b, vdc in enumerate(a.vdc):
                    rows.append(dict(block=b, vdc=vdc, direction=direction, freq=round(fk, 6), t_rel=t, duration=a.dwell))
                    t += a.dwell
        return rows
    for b, vdc in enumerate(a.vdc):
        if b:
            t += GAP
        for direction, fs in legs:
            for fk in fs:
                rows.append(dict(block=b, vdc=vdc, direction=direction, freq=round(fk, 6), t_rel=t, duration=a.dwell))
                t += a.dwell
    return rows


def make_plan(a):
    """list of (V_dc counts, ac on?, seconds)."""
    if a.mode == 'steps':
        plan = []
        for level in a.levels:
            plan += [(level, False, a.step_s), (0, False, a.step_s)]
        return plan
    if a.mode == 'sweep':
        sched = sweep_schedule(a)
        return [(vdc, True, sum(r['duration'] for r in sched if r['vdc'] == vdc) + (GAP if b and not a.interleave else 0))
                for b, vdc in enumerate(a.vdc)]
    return [(level, True, a.step_s) for level in a.levels]


def check_plan(a, plan):
    bad = []
    for vdc, ac, s in plan:
        v = a.amp if ac else 0
        if vdc - v < 0:
            bad.append(f'V_dc {vdc} - v {v} < 0: the amplifier only goes positive')
        if vdc + v > CAP:
            bad.append(f'V_dc {vdc} + v {v} > cap {CAP}')
    return bad


def preflight(a):
    bad = []
    for n in (1, 2, 3, 4):
        if caget(f'Y1:RDS-OUTS_V{n}_OFFSET') != 0:
            bad.append(f'V{n}_OFFSET not 0: something else is driving')
    if caget('Y1:RDS-OUTS_DRVON') != 0:
        bad.append('oscillator on (DRVON)')
    if int(caget(V1 + '_SW1R')) & 12 != 12:
        bad.append('V1_SW1R: input (4) and offset (8) bits not both on')
    if caget(V1 + '_LIMIT') != 12800:
        bad.append('V1_LIMIT not 12800')
    if caget(V1 + '_GAIN') != 1:
        bad.append('V1_GAIN not 1')
    if caget(V1 + '_SW2R') != 768:
        bad.append('V1_SW2R not 768 (at rest)')
    if caget('Y1:RDS-LES_PIT_GAIN') != 0 and int(caget('Y1:RDS-LES_PIT_SW2R')) & 1024:
        bad.append('LES_PIT feeds V1 and its output is on: switch it off')
    if abs(caget(V1 + '_EXCMON') or 0) > 1:
        bad.append('V1_EXCMON not 0: an excitation is already running')
    return bad


def log(f, event, live):
    try:
        g = fe_gps() if live else 0
    except Exception:
        g = float('nan')
    line = f'{time.time():.3f},{g:.3f},{event}'
    say(line)
    if f:
        try:
            f.write(line + '\n'); f.flush()
        except Exception:       # a full disk must not stop the teardown
            pass


def make_ac(a, live, seconds):
    """built-in AWG sine (or sweep) on V1_EXC, on a whole FE-clock second 15 s ahead (SIStr needs ~7 s; the GPS PV lags ~3 s).
    It stops by itself after `seconds`, so a killed script cannot leave AC playing."""
    start = math.ceil(fe_gps() + 15) if live else 0
    say(f'  AC on V1_EXC: {a.mode}, amp {a.amp}, start FE GPS {start}, {seconds:.0f} s')
    if not live:
        return None, start
    import awg
    if a.mode == 'sweep':      # stepped sine, one component per segment; ends by itself (a SweptSine would repeat)
        comps = [awg.Sine(V1 + '_EXC', ampl=a.amp, freq=r['freq'], phase=0, start=start + r['t_rel'],
                          duration=r['duration']) for r in sweep_schedule(a)]
        return awg.Excitation.compose(comps), start
    else:
        e = awg.Sine(V1 + '_EXC', ampl=a.amp, freq=a.freq, phase=0, start=start, duration=seconds)
    e.set_phase_in(ramp='linear', ramptime=1.0)
    return e, start


def wait_until(gps, live):
    while live and fe_gps() < gps:
        time.sleep(0.2)


def write_schedule(sf, rows):
    if sf:
        for r in rows:
            sf.write(','.join(str(r[c]) for c in SCHED_COLS.split(',')) + '\n')
        sf.flush()


def run_sweep(a, live, f, sf, st):
    """V_dc for block 0, arm the whole AC schedule, then step V_dc in each silent gap on the FE clock."""
    sched = sweep_schedule(a)
    put(V1 + '_OFFSET', a.vdc[0], live)
    log(f, f'vdc {a.vdc[0]:g}', live)
    time.sleep(TRAMP + 1 if live else 0)
    end = sched[-1]['t_rel'] + sched[-1]['duration']
    e, start = make_ac(a, live, end)
    st['e'] = e
    if e is not None:
        e.start(ramptime=0, wait=False)
    log(f, f'ac_armed start {start}', live)
    write_schedule(sf, [dict(r, fe_gps_start=start + r['t_rel']) for r in sched])
    if a.interleave:        # V_dc steps at each segment start (TRAMP ramp); take the real step times from V1_OUT_DQ
        vdc = a.vdc[0]
        for r in sched[1:]:
            if r['vdc'] != vdc:
                wait_until(start + r['t_rel'], live)
                put(V1 + '_OFFSET', r['vdc'], live)
                vdc = r['vdc']
                log(f, f'vdc {vdc:g}', live)
        wait_until(start + end + 1, live)
        return
    for b in range(1, len(a.vdc)):
        first = next(r for r in sched if r['block'] == b)
        wait_until(start + first['t_rel'] - GAP, live)
        put(V1 + '_OFFSET', a.vdc[b], live)
        log(f, f'vdc {a.vdc[b]:g}', live)
    wait_until(start + end + 1, live)


def band_rms(x, fs, lo, hi):
    w = np.hanning(len(x))
    X = np.fft.rfft((x - x.mean()) * w)
    f = np.fft.rfftfreq(len(x), 1 / fs)
    m = (f >= lo) & (f <= hi)
    return float(np.sqrt(2 * np.sum(abs(X[m]) ** 2) / (len(x) * np.sum(w ** 2))))


def watch(stopper, trip, limit, band):
    """every ~5 s: LES_PIT rms in band (Hz, lo hi) over the last 8 s from NDS. trip: stop the run if it is over limit twice
    in a row, or if LES cannot be read for NOREAD_S."""
    conn = None
    last_ok, over = time.time(), 0
    while not stopper.is_set():
        try:        # the connection is made (and remade) inside the try: NDS down at the start must not kill the watcher
            if conn is None:
                import nds2
                conn = with_timeout(lambda: nds2.connection('192.168.1.11', 8088), 20)
            g = int(fe_gps()) - 4
            b = with_timeout(lambda: conn.fetch(g - 8, g, ['Y1:RDS-LES_PIT_IN1_DQ']), 20)[0]
            r = band_rms(np.asarray(b.data, float), b.sample_rate, *band)
            if r != r:
                raise ValueError('NaN in LES_PIT')
            last_ok = time.time()
            over = over + 1 if r > limit else 0
            say(f'  watch: LES_PIT {band[0]:g}-{band[1]:g} Hz rms {r:.2f} counts (stop at {limit:g})')
        except Exception as err:
            say(f'  watch: LES read failed ({err})')
            conn = None
        if trip and (over >= 2 or time.time() - last_ok > NOREAD_S):
            say('!!! AUTOSTOP: ' + ('LES_PIT too large' if over >= 2 else f'no LES reading for {NOREAD_S} s') +
                  '. Stopping the run (same teardown as Ctrl-C).')
            TRIPPED.set()
            interrupt_run()
            return
        stopper.wait(5)


STOPPING = threading.Event()


def stop_signal(sig, frame):
    """the first stop signal raises KeyboardInterrupt in the main thread; later ones return silently, so a second signal
    cannot interrupt the teardown in the few instructions before it sets the signals to ignore."""
    if STOPPING.is_set():
        return
    STOPPING.set()
    raise KeyboardInterrupt


def safe(step):
    try:
        step()
    except BaseException as err:
        say(f'! teardown step failed: {err}')


def readback():
    off, sw2, exc = caget(V1 + '_OFFSET'), caget(V1 + '_SW2R'), caget(V1 + '_EXCMON')
    say(f'readback: V1_OFFSET {off}, SW2R {sw2}, EXCMON {exc}')
    if off != 0 or sw2 is None or int(sw2) & 1024 or exc is None or abs(exc) >= 1:
        say('!!! V1 NOT SAFE. By hand: caput Y1:RDS-OUTS_V1_SW2S 768, then caput Y1:RDS-OUTS_V1_OFFSET 0')


def stop_ac(e):
    """AC off first; True once V1_EXCMON has read 0 for 3 s. A hung stop is abandoned after 10 s."""
    if e is None:
        return True
    t = threading.Thread(target=lambda: e.stop(ramptime=1.0, wait=True), daemon=True)
    t.start(); t.join(10)
    quiet = None
    for _ in range(150):
        if abs(caget(V1 + '_EXCMON') or 0) < 1:
            quiet = quiet or time.time()
            if time.time() - quiet > 3:
                return True
        else:
            quiet = None
        time.sleep(0.1)
    say('! V1_EXCMON still not 0. V_dc left up (it must outlive the AC); output is switched off next. Run awg_reclaim.py, then V1_OFFSET 0 by hand.')
    return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['kelvin', 'sweep', 'steps', 'watch'])
    p.add_argument('--freq', type=float, help='kelvin: modulation frequency, Hz (f_z from T0)')
    p.add_argument('--amp', type=float, default=40,
                   help='AC amplitude v, counts (default 40, ~0.5 V): a safe start, not a working point (~5 nm '
                        'quasi-static at 40 V offset). On f_z the response is ~Q x larger and Q is unknown: step up slowly')
    p.add_argument('--levels', type=float, nargs='+', help='V_dc levels, counts')
    p.add_argument('--step-s', type=float, default=60)
    p.add_argument('--vdc', type=float, nargs='+', default=[1200, 4000],
                   help='sweep: V_dc per block, counts (default 1200 4000, either side of the V_r guess)')
    p.add_argument('--one-way', action='store_true', help='sweep: up only (default: up, then down)')
    p.add_argument('--interleave', action='store_true', help='sweep: alternate the --vdc levels at every frequency')
    p.add_argument('--repeats', type=int, default=1, help='sweep: repeat the up/down legs this many times')
    p.add_argument('--f1', type=float, default=32.5); p.add_argument('--f2', type=float, default=34.5)
    p.add_argument('--df', type=float, default=0.05); p.add_argument('--dwell', type=float, default=15,
                   help='sweep: s per frequency (default 32.5-34.5 Hz in 0.05 Hz steps, 15 s each: 10 min per leg)')
    p.add_argument('--live', action='store_true'); p.add_argument('--enable-outputs', action='store_true')
    p.add_argument('--autostop', type=float, default=AUTOSTOP, help='LES_PIT band rms that stops a live run (counts)')
    p.add_argument('--no-autostop', action='store_true', help='live run without the LES watcher')
    p.add_argument('--band', type=float, nargs=2, default=list(BAND), metavar=('F1', 'F2'),
                   help='Hz: the band the LES watcher integrates over (default 33 35); put it around the z line')
    a = p.parse_args()
    if not 0 < a.band[0] < a.band[1]:
        p.error('--band needs 0 < F1 < F2')
    if a.mode == 'watch':       # read-only: print the watcher's readings for --step-s s, change nothing
        stopper = threading.Event()
        threading.Thread(target=watch, args=(stopper, False, a.autostop, a.band), daemon=True).start()
        time.sleep(a.step_s); stopper.set()
        return
    if a.levels is None:
        a.levels = [1600, 3200, 4800] if a.mode == 'steps' else [400, 1200, 2400, 3600, 2400, 1200, 400]
    if a.mode == 'kelvin' and a.freq is None:
        p.error('kelvin needs --freq')

    plan = make_plan(a)
    say(f'{a.mode}: {len(plan)} steps, {sum(s for _, _, s in plan) / 60:.1f} min, peak {max(v + (a.amp if ac else 0) for v, ac, _ in plan):.0f} counts')
    for vdc, ac, s in plan:
        say(f'  V_dc {vdc:6.0f}  AC {"on " if ac else "off"}  {s:.0f} s')
    say(f'outputs {"ON: reaches the electrode" if a.enable_outputs else "OFF: nothing reaches the chamber"}')
    say('LES auto-stop: ' + ('OFF (--no-autostop)' if a.no_autostop else
          f'LES_PIT rms in {a.band[0]:g}-{a.band[1]:g} Hz over {a.autostop:g} counts, twice in a row') + ' (live runs only)')
    if a.mode == 'sweep':
        sched = sweep_schedule(a)
        say(f'sweep schedule: {len(sched)} segments, AC span {(sched[-1]["t_rel"] + a.dwell) / 60:.1f} min; '
              f'first {sched[0]}, last {sched[-1]}')
    bad = check_plan(a, plan) + (preflight(a) if a.live else [])
    if bad:
        say('refusing:\n  ' + '\n  '.join(bad)); return
    if a.live and input('Rotor where Molly wants it, nothing else driving? Type yes: ') != 'yes':
        return
    stopper = threading.Event()
    if a.live:
        install_signals()       # before the watcher starts, so its very first stop already has a handler
    if a.live and not a.no_autostop:
        threading.Thread(target=watch, args=(stopper, True, a.autostop, a.band), daemon=True).start()

    f = open(time.strftime(f'{OUT_DIR}/ctr_probe_{a.mode}_%Y%m%d_%H%M%S.csv'), 'w') if a.live else None
    if f:
        f.write(f'# {vars(a)}\nhost_time,fe_gps,event\n')
    sf = open(f.name.replace('.csv', '_schedule.csv'), 'w') if f and a.mode != 'steps' else None
    if sf:
        sf.write(f'# {vars(a)}\n{SCHED_COLS}\n')
    limit_timer = None
    if a.live:
        import awg      # fail here, before anything is switched on
        # wall-clock limit: if the FE clock PV freezes, wait_until() would spin for ever with V1 up
        if a.mode == 'sweep':
            sch = sweep_schedule(a)
            expect = sch[-1]['t_rel'] + sch[-1]['duration'] + len(a.vdc) * (TRAMP + 1) + 20
        else:
            expect = sum(s + TRAMP + 1 for _, _, s in plan) + 20
        def too_long():
            say(f'!!! TIMEOUT: the run has lasted {expect + 120:.0f} s (expected {expect:.0f} s). Stopping (same teardown as Ctrl-C).')
            TIMEDOUT.set()
            interrupt_run()
        limit_timer = threading.Timer(expect + 120, too_long)
        limit_timer.daemon = True
        limit_timer.start()
    tramp0 = caget(V1 + '_TRAMP') if a.live else 1.0
    e, ac_ok, ac_started = None, True, False
    st = {'e': None}
    code = 0
    try:
        put(V1 + '_TRAMP', TRAMP, a.live)
        time.sleep(1 if a.live else 0)
        if a.enable_outputs:
            put(V1 + '_SW2S', (int(caget(V1 + '_SW2R')) if a.live else 768) | 1024, a.live)    # output bit only
            log(f, 'output_on', a.live)
        if a.mode == 'sweep':
            try:
                run_sweep(a, a.live, f, sf, st)
            finally:
                e = st['e']
            plan = []
        for i, (vdc, ac, s) in enumerate(plan):
            put(V1 + '_OFFSET', vdc, a.live)
            log(f, f'vdc {vdc:g}', a.live)
            time.sleep(TRAMP + 1 if a.live else 0)
            if ac and not ac_started:
                seconds = sum(s_ for _, ac_, s_ in plan[i:] if ac_) + len(plan[i:]) * (TRAMP + 1) + 60
                e, start = make_ac(a, a.live, seconds)
                ac_started = True
                if e is not None:
                    e.start(ramptime=0, wait=False)     # e is already held here, so Ctrl-C from now on stops it
                log(f, f'ac_armed start {start}', a.live)
                wait_until(start + 1, a.live)
            t0 = fe_gps() if a.live else 0
            time.sleep(s if a.live else 0)
            if ac and a.live:
                write_schedule(sf, [dict(block=i, vdc=vdc, direction='step', freq=a.freq, fe_gps_start=t0,
                                         duration=round(fe_gps() - t0, 3))])
    except KeyboardInterrupt:
        code = EXIT_TRIP if TRIPPED.is_set() else EXIT_TIMEOUT if TIMEDOUT.is_set() else EXIT_SIGNAL
        say('stopped early: ' + ('LES auto-stop' if TRIPPED.is_set() else 'wall-clock limit' if TIMEDOUT.is_set()
                                 else 'signal or Ctrl-C') + f' (exit code {code}); teardown follows')
    finally:
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            signal.signal(sig, signal.SIG_IGN)      # nothing may cut the teardown short
        stopper.set()
        if limit_timer is not None:
            limit_timer.cancel()
        if e is not None:
            try:
                ac_ok = stop_ac(e)
            except BaseException as err:
                say(f'! stop_ac failed: {err}')
                ac_ok = False
            safe(lambda: log(f, 'ac_off' if ac_ok else 'ac_stop_failed', a.live))
        if ac_ok:
            safe(lambda: put(V1 + '_OFFSET', 0, a.live))
            time.sleep(TRAMP + 1 if a.live else 0)
            safe(lambda: log(f, 'vdc 0', a.live))
        if a.enable_outputs:
            safe(lambda: put(V1 + '_SW2S', (int(caget(V1 + '_SW2R')) if a.live else 1792) & ~1024, a.live))
            safe(lambda: log(f, 'output_off', a.live))
        if tramp0 is not None:
            safe(lambda: put(V1 + '_TRAMP', tramp0, a.live))
        if a.live:
            time.sleep(1)       # SW2R lags the SW2S write (12-16: read 1792 right after writing 768)
            safe(readback)
        for h in (f, sf):
            if h:
                safe(h.close)
    if code:
        sys.exit(code)


if __name__ == '__main__':
    main()
