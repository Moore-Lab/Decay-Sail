#!/usr/bin/env python3
"""Remote on/off for the filament (R&S NGE102) and the UV LED (AFG-2225). DRY-RUN unless --live.

  python3 -m lab_utils.charge_source.cli status                 # dry: prints the queries
  python3 -m lab_utils.charge_source.cli status --live          # sends queries only (read-only)
  python3 -m lab_utils.charge_source.cli on  --source filament --current 0.2 --ceiling 0.65 --hold-s 10 --live
  python3 -m lab_utils.charge_source.cli on  --source uv --level 6.5 --hold-s 5 --live
  python3 -m lab_utils.charge_source.cli off --source filament --from-current 0.2 --live
  python3 -m lab_utils.charge_source.cli blocks --source filament --on-s 120 --off-s 120 --cycles 3 --baseline-s 60 --log out.csv --live

`on` always ends by ramping off (after --hold-s) unless --leave-on is given. Any error, Ctrl-C or SIGTERM
switches everything this run touched OFF. Run from the repo's lab_utils parent so the package imports.
"""
import argparse
import subprocess
import sys
import time

from . import afg2225 as afg
from . import nge102 as nge
from .plan import AFG, NGE, Params, plan_blocks, plan_off, plan_on, blocks_schedule
from .session import Aborted, Session
from .usbtmc import SerialLine, UsbTmc

NGE_DEV = '/dev/usbtmc2'
AFG_DEV = '/dev/ttyACM1'


def sources_of(name):
    return {'filament': ['filament'], 'uv': ['uv'], 'both': ['filament', 'uv']}[name]


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--live', action='store_true', help='actually talk to the instruments (default: dry-run)')
    ap.add_argument('--nge-dev', default=NGE_DEV)
    ap.add_argument('--afg-dev', default=AFG_DEV)
    sub = ap.add_subparsers(dest='cmd', required=True)

    def common(p, blocks=False):
        p.add_argument('--source', choices=['filament', 'uv', 'both'], required=True)
        p.add_argument('--heat-ch', type=int, default=2, help='NGE channel of the heater (default 2)')
        p.add_argument('--bias-ch', type=int, default=1, help='NGE channel of the bias (default 1)')
        p.add_argument('--current', type=float, default=0.2, help='heater current limit setpoint, A (max 2.05)')
        p.add_argument('--ceiling', type=float, default=0.65, help='heater voltage ceiling, V (max 0.78)')
        p.add_argument('--bias-v', type=float, default=0.0,
                       help='bias magnitude V (max 30); 0 = bias stays off. Sign is set by the wiring')
        p.add_argument('--bias-ma', type=float, default=10.0, help='bias current limit, mA (max 20)')
        p.add_argument('--ramp-s', type=float, default=20.0, help='filament ramp time (default 20 s)')
        p.add_argument('--level', type=float, default=6.5, help='UV LED DC level at the AFG, V (0..9.0)')

    sub.add_parser('status', help='read-only queries')
    p = sub.add_parser('on'); common(p)
    p.add_argument('--hold-s', type=float, default=None, help='stay on this long, then ramp off')
    p.add_argument('--leave-on', action='store_true', help='stay on after the command returns (explicit opt-in)')
    p = sub.add_parser('off'); common(p)
    p.add_argument('--from-current', type=float, default=None, help='current to ramp down from (default --current)')
    p = sub.add_parser('blocks'); common(p)
    p.add_argument('--on-s', type=float, required=True)
    p.add_argument('--off-s', type=float, required=True)
    p.add_argument('--cycles', type=int, required=True)
    p.add_argument('--baseline-s', type=float, default=0.0)
    p.add_argument('--start-at-fe-gps', type=float, default=None,
                   help='start at this front-end GPS (read live via caget Y1:DAQ-DC0_GPS); default now')
    p.add_argument('--log', default=None, help='CSV log path (default charge_source_<time>.csv)')
    return ap


def params_of(a):
    return Params(heat_ch=a.heat_ch, bias_ch=a.bias_ch, ceiling=a.ceiling, current=a.current,
                  bias_v=a.bias_v, bias_ma=a.bias_ma, ramp_s=a.ramp_s, uv_level=a.level)


CAGET_LAG_S = 3.0   # caget of Y1:DAQ-DC0_GPS lags the data by ~3 s (worker2, 2026-12-22)


def read_fe_gps():
    # -f3: fixed-point; the default format prints 1.48204e+09 and loses ~4000 s (worker2, 2026-12-22)
    out = subprocess.run(['caget', '-t', '-f3', 'Y1:DAQ-DC0_GPS'], capture_output=True, text=True, timeout=10)
    v = float(out.stdout.strip())
    if v < 1e9 or v != v:
        raise RuntimeError(f'implausible FE GPS from caget: {out.stdout.strip()!r}')
    return v + CAGET_LAG_S


def open_transports(a, sources):
    n = u = None
    if a.live:
        if 'filament' in sources:
            n = UsbTmc(a.nge_dev)
        if 'uv' in sources:
            u = SerialLine(a.afg_dev)
    return n, u


