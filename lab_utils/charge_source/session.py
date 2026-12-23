"""Executes plans, with dry-run, command echo, 1 s logging and guaranteed cleanup.

Dry-run (live=False): nothing is opened or sent; commands are printed.
Live: every write is printed, then sent. Any exit (normal, exception, SIGINT, SIGTERM) runs cleanup(),
which switches every output this session touched OFF (heater ramped down in <= 3 s) and returns
both instruments to local.
"""
import csv
import signal
import time

from . import afg2225 as afg
from . import nge102 as nge
from .plan import AFG, NGE


class Aborted(Exception):
    pass


class Session:
    def __init__(self, params, nge_tr=None, afg_tr=None, live=False, echo=print,
                 clock=time.time, sleep=time.sleep):
        self.p = params
        self.tr = {NGE: nge_tr, AFG: afg_tr}
        self.live = live
        self.echo = echo
        self.clock, self.sleep = clock, sleep
        self.touched = set()          # 'heater', 'bias', 'uv'
        self.heater_i = 0.0           # last commanded heater current limit
        self.state = {'filament': 'OFF', 'bias': 'OFF', 'uv': 'OFF'}
        self.setv = {'filament': None, 'bias': None, 'uv': None}
        self.seti = {'filament': None, 'bias': None, 'uv': None}
        self.logw = None
        self._cleaned = False

    # ---- low level -------------------------------------------------------
    def send(self, dev, cmd):
        self.echo(f'  {"" if self.live else "[dry] "}{dev} <- {cmd}')
        if self.live:
            self.tr[dev].write(cmd)

    def ask(self, dev, cmd):
        if not self.live:
            self.echo(f'  [dry] {dev} ?? {cmd}')
            return ''
        self.echo(f'  {dev} ?? {cmd}')
        r = self.tr[dev].query(cmd)
        self.echo(f'  {dev} -> {r}')
        return r

    def _mark(self, step):
        # mark BEFORE sending so a failure mid-sequence still gets cleaned up
        if step.source == 'filament':
            self.touched.add('heater')
        elif step.source == 'bias':
            self.touched.add('bias')
        elif step.source == 'uv':
            self.touched.add('uv')

    def do_step(self, step):
        self.echo(f'[t={step.t:7.2f}s] {step.source}: {step.label}')
        self._mark(step)
        if step.label == 'verify':
            if self.live:
                rep = [self.ask(AFG, q) for q in afg.VERIFY_QUERIES()]
                afg.verify(rep, step.set_v)
            else:
                self.echo('  [dry] verify AFG readback (load INF, amplitude, offset) before output ON')
            return
        for dev, cmd in step.cmds:
            self.send(dev, cmd)
        self.state[step.source] = step.state
        self.setv[step.source], self.seti[step.source] = step.set_v, step.set_i
        if step.source == 'filament' and step.set_i is not None:
            self.heater_i = step.set_i

    # ---- logging ---------------------------------------------------------
    def open_log(self, path):
        f = open(path, 'w', newline='')
        self.logw = csv.writer(f)
        self._logf = f
        self.logw.writerow(['host_iso', 'host_unix', 'source', 'state', 'set_v', 'set_i', 'meas_v', 'meas_i'])

    def log_tick(self):
        if self.logw is None:
            return
        now = self.clock()
        iso = time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(now)) + f'.{int((now % 1) * 1000):03d}'
        for src, ch in (('filament', self.p.heat_ch), ('bias', self.p.bias_ch)):
            if src == 'bias' and 'bias' not in self.touched:
                continue
            if src == 'filament' and 'heater' not in self.touched:
                continue
            mv = mi = ''
            if self.live:
                try:
                    self.tr[NGE].write(nge.sel(ch))
                    mv = self.tr[NGE].query('MEAS:VOLT?')
                    mi = self.tr[NGE].query('MEAS:CURR?')
                except Exception as e:      # a failed readback must not stop the run
                    mv, mi = 'ERR', str(e)
            self.logw.writerow([iso, f'{now:.3f}', src, self.state[src], self.setv[src], self.seti[src], mv, mi])
        if 'uv' in self.touched:
            self.logw.writerow([iso, f'{now:.3f}', 'uv', self.state['uv'], self.setv['uv'], '', '', ''])
        self._logf.flush()

    # ---- run -------------------------------------------------------------
    def run(self, steps, t_start=None, log_every=1.0, end_t=None):
        """Execute steps at t_start + step.t, logging every log_every s. end_t: keep logging until then."""
        t_start = self.clock() if t_start is None else t_start
        next_log = t_start
        horizon = max([s.t for s in steps] + [end_t or 0.0])
        i = 0
        while i < len(steps) or (self.logw and next_log - t_start <= horizon):
            t_step = t_start + steps[i].t if i < len(steps) else float('inf')
            if self.logw and next_log <= t_step and next_log - t_start <= horizon:
                self._wait_until(next_log)
                self.log_tick()
                next_log += log_every
                continue
            if i >= len(steps):
                break
            self._wait_until(t_step)
            self.do_step(steps[i])
            i += 1

    def _wait_until(self, t):
        d = t - self.clock()
        if d > 0:
            self.sleep(d)

    # ---- cleanup ---------------------------------------------------------
    def cleanup(self):
        if self._cleaned:
            return
        self._cleaned = True
        self.echo('[cleanup] switching touched outputs off')
        def safe(dev, cmd):
            try:
                self.send(dev, cmd)
            except Exception as e:
                self.echo(f'  [cleanup] {dev} {cmd!r} failed: {e}')
        if 'uv' in self.touched:
            safe(AFG, 'OUTP%d OFF' % afg.CH)
        if 'bias' in self.touched:
            for c in nge.bias_off(self.p.bias_ch):
                safe(NGE, c)
        if 'heater' in self.touched:
            n = nge.FAST_OFF_STEPS
            for k in (range(n - 1, 0, -1) if self.state['filament'] != 'OFF' else ()):
                for c in nge.set_current(self.p.heat_ch, max(self.heater_i * k / n, nge.I_MIN)):
                    safe(NGE, c)
                if self.live:
                    self.sleep(nge.FAST_OFF_S / n)
            for c in nge.heater_off(self.p.heat_ch):
                safe(NGE, c)
        if self.touched & {'heater', 'bias'}:
            safe(NGE, 'OUTP:GEN OFF')
            safe(NGE, 'SYST:LOC')
        if 'uv' in self.touched:
            safe(AFG, 'SYST:LOC')
        for k in self.state:
            self.state[k] = 'OFF'

    def leave_on(self):
        """--leave-on: keep outputs as they are; only hand the front panels back."""
        if 'heater' in self.touched or 'bias' in self.touched:
            self.send(NGE, 'SYST:LOC')
        if 'uv' in self.touched:
            self.send(AFG, 'SYST:LOC')
        self._cleaned = True

    def __enter__(self):
        self._old = {}
        def handler(signum, frame):
            raise Aborted(f'signal {signum}')
        for s in (signal.SIGINT, signal.SIGTERM):
            try:
                self._old[s] = signal.signal(s, handler)
            except ValueError:      # not main thread
                pass
        return self

    def __exit__(self, et, ev, tb):
        for s in (signal.SIGINT, signal.SIGTERM):      # ignore repeats while cleaning up
            try:
                signal.signal(s, signal.SIG_IGN)
            except ValueError:
                pass
        try:
            self.cleanup()
        finally:
            for s, h in self._old.items():
                signal.signal(s, h)
            if getattr(self, '_logf', None):
                self._logf.close()
        return False
