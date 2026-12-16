"""Rotor charge probe on the centre electrode (V1). DRAFT 2026-12-04, not run anywhere.

V1 = V_dc (V1_OFFSET) + v sin(2 pi f t) (front-end AWG on V1_EXC). The vertical force goes as (V1 - V_r)^2, so the
rotor's z response at f is proportional to (V_dc - V_r) * v. Step V_dc, lock in at f (ctr_lockin.py, later):
the zero crossing is V_r. With f = f_z / 2, the charge-free v^2 term lands on f_z.
T0 (analysis/t0_fz_20261204): f_z candidate ~33.5 Hz, already ringing at ~10 um, wandering ~0.1 Hz per minute. A fixed f on
the line changes gain and phase between steps whatever the charge; a fixed f well below it (e.g. 10-20 Hz) is stable but
has no resonant gain. Which one: Molly's call. On the line, start at tiny --amp (Q unknown).
Departs from CHARGE_BRIEF.md: AWG sine on V1_EXC (never yet run on V1), not an EPICS square wave; no monitor mode,
no selftest, shorter log.

  python3 ctr_probe.py kelvin --freq 33.5                    # dry run: prints the plan and every write
  python3 ctr_probe.py kelvin --freq 33.5 --live             # writes land in the front end, outputs stay off
  python3 ctr_probe.py kelvin --freq 33.5 --live --enable-outputs     # Molly's typed go only
  python3 ctr_probe.py sweep --live --enable-outputs         # swept sine, to find f_z if T0 did not
  python3 ctr_probe.py steps --live --enable-outputs         # DC steps only, no AC (as v1_steps.py)
"""
import argparse
import math
import threading
import time

try:
    from epics import caget, caput
except ImportError:
    caget = caput = None

V1 = 'Y1:RDS-OUTS_V1'
CAP = 4800          # counts (~60 V) until Molly raises it
TRAMP = 2.0         # s, V_dc ramp between steps
OUT_DIR = '/home/controls/wt_charge_out'


def put(pv, value, live):
    print(f'  {"" if live else "[dry] "}{pv} <- {value:g}')
    if live:
        caput(pv, value, wait=True, timeout=3.0)


def fe_gps():
    return float(caget('Y1:DAQ-DC0_GPS'))


def sweep_freqs(a):
    n = int(round((a.f2 - a.f1) / a.df)) + 1
    return [a.f1 + k * a.df for k in range(n)]


def make_plan(a):
    """list of (V_dc counts, ac on?, seconds)."""
    if a.mode == 'steps':
        plan = []
        for level in a.levels:
            plan += [(level, False, a.step_s), (0, False, a.step_s)]
        return plan
    if a.mode == 'sweep':
        return [(a.vdc, True, len(sweep_freqs(a)) * a.dwell)]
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
    line = f'{time.time():.3f},{fe_gps() if live else 0:.3f},{event}'
    print(line)
    if f:
        f.write(line + '\n'); f.flush()


def make_ac(a, live, seconds):
    """built-in AWG sine (or sweep) on V1_EXC, on a whole FE-clock second 15 s ahead (SIStr needs ~7 s; the GPS PV lags ~3 s).
    It stops by itself after `seconds`, so a killed script cannot leave AC playing."""
    start = math.ceil(fe_gps() + 15) if live else 0
    print(f'  AC on V1_EXC: {a.mode}, amp {a.amp}, start FE GPS {start}, {seconds:.0f} s')
    if not live:
        return None, start
    import awg
    if a.mode == 'sweep':      # stepped sine, a.dwell s per frequency; ends by itself (a SweptSine would repeat)
        comps = [awg.Sine(V1 + '_EXC', ampl=a.amp, freq=fk, phase=0, start=start + k * a.dwell, duration=a.dwell)
                 for k, fk in enumerate(sweep_freqs(a))]
        return awg.Excitation.compose(comps), start
    else:
        e = awg.Sine(V1 + '_EXC', ampl=a.amp, freq=a.freq, phase=0, start=start, duration=seconds)
    e.set_phase_in(ramp='linear', ramptime=1.0)
    return e, start


