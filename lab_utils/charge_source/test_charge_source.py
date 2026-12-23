import csv
import os
import signal
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from lab_utils.charge_source import cli, nge102 as nge, afg2225 as afg  # noqa: E402
from lab_utils.charge_source.plan import AFG, NGE, Params, blocks_schedule, plan_blocks, plan_off, plan_on  # noqa: E402
from lab_utils.charge_source.session import Aborted, Session  # noqa: E402
from lab_utils.charge_source.usbtmc import FakeTransport  # noqa: E402


class Clock:
    def __init__(self):
        self.t = 1000.0
    def now(self):
        return self.t
    def sleep(self, d):
        self.t += d


def cmds(steps):
    return [c for s in steps for _, c in s.cmds]


def run_cli(argv, nge_tr=None, afg_tr=None, clk=None):
    clk = clk or Clock()
    lines = []
    rc = cli.main(argv, nge_tr=nge_tr, afg_tr=afg_tr, out=lines.append, clock=clk.now, sleep=clk.sleep)
    return rc, lines


def uv_answers():
    return {'OUTP2:LOAD?': 'INF', 'SOUR2:AMPL?': '+2.0000E-03', 'SOUR2:DCO?': '+6.5000E+00'}


# ---- ramp shape ----------------------------------------------------------
def test_ramp_up_shape_ceiling_first():
    p = Params(ceiling=0.65, current=0.2, ramp_s=20)
    steps = plan_on(p, ['filament'])
    c = cmds(steps)
    # bias channel deselected before the master goes on, then heater ceiling first
    assert c[:7] == ['INST:NSEL 1', 'OUTP:SEL OFF', 'INST:NSEL 2', 'VOLT 0.650', 'CURR 0.020', 'OUTP:SEL ON', 'OUTP:GEN ON']
    curr = [float(x.split()[1]) for x in c if x.startswith('CURR')]
    assert len(curr) >= 10 and curr[-1] == pytest.approx(0.2)
    assert all(b > a for a, b in zip(curr, curr[1:]))
    assert steps[-1].t == pytest.approx(20.0) and steps[-1].state == 'ON'
    assert 'OUTP:SEL ON' not in c[7:]      # enabled exactly once


def test_ramp_down_ends_with_output_off():
    steps = plan_off(Params(current=0.2, ramp_s=20), ['filament'])
    c = cmds(steps)
    curr = [float(x.split()[1]) for x in c if x.startswith('CURR')]
    assert all(b < a for a, b in zip(curr, curr[1:])) and curr[0] < 0.2
    assert c[-1] == 'OUTP:SEL OFF' and steps[-1].t == pytest.approx(20.0)


def test_bias_after_heater_and_off_first():
    p = Params(bias_v=-10, bias_ma=10)
    on = plan_on(p, ['filament'])
    assert cmds(on)[-4:] == ['CURR 0.010', 'VOLT 10.000', 'OUTP:SEL ON', 'OUTP:GEN ON'] or 'VOLT 10.000' in cmds(on)
    assert on[-1].source == 'bias' and on[-1].t == pytest.approx(p.ramp_s)
    off = plan_off(p, ['filament'])
    assert off[0].source == 'bias' and cmds(off)[1] == 'OUTP:SEL OFF'


def test_afg_never_enabled_before_prepare():
    c = cmds(plan_on(Params(uv_level=6.5), ['uv']))
    assert c[0] == 'OUTP2 OFF' and c[1] == 'OUTP2:LOAD INF'
    assert c.index('OUTP2 ON') > c.index('SOUR2:DCO 6.500')
    assert not any('APPL' in x for x in c)     # APPLy would switch the output on


# ---- limits --------------------------------------------------------------
@pytest.mark.parametrize('kw', [dict(current=2.6), dict(ceiling=2.6), dict(current=0), dict(ceiling=0),
                                dict(bias_v=31, bias_ma=10), dict(bias_v=10, bias_ma=21), dict(bias_v=10, bias_ma=0),
                                dict(uv_level=9.01), dict(uv_level=-0.5), dict(uv_level=0.0), dict(heat_ch=1, bias_v=5)])