def cmd_status(a, out=print, nge_tr=None, afg_tr=None):
    out('status: read-only queries' + ('' if a.live else ' (dry-run: not sent; add --live)'))
    out('UNVERIFIED: INST:NSEL, OUTP:SEL/GEN spellings come from the NGE100 (not NGE100B) manual; AFG has no DC function, '
        'UV "DC" = 2 mVpp sine + offset; neither checked on the instruments.')
    s = Session(Params(), nge_tr, afg_tr, live=a.live, echo=out)
    rc = 0
    for dev, tr, qs in ((NGE, nge_tr, nge.STATUS_QUERIES), (AFG, afg_tr, afg.STATUS_QUERIES)):
        if a.live and tr is None:
            continue
        orig_ch = None
        try:
            for q in qs:
                r = s.ask(dev, q)
                if dev == NGE and q == 'INST:NSEL?' and a.live:
                    orig_ch = (r or '').strip()
            if dev == NGE:
                for ch in (1, 2):
                    if a.live:
                        tr.write(nge.sel(ch))       # channel select is not an output change
                    out(f'  channel {ch}:')
                    for q in nge.CHANNEL_QUERIES:
                        s.ask(NGE, q)
        except Exception as e:                      # a rejected/timed-out query must not skip the cleanup below
            out(f'  {dev}: query failed: {e}')
            rc = 1
        finally:
            # hand the instrument back as found: re-select the original channel, unlock the front panel
            # (worker2 review, 2026-12-22)
            if a.live and tr is not None:
                try:
                    if dev == NGE and orig_ch in ('1', '2'):
                        tr.write(nge.sel(int(orig_ch)))
                    tr.write('SYST:LOC')
                except Exception as e:
                    out(f'  {dev}: restore failed: {e}')
    return rc


def main(argv=None, nge_tr=None, afg_tr=None, out=print, clock=time.time, sleep=time.sleep, fe_gps=read_fe_gps):
    a = build_parser().parse_args(argv)
    if a.cmd == 'status':
        tn, tu = (nge_tr, afg_tr) if nge_tr or afg_tr else open_transports(a, ['filament', 'uv'])
        try:
            return cmd_status(a, out, tn, tu)
        finally:
            for t in (tn, tu):
                if t:
                    t.close()
    p = params_of(a)
    srcs = sources_of(a.source)
    try:
        if a.cmd == 'on':
            steps = plan_on(p, srcs)
        elif a.cmd == 'off':
            steps = plan_off(p, srcs, from_current=a.from_current)
        else:
            steps = plan_blocks(p, srcs, a.baseline_s, a.on_s, a.off_s, a.cycles)
    except nge.LimitError as e:
        out(f'REFUSED: {e}')
        return 2
    if a.cmd == 'on' and a.hold_s is None and not a.leave_on:
        out('REFUSED: on: give --hold-s N (then it ramps off) or --leave-on')
        return 2
    tn, tu = (nge_tr, afg_tr) if (nge_tr or afg_tr) else open_transports(a, srcs)
    s = Session(p, tn, tu, live=a.live, echo=out, clock=clock, sleep=sleep)
    out(f'{"LIVE" if a.live else "DRY-RUN"}: {a.cmd} {a.source}; {len(steps)} steps')
    if not a.live:
        for st in steps:
            out(f'[t={st.t:7.2f}s] {st.source}: {st.label}')
            for dev, c in st.cmds:
                out(f'    {dev} <- {c}')
        if a.cmd == 'blocks':
            out('planned transitions: ' + str(blocks_schedule(a.baseline_s, a.on_s, a.off_s, a.cycles)))
        if a.cmd == 'on' and a.hold_s is not None and not a.leave_on:
            out(f'  then hold {a.hold_s} s and ramp off ({len(plan_off(p, srcs))} steps, same ramp)')
        return 0
    rc = 0
    try:
        with s:
            if a.cmd == 'on':
                s.run(steps)
                if not a.leave_on:
                    if a.hold_s is None:
                        raise nge.LimitError('on: give --hold-s N (then it ramps off) or --leave-on')
                    s.sleep(a.hold_s)
                    s.run(plan_off(p, srcs, from_current=s.heater_i or None))
                else:
                    s.leave_on()
            elif a.cmd == 'off':
                s.run(steps)
            else:
                t0 = clock()
                if a.start_at_fe_gps is not None:
                    t0 = clock() + (a.start_at_fe_gps - fe_gps())
                    out(f'start at host time {t0:.2f} (in {t0 - clock():.1f} s)')
                s.open_log(a.log or time.strftime('charge_source_%Y%m%d_%H%M%S.csv'))
                end = a.baseline_s + a.cycles * (a.on_s + a.off_s)
                s.run(steps, t_start=t0, end_t=end)
    except nge.LimitError as e:
        out(f'REFUSED: {e}')
        rc = 2
    except Aborted as e:
        out(f'ABORTED ({e}); outputs switched off')
        rc = 130
    return rc


if __name__ == '__main__':
    sys.exit(main())