def wait_until(gps, live):
    while live and fe_gps() < gps:
        time.sleep(0.2)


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
    print('! V1_EXCMON still not 0. V_dc left up (it must outlive the AC). Run awg_reclaim.py, then V1_OFFSET 0 by hand.')
    return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['kelvin', 'sweep', 'steps'])
    p.add_argument('--freq', type=float, help='kelvin: modulation frequency, Hz (f_z from T0)')
    p.add_argument('--amp', type=float, default=40,
                   help='AC amplitude v, counts (default 40, ~0.5 V): a safe start, not a working point (~5 nm '
                        'quasi-static at 40 V offset). On f_z the response is ~Q x larger and Q is unknown: step up slowly')
    p.add_argument('--levels', type=float, nargs='+', help='V_dc levels, counts')
    p.add_argument('--step-s', type=float, default=60)
    p.add_argument('--vdc', type=float, default=2400, help='sweep: V_dc, counts')
    p.add_argument('--f1', type=float, default=32.5); p.add_argument('--f2', type=float, default=34.5)
    p.add_argument('--df', type=float, default=0.05); p.add_argument('--dwell', type=float, default=15,
                   help='sweep: s per frequency (default 32.5-34.5 Hz in 0.05 Hz steps, 15 s each: 10 min)')
    p.add_argument('--live', action='store_true'); p.add_argument('--enable-outputs', action='store_true')
    a = p.parse_args()
    if a.levels is None:
        a.levels = [1600, 3200, 4800] if a.mode == 'steps' else [400, 1200, 2400, 3600, 2400, 1200, 400]
    if a.mode == 'kelvin' and a.freq is None:
        p.error('kelvin needs --freq')

    plan = make_plan(a)
    print(f'{a.mode}: {len(plan)} steps, {sum(s for _, _, s in plan) / 60:.1f} min, peak {max(v + (a.amp if ac else 0) for v, ac, _ in plan):.0f} counts')
    for vdc, ac, s in plan:
        print(f'  V_dc {vdc:6.0f}  AC {"on " if ac else "off"}  {s:.0f} s')
    print(f'outputs {"ON: reaches the electrode" if a.enable_outputs else "OFF: nothing reaches the chamber"}')
    bad = check_plan(a, plan) + (preflight(a) if a.live else [])
    if bad:
        print('refusing:\n  ' + '\n  '.join(bad)); return
    if a.live and input('Rotor where Molly wants it, nothing else driving? Type yes: ') != 'yes':
        return

    f = open(time.strftime(f'{OUT_DIR}/ctr_probe_{a.mode}_%Y%m%d_%H%M%S.csv'), 'w') if a.live else None
    if f:
        f.write(f'# {vars(a)}\nhost_time,fe_gps,event\n')
    tramp0 = caget(V1 + '_TRAMP') if a.live else 1.0
    e, ac_ok, ac_started = None, True, False
    try:
        put(V1 + '_TRAMP', TRAMP, a.live)
        time.sleep(1 if a.live else 0)
        if a.enable_outputs:
            put(V1 + '_SW2S', (int(caget(V1 + '_SW2R')) if a.live else 768) | 1024, a.live)    # output bit only
            log(f, 'output_on', a.live)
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
            time.sleep(s if a.live else 0)
    finally:
        if e is not None:
            ac_ok = stop_ac(e)
            log(f, 'ac_off' if ac_ok else 'ac_stop_failed', a.live)
        if ac_ok:
            put(V1 + '_OFFSET', 0, a.live)
            time.sleep(TRAMP + 1 if a.live else 0)
            log(f, 'vdc 0', a.live)
            if a.enable_outputs:
                put(V1 + '_SW2S', (int(caget(V1 + '_SW2R')) if a.live else 1792) & ~1024, a.live)
                log(f, 'output_off', a.live)
            put(V1 + '_TRAMP', tramp0, a.live)
        if f:
            f.close()


if __name__ == '__main__':
    main()
