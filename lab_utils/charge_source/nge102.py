"""R&S NGE102 command builders and limits. Pure functions: they return command strings, they send nothing.

Roles (M, 2026-12-22): CH1 = filament bias, CH2 = filament heater; channels configurable.
SCPI source: R&S NGE100 User Manual 5601.1314.02 version 04 (NGE100, fw 1.40), chapter 6.6, downloaded
2026-12-22 (intranet.ee.ucl.ac.uk copy of rohde-schwarz.com PDF). Page numbers are manual pages.
The unit on worker2 (0aad:0197) may be an NGE100B; the command set is believed identical
(UNVERIFIED: not checked against the NGE100B manual, which could not be fetched).

  INST:NSEL <n>        select channel (6.6.5, p.84)        [manual example spells it 'INSTrument 1']
  VOLT <V>             voltage setpoint, 0-32 V, 10 mV steps (6.6.11, p.93)
  CURR <A>             current limit, 0-3 A (6.6.11, p.93)
  OUTP:SEL ON|OFF      selected channel on/off (6.6.6, p.86)
  OUTP:GEN ON|OFF      master output (6.6.6, p.85-86); a channel delivers only if both SEL and GEN are on
  MEAS:VOLT? MEAS:CURR?  measured V / I of the selected channel (6.6.10, p.92)
  SYST:LOC / SYST:REM  front panel unlock / lock (6.6.2, p.80)
  *IDN?                (p.79)
"""

I_HEAT_MAX = 2.05     # A, hard limit = Molly's lab setting (2026-12-23: 0.78 V / 2.05 A; settles CV 0.76 V / 1.94 A)
V_CEIL_MAX = 0.78     # V, hard limit = Molly's lab setting (2026-12-23)
V_BIAS_MAX = 30.0     # V, |V| (brief)
I_BIAS_MAX = 0.020    # A (brief)
I_MIN = 0.001         # A, smallest current the manual's APPLy range gives (p.85)
MIN_STEPS = 10
FAST_OFF_S = 2.0      # cleanup ramp-down duration (<= 3 s)
FAST_OFF_STEPS = 5


class LimitError(ValueError):
    pass


def f3(x):
    return f'{x:.3f}'


def check_heater(ceiling, current, ramp_s=20.0, n_steps=MIN_STEPS):
    if not (0 < ceiling <= V_CEIL_MAX):
        raise LimitError(f'heater voltage ceiling {ceiling} V outside (0, {V_CEIL_MAX}] V')
    if not (0 < current <= I_HEAT_MAX):
        raise LimitError(f'heater current {current} A outside (0, {I_HEAT_MAX}] A')
    if n_steps < MIN_STEPS:
        raise LimitError(f'ramp needs >= {MIN_STEPS} steps, got {n_steps}')
    if current / n_steps < I_MIN:
        raise LimitError(f'first ramp step {current / n_steps:.4f} A is below {I_MIN} A; fewer steps or more current')
    if ramp_s <= 0:
        raise LimitError('ramp time must be > 0 s')


def check_bias(volts, milliamps):
    v = abs(volts)          # polarity is set by the wiring: the NGE output is 0..+32 V
    if v > V_BIAS_MAX:
        raise LimitError(f'bias |V| {v} exceeds {V_BIAS_MAX} V')
    if not (0 < milliamps <= I_BIAS_MAX * 1e3):
        raise LimitError(f'bias current limit {milliamps} mA outside (0, {I_BIAS_MAX * 1e3:g}] mA')
    return v


def sel(ch):
    return f'INST:NSEL {ch}'


def heater_setup(ch, ceiling, first_current, other_ch_off=None):
    """Voltage ceiling first, then a small current limit, then enable the channel and the master.
    other_ch_off: a channel to deselect BEFORE the master goes on, so a channel left selected by hand
    (e.g. the bias) is not switched on by OUTP:GEN ON (worker2 review, 2026-12-22)."""
    pre = [sel(other_ch_off), 'OUTP:SEL OFF'] if other_ch_off else []
    return pre + [sel(ch), f'VOLT {f3(ceiling)}', f'CURR {f3(first_current)}', 'OUTP:SEL ON', 'OUTP:GEN ON']


def set_current(ch, amps):
    return [sel(ch), f'CURR {f3(amps)}']


def heater_off(ch):
    return [sel(ch), 'OUTP:SEL OFF']


def bias_on(ch, volts, milliamps):
    v = check_bias(volts, milliamps)
    # current limit before voltage so a short never sees the full limit
    return [sel(ch), f'CURR {f3(milliamps / 1e3)}', f'VOLT {f3(v)}', 'OUTP:SEL ON', 'OUTP:GEN ON']


def bias_off(ch):
    return [sel(ch), 'OUTP:SEL OFF']


def ramp_currents(current, n_steps=MIN_STEPS):
    return [current * k / n_steps for k in range(1, n_steps + 1)]


def measure_cmds(ch):
    """Queries only; the replies are (V, I)."""
    return [sel(ch), 'MEAS:VOLT?', 'MEAS:CURR?']


STATUS_QUERIES = ['*IDN?', 'INST:NSEL?', 'OUTP:GEN?']
CHANNEL_QUERIES = ['VOLT?', 'CURR?', 'OUTP:SEL?', 'MEAS:VOLT?', 'MEAS:CURR?',
                   # protections, query forms only (NGE100 v04 / NGE100B v09 manuals, per worker2 2026-12-22)
                   'VOLT:PROT?', 'VOLT:PROT:LEV?', 'VOLT:PROT:TRIP?', 'POW:PROT?', 'POW:PROT:LEV?',
                   'POW:PROT:TRIP?', 'FUSE?', 'FUSE:DEL?', 'FUSE:TRIP?']