def test_limits_refused(kw):
    srcs = ['uv'] if 'uv_level' in kw else ['filament']
    with pytest.raises(nge.LimitError):
        plan_on(Params(**kw), srcs)


def test_limits_edges_accepted():
    plan_on(Params(current=nge.I_HEAT_MAX, ceiling=nge.V_CEIL_MAX, bias_v=30, bias_ma=20), ['filament'])
    plan_on(Params(uv_level=8.99), ['uv'])


def test_cli_refuses_and_sends_nothing():
    n = FakeTransport()
    rc, lines = run_cli(['--live', 'on', '--source', 'filament', '--current', '3', '--hold-s', '1'], nge_tr=n)
    assert rc == 2 and n.log == [] and any('REFUSED' in x for x in lines)


def test_uv_verify_refuses_bad_readback():
    a = FakeTransport({'OUTP2:LOAD?': 'DEF', 'SOUR2:AMPL?': '0.002', 'SOUR2:DCO?': '6.5'})
    rc, _ = run_cli(['--live', 'on', '--source', 'uv', '--level', '6.5', '--hold-s', '1'], afg_tr=a)
    assert rc == 2 and 'OUTP2 ON' not in a.log and a.log[-2:] == ['OUTP2 OFF', 'SYST:LOC']


# ---- dry run -------------------------------------------------------------
def test_dry_run_sends_nothing_and_prints_plan():
    n, a = FakeTransport(), FakeTransport()
    rc, lines = run_cli(['on', '--source', 'both', '--hold-s', '5'], nge_tr=n, afg_tr=a)
    txt = '\n'.join(lines)
    assert rc == 0 and n.log == [] and a.log == []
    assert 'DRY-RUN' in txt and 'VOLT 0.650' in txt and 'OUTP2 ON' in txt


def test_status_dry_and_live_read_only():
    n = FakeTransport(); a = FakeTransport()
    rc, _ = run_cli(['status'], nge_tr=n, afg_tr=a)
    assert n.log == [] and a.log == []
    rc, _ = run_cli(['--live', 'status'], nge_tr=n, afg_tr=a)
    writes = n.log + a.log
    assert all(w.endswith('?') or w.startswith('INST:NSEL ') or w == 'SYST:LOC' for w in writes) and writes
    assert 'SYST:LOC' in writes


# ---- live sequences and cleanup -----------------------------------------
def test_on_hold_off_live():
    n = FakeTransport(); clk = Clock()
    rc, _ = run_cli(['--live', 'on', '--source', 'filament', '--current', '0.2', '--hold-s', '10'], nge_tr=n, clk=clk)
    assert rc == 0
    assert n.log[-3:] == ['OUTP:SEL OFF', 'OUTP:GEN OFF', 'SYST:LOC'] or n.log[-1] == 'SYST:LOC'
    assert n.log.count('OUTP:SEL ON') == 1 and 'OUTP:SEL OFF' in n.log
    assert clk.t - 1000.0 >= 20 + 10 + 20 - 1


def test_leave_on_keeps_output():
    n = FakeTransport()
    rc, _ = run_cli(['--live', 'on', '--source', 'filament', '--leave-on'], nge_tr=n)
    assert rc == 0 and 'OUTP:SEL OFF' not in n.log[2:] and n.log[-1] == 'SYST:LOC'


def test_on_without_hold_refused():
    n = FakeTransport()
    rc, _ = run_cli(['--live', 'on', '--source', 'filament'], nge_tr=n)
    assert rc == 2 and n.log == []


def test_cleanup_on_exception_mid_ramp():
    n = FakeTransport(fail_on='CURR 0.100')
    p = Params(current=0.2)
    s = Session(p, n, None, live=True, echo=lambda *_: None, clock=Clock().now, sleep=Clock().sleep)
    with pytest.raises(IOError):
        with s:
            s.run(plan_on(p, ['filament']))
    # heater was touched, so it is ramped down and switched off; master off; local
    assert 'OUTP:SEL OFF' in n.log and 'OUTP:GEN OFF' in n.log and n.log[-1] == 'SYST:LOC'
    assert n.log.index('OUTP:SEL OFF', 2) > n.log.index('OUTP:SEL ON')


