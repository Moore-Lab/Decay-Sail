"""Timed plans: lists of Step(t, ...) with the exact commands. Pure; used for dry-run printing and by the runner."""
from dataclasses import dataclass, field

from . import afg2225 as afg
from . import nge102 as nge

NGE, AFG = 'nge', 'afg'


@dataclass
class Params:
    heat_ch: int = 2
    bias_ch: int = 1
    ceiling: float = 0.65
    current: float = 0.2
    bias_v: float = 0.0          # 0 = bias off
    bias_ma: float = 10.0
    ramp_s: float = 20.0
    n_steps: int = nge.MIN_STEPS
    uv_level: float = 6.5


@dataclass
class Step:
    t: float
    source: str                  # 'filament' | 'bias' | 'uv'
    label: str
    cmds: list = field(default_factory=list)   # [(dev, cmd)]
    state: str = ''              # state of `source` after this step
    set_v: float = None
    set_i: float = None


def _c(dev, cmds):
    return [(dev, c) for c in cmds]


def validate(p, sources):
    if 'filament' in sources:
        nge.check_heater(p.ceiling, p.current, p.ramp_s, p.n_steps)
        if p.bias_v:
            nge.check_bias(p.bias_v, p.bias_ma)
        if p.heat_ch == p.bias_ch:
            raise nge.LimitError('heater and bias channel must differ')
    if 'uv' in sources:
        afg.check_level(p.uv_level)


def plan_on(p, sources, t0=0.0):
    validate(p, sources)
    steps = []
    if 'filament' in sources:
        cur = nge.ramp_currents(p.current, p.n_steps)
        dt = p.ramp_s / (p.n_steps - 1)
        steps.append(Step(t0, 'filament', 'heater setup + enable (ceiling first)',
                          _c(NGE, nge.heater_setup(p.heat_ch, p.ceiling, cur[0], other_ch_off=p.bias_ch)), 'RAMP_UP',
                          p.ceiling, cur[0]))
        for k in range(1, p.n_steps):
            last = k == p.n_steps - 1
            steps.append(Step(t0 + k * dt, 'filament', f'ramp {k + 1}/{p.n_steps}',
                              _c(NGE, nge.set_current(p.heat_ch, cur[k])), 'ON' if last else 'RAMP_UP',
                              p.ceiling, cur[k]))
        if p.bias_v:
            steps.append(Step(t0 + p.ramp_s, 'bias', 'bias on (after heater at setpoint)',
                              _c(NGE, nge.bias_on(p.bias_ch, p.bias_v, p.bias_ma)), 'ON',
                              abs(p.bias_v), p.bias_ma / 1e3))
    if 'uv' in sources:
        steps.append(Step(t0, 'uv', 'AFG prepare (output off, High Z, sine 2 mVpp, offset 0)',
                          _c(AFG, afg.prepare()), 'OFF', 0.0, None))
        steps.append(Step(t0, 'uv', f'AFG offset {p.uv_level:g} V', _c(AFG, afg.set_level(p.uv_level)), 'OFF',
                          p.uv_level, None))
        # readback verification happens in the runner (step label 'verify'); output enable follows
        steps.append(Step(t0, 'uv', 'verify', [], 'OFF', p.uv_level, None))
        steps.append(Step(t0, 'uv', 'UV output ON', _c(AFG, afg.output(True)), 'ON', p.uv_level, None))
    steps.sort(key=lambda s: s.t)
    return steps


def plan_off(p, sources, t0=0.0, from_current=None):
    steps = []
    if 'filament' in sources:
        i0 = p.current if from_current is None else from_current
        if p.bias_v:
            steps.append(Step(t0, 'bias', 'bias off first', _c(NGE, nge.bias_off(p.bias_ch)), 'OFF', 0.0, 0.0))
        n = p.n_steps
        dt = p.ramp_s / n
        for j in range(n - 1):
            steps.append(Step(t0 + j * dt, 'filament', f'ramp down {j + 1}/{n - 1}',
                              _c(NGE, nge.set_current(p.heat_ch, i0 * (n - 1 - j) / n)), 'RAMP_DOWN',
                              p.ceiling, i0 * (n - 1 - j) / n))
        steps.append(Step(t0 + p.ramp_s, 'filament', 'heater output off',
                          _c(NGE, nge.heater_off(p.heat_ch)), 'OFF', 0.0, 0.0))
    if 'uv' in sources:
        steps.append(Step(t0, 'uv', 'UV output OFF', _c(AFG, afg.output(False)), 'OFF', 0.0, None))
    steps.sort(key=lambda s: s.t)
    return steps


def blocks_schedule(baseline_s, on_s, off_s, cycles, t0=0.0):
    """Planned transitions for another script to align with.

    Returns [(t, 'OFF'|'ON')]: OFF at t0 (baseline), then for each cycle ON at its start and OFF
    on_s later. Times are seconds since t0 (add the absolute start time as t0). The ON transition
    starts the ramp-up; the filament reaches its setpoint ramp_s later. Ends with a final OFF
    after the last cycle's on-window plus the trailing off window (off_s)."""
    out = [(t0, 'OFF')]
    t = t0 + baseline_s
    for _ in range(cycles):
        out.append((t, 'ON'))
        out.append((t + on_s, 'OFF'))
        t += on_s + off_s
    return out


def plan_blocks(p, sources, baseline_s, on_s, off_s, cycles, t0=0.0):
    if cycles < 1 or on_s <= 0 or off_s < 0 or baseline_s < 0:
        raise nge.LimitError('blocks: need cycles>=1, on-s>0, off-s>=0, baseline-s>=0')
    if 'filament' in sources and 2 * p.ramp_s > on_s + off_s:
        raise nge.LimitError('blocks: ramp-s too long: ramp up and down must fit in one on+off period')
    if 'filament' in sources and p.ramp_s >= on_s:
        raise nge.LimitError('blocks: ramp-s must be shorter than on-s')
    steps = []
    for t, state in blocks_schedule(baseline_s, on_s, off_s, cycles, t0):
        if state == 'ON':
            steps += plan_on(p, sources, t)
        elif t > t0:
            steps += plan_off(p, sources, t)
    steps.sort(key=lambda s: s.t)
    return steps
