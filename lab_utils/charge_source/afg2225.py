"""GW Instek AFG-2225 command builders and limits (UV LED). Pure functions; nothing is sent here.

Source: AFG-2225 User Manual (Farnell datasheet 2344129, 307 pp), Appendix "Command details",
downloaded 2026-12-22. Page numbers are manual pages.

  *IDN?                        p.193
  SYSTem:ERRor?                p.193
  SYSTem:LOCal / REMote        p.199
  OUTPut1 ON|OFF               p.213   (note: the APPLy command turns the output ON by itself,
                                         so it is NOT used here)
  OUTPut1:LOAD DEFault|INFinity p.213-214  INF = high impedance; changing it halves/doubles amplitude+offset
  SOURce1:FUNCtion SINusoid    p.206
  SOURce1:FREQuency <Hz>       p.207
  SOURce1:AMPlitude <x>VPP     p.209
  SOURce1:DCOffset <V>         p.210   |Voffset| < Vmax - Vpp/2
  SOURce1:APPLy?               p.205   returns "FUNC freq,ampl,offset"

THERE IS NO DC FUNCTION in the AFG-2225 FUNCtion list {SINusoid|SQUare|RAMP|PULSe|NOISe|USER}
(p.206), and no APPLy:DC. A "DC level" is therefore made as a sine at the minimum amplitude
(2 mVpp into High Z, spec table p.~60) plus a DC offset. The LED sees level +- 1 mV. DERIVED, not
verified on the instrument. The panel's DC mode, if any, is not reachable by a documented command.

LED limits (docs/reference/charge_sources.md): 120 ohm series, Vf 5.8 V, I = (V - 5.8)/170 ohm, 20 mA max
=> level <= 9.0 V, never negative.
"""
from .nge102 import LimitError, f3

LEVEL_MAX = 9.0       # V, peak including ripple
AMP_VPP = 0.002       # V, minimum amplitude into High Z (manual spec table)
FREQ_HZ = 1000.0
CH = 2   # UV LED on AFG CH2: Molly 'I believe' + front panel showing the UV square on CH2 (2026-12-22); confirm by cable


def check_level(level, amp_vpp=AMP_VPP):
    if level - amp_vpp / 2 < 0:
        raise LimitError(f'UV level {level} V would swing negative (reverse bias); need >= {amp_vpp / 2:g} V')
    if level + amp_vpp / 2 > LEVEL_MAX:
        raise LimitError(f'UV level {level} V + ripple exceeds {LEVEL_MAX} V')


def prepare(ch=CH):
    """Safe order: output off, High Z, plain sine at minimum amplitude, zero offset. Output stays OFF."""
    return [f'OUTP{ch} OFF',
            f'OUTP{ch}:LOAD INF',
            f'SOUR{ch}:FUNC SIN',
            f'SOUR{ch}:FREQ {FREQ_HZ:g}',
            f'SOUR{ch}:AMPL {AMP_VPP:g}VPP',
            f'SOUR{ch}:DCO 0']


def set_level(level, ch=CH):
    check_level(level)
    return [f'SOUR{ch}:DCO {level:.3f}']


def output(on, ch=CH):
    return [f'OUTP{ch} {"ON" if on else "OFF"}']


# After prepare()+set_level, readback must agree before the output is enabled.
VERIFY_QUERIES = lambda ch=CH: [f'OUTP{ch}:LOAD?', f'SOUR{ch}:AMPL?', f'SOUR{ch}:DCO?']


def verify(replies, level, ch=CH):
    """replies = [load, amp, dco] strings. Raise LimitError if the instrument did not take the settings."""
    load, amp, dco = replies
    if not load.upper().startswith('INF'):
        raise LimitError(f'AFG load readback {load!r}, expected INF (High Z)')
    try:
        a, d = float(amp), float(dco)
    except ValueError:
        raise LimitError(f'AFG readback unparseable: amp={amp!r} dco={dco!r}')
    if abs(a - AMP_VPP) > 0.0006:
        raise LimitError(f'AFG amplitude readback {a} V, expected {AMP_VPP} Vpp')
    if abs(d - level) > 0.005:
        raise LimitError(f'AFG offset readback {d} V, expected {level} V')
    check_level(d, a)


STATUS_QUERIES = ['*IDN?', 'SYST:ERR?'] + [q for c in (1, 2) for q in (f'OUTP{c}?', f'OUTP{c}:LOAD?', f'SOUR{c}:APPL?')]