def test_cleanup_fast_rampdown_under_3s_and_bias_first():
    n = FakeTransport(); clk = Clock()
    p = Params(current=0.2, bias_v=10)
    s = Session(p, n, None, live=True, echo=lambda *_: None, clock=clk.now, sleep=clk.sleep)
    with pytest.raises(RuntimeError):
        with s:
            s.run(plan_on(p, ['filament']))
            t = clk.t
            raise RuntimeError('boom')
    assert clk.t - t <= 3.0
    off_idx = [i for i, c in enumerate(n.log) if c == 'OUTP:SEL OFF' and i > 1]   # skip the pre-enable deselect
    assert len(off_idx) == 2 and n.log[off_idx[0] - 1] == 'INST:NSEL 1'    # bias (CH1) off first


def test_cleanup_sigterm():
    n = FakeTransport(); clk = Clock()
    p = Params(current=0.2)
    def sleeper(d):
        clk.sleep(d)
        if clk.t > 1005:
            os.kill(os.getpid(), signal.SIGTERM)
    rc_box = {}
    s = Session(p, n, None, live=True, echo=lambda *_: None, clock=clk.now, sleep=sleeper)
    with pytest.raises(Aborted):
        with s:
            s.run(plan_on(p, ['filament']))
    assert 'OUTP:SEL OFF' in n.log and n.log[-1] == 'SYST:LOC'


def test_uv_cleanup_off_on_failure():
    a = FakeTransport(uv_answers(), fail_on='NEVER')
    p = Params(uv_level=6.5)
    s = Session(p, None, a, live=True, echo=lambda *_: None, clock=Clock().now, sleep=Clock().sleep)
    with pytest.raises(RuntimeError):
        with s:
            s.run(plan_on(p, ['uv']))
            raise RuntimeError('x')
    assert a.log[-2:] == ['OUTP2 OFF', 'SYST:LOC'] and 'OUTP2 ON' in a.log
    assert s.state['uv'] == 'OFF'


# ---- blocks --------------------------------------------------------------
def test_blocks_schedule():
    sch = blocks_schedule(60, 120, 100, 2, t0=1000)
    assert sch == [(1000, 'OFF'), (1060, 'ON'), (1180, 'OFF'), (1280, 'ON'), (1400, 'OFF')]


def test_blocks_ramp_too_long_refused():
    with pytest.raises(nge.LimitError):
        plan_blocks(Params(ramp_s=20), ['filament'], 0, 15, 100, 1)


def test_blocks_log_rows_and_timeline():
    n = FakeTransport({'MEAS:VOLT?': '0.30', 'MEAS:CURR?': '0.1'}); clk = Clock()
    path = os.path.join(tempfile.mkdtemp(), 'log.csv')
    rc, _ = run_cli(['--live', 'blocks', '--source', 'filament', '--on-s', '30', '--off-s', '30', '--cycles', '2',
                     '--baseline-s', '5', '--ramp-s', '10', '--log', path], nge_tr=n, clk=clk)
    assert rc == 0
    rows = list(csv.DictReader(open(path)))
    fil = [r for r in rows if r['source'] == 'filament']
    assert 120 <= len(rows) <= 130 or 120 <= len(fil) <= 130
    states = [r['state'] for r in fil]
    assert 'ON' in states and 'RAMP_DOWN' in states and states[-1] == 'OFF'
    assert float(fil[1]['host_unix']) - float(fil[0]['host_unix']) == pytest.approx(1.0, abs=1e-6)
    assert fil[0]['meas_v'] == '0.30'
    assert n.log.count('OUTP:SEL ON') == 2


def test_blocks_start_at_fe_gps_waits():
    n = FakeTransport(); clk = Clock()
    lines = []
    path = os.path.join(tempfile.mkdtemp(), 'log.csv')
    rc = cli.main(['--live', 'blocks', '--source', 'uv', '--on-s', '5', '--off-s', '5', '--cycles', '1',
                   '--start-at-fe-gps', '1000100', '--log', path], afg_tr=FakeTransport(uv_answers()),
                  out=lines.append, clock=clk.now, sleep=clk.sleep, fe_gps=lambda: 1000000.0)
    assert rc == 0 and clk.t - 1000.0 >= 100
