#!/usr/bin/env python3
"""Long charge-tracking run: back-to-back ctr_probe.py kelvin segments, with pause-and-resume on an LES auto-stop.

This loop never writes EPICS itself. Every hardware write is made by ctr_probe.py, which returns V1 to rest at the end of
each segment (and on an auto-stop, Ctrl-C, SIGTERM). The loop only starts segments, reads LES over NDS, and reads V1 back
with caget.

Policy (Molly, 2026-12-23, via the Mac session):
  - A segment that trips its auto-stop PAUSES the run. With V1 at rest the loop reads the undriven watcher once a minute
    and resumes after RESUME_N consecutive minutes with median < RESUME_BELOW. No limit on the number of pauses; a pause
    longer than 2 h writes a line to the log and keeps waiting.
  - An unreadable NDS is not a lost beam: the loop waits with V1 at rest, retrying once a minute, and stops only after
    NDS_TRIES consecutive failures (30 min).
  - A Traceback inside a segment (e.g. an NDS error in ctr_probe's watcher) is treated like a trip if V1 then reads at
    rest: pause, then resume. TB_MAX consecutive segments ending in a Traceback end the run.
  - A segment whose log says AUTOSTOP but which exited 0 means the stop did not act (the 2026-12-23 fault: SIGINT
    inherited ignored): that ends the run. So does less than MIN_FREE_GB of disk, or an LES_SUM at launch below --min-sum.
  - A segment that overruns its expected length by 5 min is sent SIGTERM and counted like a Traceback.
  - Every end of the loop writes STOPPED.txt (reason, time, V1 readback) in the output folder and tries a desktop notice.
  - PERMANENT stop only when: the beam is lost (LES_SUM below SUM_FRAC of its launch value for SUM_MIN consecutive
    minutes); NDS stays unreadable for 30 min; TB_MAX segments in a row end in a Traceback; a segment log says
    'NOT SAFE', or ends with a non-zero exit that is neither an auto-stop nor a Traceback, or lacks ctr_probe's own
    at-rest readback line; V1 does not read at rest after a segment; or a STOP file appears.
  - STOP file in the output folder: the running segment finishes, then the loop ends. STOP_NOW: the running segment gets
    SIGTERM (ctr_probe tears down), then the loop ends.

Residual risk, not handled here (true of every ctr_probe run): if worker2 itself crashes or reboots in the middle of a
segment, nothing returns V1 to rest, and the DC-coupled HV amplifier keeps holding the V_dc level (~50 V) on V1 until
someone clears it by hand (caput Y1:RDS-OUTS_V1_SW2S 768, then caput Y1:RDS-OUTS_V1_OFFSET 0).

Usage:
  charge_track_loop.py --out DIR --freq 33.05 --amp 800 --nseg 450 [--live]
Without --live every segment is a ctr_probe dry run (prints, writes nothing) and the waits are shortened.
"""
import argparse
import os
import re
import shutil
import signal
import statistics
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
NDS = ('192.168.1.11', 8088)
RESUME_BELOW = 6.0      # counts: undriven watcher median must be below this ...
RESUME_N = 5            # ... for this many consecutive one-minute checks
NDS_TRIES = 30          # consecutive failed NDS reads, one per poll (60 s live), before the run ends: 30 min
MIN_FREE_GB = 5.0       # stop before a segment if the output disk has less than this free
V1_TRIES = 3            # V1 readbacks, 10 s apart, before 'not at rest' is believed (one failed caget must not end a week)
OVERRUN_S = 300         # a segment this far past its expected length is sent SIGTERM
NDS_TIMEOUT_S = 60      # nds2 calls have no timeout of their own
TB_MAX = 3              # consecutive segments ending in a Traceback before the run ends
SUM_FRAC = 0.5          # LES_SUM below this fraction of the launch value ...
SUM_MIN = 5             # ... for this many consecutive minutes = LES lost
PAUSE_NOTE_S = 7200     # note in the log every time a pause has lasted another 2 h
V1 = 'Y1:RDS-OUTS_V1'


def segment_cmd(a):
    """the ctr_probe command for one segment. Outputs are enabled unless --no-outputs (acceptance test only)."""
    return ([PY, '-u', os.path.join(HERE, 'ctr_probe.py'), 'kelvin', '--freq', str(a.freq), '--amp', str(a.amp), '--levels']
            + [f'{v:g}' for v in a.levels] * (a.steps // len(a.levels))
            + ['--step-s', f'{a.step_s:g}', '--band', f'{a.band[0]:g}', f'{a.band[1]:g}', '--autostop', f'{a.autostop:g}']
            + (['--enable-outputs'] if a.outputs else []) + (['--live'] if a.live else []))


def probe_readback_at_rest(text):
    """True if ctr_probe's last 'readback:' line reads OFFSET 0, output bit clear, |EXCMON| < 1. Compared as numbers: EXCMON can
    print as -0.0 (it did on 2026-12-24, segment 63), which a text comparison wrongly took for 'not at rest'."""
    m = re.findall(r'^readback: V1_OFFSET (\S+), SW2R (\S+), EXCMON (\S+)\s*$', text, re.M)
    if not m:
        return False
    try:
        off, sw2, exc = (float(x) for x in m[-1])
    except ValueError:
        return False
    return off == 0 and not int(sw2) & 1024 and abs(exc) < 1      # same rule as Loop.v1_at_rest


def with_timeout(fn, seconds):
    """run fn() in a thread; raise TimeoutError if it has not returned in time."""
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


class RealIO:
    """everything that touches the outside world; tests replace it."""

    def __init__(self, a):
        self.a = a

    def now(self):
        return time.time()

    def sleep(self, s):
        time.sleep(s)

    def exists(self, name):
        return os.path.exists(os.path.join(self.a.out, name))

    def fe_gps(self):
        out = subprocess.run(['caget', '-t', '-f3', 'Y1:DAQ-DC0_GPS'], capture_output=True, text=True, timeout=10)
        v = float(out.stdout.strip())
        if not v > 1e9:
            raise RuntimeError(f'implausible FE GPS {out.stdout.strip()!r}')
        return v + 3.0      # caget lags the data by ~3 s on worker2 (2026-12-22)

    def _fetch(self, seconds, chans):
        import nds2
        g = int(self.fe_gps()) - 8
        return with_timeout(lambda: nds2.connection(*NDS).fetch(g - seconds, g, chans), NDS_TIMEOUT_S)

    def disk_free_gb(self):
        return shutil.disk_usage(self.a.out).free / 1e9

    def clear_stopped(self):
        """remove a STOPPED.txt left by an earlier run in the same folder."""
        try:
            os.remove(os.path.join(self.a.out, 'STOPPED.txt'))
        except OSError:
            pass

    def notify(self, why, readback):
        """leave a STOPPED.txt in the output folder and try a desktop notice; neither may raise."""
        try:
            with open(os.path.join(self.a.out, 'STOPPED.txt'), 'w') as f:
                f.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} charge_track_loop ended: {why}\nV1 readback: {readback}\n')
        except Exception:
            pass
        if not self.a.live:     # no desktop notice for a dry run
            return
        try:
            subprocess.run(['notify-send', '-u', 'critical', 'charge_track_loop ended', why[:200]], timeout=5,
                           env=dict(os.environ, DISPLAY=os.environ.get('DISPLAY', ':0')))
        except Exception:
            pass

    def read_watch(self):
        """undriven watcher over the last 60 s: list of LES_PIT band rms (8 s windows every 5 s), or None if unreadable."""
        try:
            import numpy as np
            b = self._fetch(60, ['Y1:RDS-LES_PIT_IN1_DQ'])[0]
            x, fs = np.asarray(b.data, float), b.sample_rate
            n, hop = int(8 * fs), int(5 * fs)
            out = []
            for i in range(0, len(x) - n + 1, hop):
                seg = x[i:i + n]
                w = np.hanning(n)
                X = np.fft.rfft((seg - seg.mean()) * w)
                f = np.fft.rfftfreq(n, 1 / fs)
                m = (f >= self.a.band[0]) & (f <= self.a.band[1])
                out.append(float(np.sqrt(2 * np.sum(abs(X[m]) ** 2) / (n * np.sum(w ** 2)))))
            return out if out and all(v == v for v in out) else None
        except Exception as err:
            print(f'  LES_PIT read failed ({str(err)[:80]})', flush=True)
            return None

    def read_sum(self):
        """mean LES_SUM over the last 60 s, or None if unreadable."""
        try:
            b = self._fetch(60, ['Y1:RDS-LES_SUM_IN1_DQ'])[0]
            v = float(sum(b.data) / len(b.data))
            return v if v == v else None
        except Exception as err:
            print(f'  LES_SUM read failed ({str(err)[:80]})', flush=True)
            return None

    def read_v1(self):
        """(OFFSET, SW2R, EXCMON) by caget, read-only; None for a value that cannot be read."""
        out = []
        for pv in ('_OFFSET', '_SW2R', '_EXCMON'):
            try:
                r = subprocess.run(['caget', '-t', V1 + pv], capture_output=True, text=True, timeout=10)
                out.append(float(r.stdout.strip()))
            except Exception:
                out.append(None)
        return tuple(out)

    def run_segment(self, i):
        """run one ctr_probe kelvin segment; returns (exit code, log text, FE GPS at start, FE GPS at end)."""
        a = self.a
        logp = os.path.join(a.out, f'seg{i:04d}_{"live" if a.live else "dry"}.log')
        cmd = segment_cmd(a)
        g0 = self._gps_or_nan()
        with open(logp, 'w') as lf:
            # second guard for the auto-stop: the child must not inherit SIGINT ignored (this loop runs under nohup)
            p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=lf, stderr=subprocess.STDOUT, cwd=a.out, text=True,
                                 preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))
            try:
                p.stdin.write('yes\n'); p.stdin.close()
            except Exception:
                pass
            termed = overran = False
            t_stuck = None
            t_kill = time.time() + a.steps * (a.step_s + 3) + 20 + OVERRUN_S
            while p.poll() is None:
                if not termed and self.exists('STOP_NOW'):
                    print('  STOP_NOW: sending SIGTERM to the segment (ctr_probe tears down)', flush=True)
                    p.send_signal(signal.SIGTERM); termed = True
                if not termed and a.live and time.time() > t_kill:
                    print('  segment overran: sending SIGTERM (ctr_probe tears down)', flush=True)
                    p.send_signal(signal.SIGTERM); termed = overran = True
                    t_stuck = time.time() + OVERRUN_S
                if overran and t_stuck and time.time() > t_stuck:     # no SIGKILL: that would skip the teardown
                    t_stuck = None
                    print('  segment still running 5 min after SIGTERM; STOPPED.txt written, still waiting', flush=True)
                    self.notify(f'segment {i} did not end within 5 min of SIGTERM and is still running: V1 may be up. '
                                f'Check by hand (caput {V1}_SW2S 768, then caput {V1}_OFFSET 0)', 'not read')
                time.sleep(1)
        text = open(logp).read()
        if overran:
            text += '!!! LOOP: segment overran its expected length; SIGTERM sent\n'
        rc = p.returncode
        if not a.live and i == a.sim_trip:      # dry runs only: pretend this segment tripped, to exercise the pause
            text += '!!! AUTOSTOP: simulated (--sim-trip)\n'
            rc = 3                              # ctr_probe's exit code for an auto-stop
        return rc, text, g0, self._gps_or_nan()

    def _gps_or_nan(self):
        try:
            return self.fe_gps()
        except Exception:
            return float('nan')

    def fetch_segment(self, i, g0, g1):
        """best effort: save the segment's LES and V1 data as h5 (same layout as the 12-22/23 runs). Never stops the run."""
        try:
            import numpy as np, h5py, nds2, datetime
            fe = os.path.join(self.a.out, 'fe'); os.makedirs(fe, exist_ok=True)
            G0, G1 = int(g0) - 20, min(int(g1) + 5, int(self.fe_gps()) - 8)
            conn = with_timeout(lambda: nds2.connection(*NDS), NDS_TIMEOUT_S)
            for ch in ('Y1:RDS-LES_PIT_IN1_DQ', 'Y1:RDS-LES_YAW_IN1_DQ', 'Y1:RDS-LES_SUM_IN1_DQ', 'Y1:RDS-OUTS_V1_OUT_DQ',
                       'Y1:RDS-OUTS_V1_SWSTAT'):
                b = with_timeout(lambda: conn.fetch(G0, G1, [ch]), 2 * NDS_TIMEOUT_S)[0]
                x = np.asarray(b.data, 'float32')
                with h5py.File(os.path.join(fe, f'seg{i:04d}_{ch.replace(":", "_")}_{G0}_{G1}.h5'), 'w') as f:
                    f.attrs['channel'] = ch; f.attrs['gps_start'] = G0; f.attrs['gps_end'] = G1
                    f.attrs['sample_rate'] = b.sample_rate
                    f.attrs['created_utc'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
                    f.create_dataset('data', data=x, compression='gzip', compression_opts=4)
                    g = f.create_group('segments')
                    g.create_dataset('index_start', data=np.array([0], 'int64'))
                    g.create_dataset('length', data=np.array([x.size], 'int64'))
                    g.create_dataset('gps_start', data=np.array([float(G0)]))
            return f'fe saved FE {G0}-{G1}'
        except Exception as err:
            return f'fe fetch failed ({str(err)[:100]})'


class Loop:
    def __init__(self, a, io, say=None):
        self.a, self.io = a, io
        self.say = say or self._say
        self.sum0 = None
        self.low_sum = 0
        self.pauses = 0
        self.tb_run = 0         # consecutive segments that ended in a Traceback
        self.why = ''

    def _say(self, msg):
        line = f'{time.strftime("%Y-%m-%d %H:%M:%S")} {msg}'
        print(line, flush=True)
        with open(os.path.join(self.a.out, 'track_loop.log'), 'a') as f:
            f.write(line + '\n')

    # ---- small helpers -------------------------------------------------------------------------------------------
    def stop_requested(self):
        return self.io.exists('STOP') or self.io.exists('STOP_NOW')

    def read_retry(self, fn):
        """one reading; an unreadable NDS is retried once per poll, logged, up to NDS_TRIES times (V1 is at rest whenever
        this is called). Returns the reading, or None if NDS stayed unreadable or a STOP file appeared (see self.why)."""
        for n in range(1, NDS_TRIES + 1):
            v = fn()
            if v is not None:
                if n > 1:
                    self.say(f'  NDS readable again after {n - 1} failed reads')
                return v
            self.say(f'  NDS read failed ({n}/{NDS_TRIES}); V1 stays at rest, retrying in {self.a.poll_s:g} s')
            if self.stop_requested():
                self.why = 'STOP file while NDS was unreadable'
                return None
            if n < NDS_TRIES:
                self.io.sleep(self.a.poll_s)
        self.why = f'NDS unreadable for {NDS_TRIES} consecutive reads ({NDS_TRIES * self.a.poll_s / 60:.0f} min)'
        return None

    def sum_lost(self, s):
        """count consecutive minutes with SUM below SUM_FRAC of launch; True once that reaches SUM_MIN."""
        self.low_sum = self.low_sum + 1 if s < SUM_FRAC * self.sum0 else 0
        return self.low_sum >= SUM_MIN

    def v1_at_rest(self):
        """read V1 back; a reading that is not at rest is repeated (V1_TRIES in all, 10 s apart) before it is believed."""
        for n in range(V1_TRIES):
            off, sw2, exc = self.io.read_v1()
            ok = off == 0 and sw2 is not None and not int(sw2) & 1024 and exc is not None and abs(exc) < 1
            txt = f'V1_OFFSET {off}, SW2R {sw2}, EXCMON {exc}'
            if ok or not self.a.live or n == V1_TRIES - 1:
                break
            self.say(f'  V1 readback not at rest ({txt}); reading again in 10 s ({n + 1}/{V1_TRIES})')
            self.io.sleep(10)
        if not ok and not self.a.live:      # a dry run touches nothing, so another run may be driving V1 meanwhile
            return True, txt + ' (dry run: not enforced)'
        return ok, txt

    # ---- pause after a trip ----------------------------------------------------------------------------------------
    def pause(self, seg, cause='auto-stop'):
        """wait with V1 at rest until the undriven watcher is quiet. Returns None to resume, or a reason to stop."""
        self.pauses += 1
        t0 = self.io.now(); good = 0; peak = 0.0; noted = 0
        self.say(f'PAUSE {self.pauses} after segment {seg} ({cause}): waiting for {RESUME_N} consecutive minutes with undriven '
                 f'watcher median < {RESUME_BELOW:g}')
        while True:
            if self.stop_requested():
                return 'STOP file during pause'
            r = self.read_retry(self.io.read_watch)
            if r is None:
                return self.why + ' (LES_PIT, during pause)'
            s = self.read_retry(self.io.read_sum)
            if s is None:
                return self.why + ' (LES_SUM, during pause)'
            if self.sum_lost(s):
                return f'LES lost: LES_SUM {s:.2f} below {SUM_FRAC:g} x launch value {self.sum0:.2f} for {SUM_MIN} min'
            med = statistics.median(r); peak = max(peak, max(r))
            good = good + 1 if med < RESUME_BELOW else 0
            self.say(f'  pause check: median {med:.2f}, max {max(r):.2f}, SUM {s:.2f}; quiet minutes {good}/{RESUME_N}')
            if good >= RESUME_N:
                self.say(f'RESUME after pause {self.pauses}: paused {(self.io.now() - t0) / 60:.1f} min, '
                         f'max reading {peak:.2f}')
                return None
            if self.io.now() - t0 >= (noted + 1) * PAUSE_NOTE_S:
                noted += 1
                self.say(f'  NOTE: pause {self.pauses} has lasted {noted * PAUSE_NOTE_S / 3600:.0f} h; still waiting')
            self.io.sleep(self.a.poll_s)

    # ---- main loop -------------------------------------------------------------------------------------------------
    def run(self):
        a = self.a
        self.say(f'charge_track_loop start ({"LIVE" if a.live else "dry"}, outputs {"ON" if a.outputs else "OFF"}): {a.nseg} segments, kelvin --freq {a.freq} '
                 f'--amp {a.amp}, levels {a.levels} x{a.steps // len(a.levels)}, --step-s {a.step_s}, band '
                 f'{a.band[0]:g}-{a.band[1]:g}, autostop {a.autostop:g}; first segment number {a.first}')
        self.io.clear_stopped()
        self.sum0 = self.read_retry(self.io.read_sum)
        if self.sum0 is None:
            return self.end(self.why + ' (LES_SUM, at launch)')
        ok, txt = self.v1_at_rest()
        self.say(f'launch: LES_SUM {self.sum0:.2f}; {txt}; disk free {self.io.disk_free_gb():.1f} GB')
        if not ok:
            return self.end('V1 not at rest at launch')
        if self.sum0 < a.min_sum:
            return self.end(f'LES_SUM at launch {self.sum0:.2f} is below --min-sum {a.min_sum:g}: beam not on the rotor?')
        for seg in range(a.first, a.first + a.nseg):
            if self.stop_requested():
                return self.end(f'STOP file before segment {seg}')
            while True:     # a low LES_SUM is re-read once a minute: it must recover, or it ends the run after SUM_MIN
                s = self.read_retry(self.io.read_sum)
                if s is None:
                    return self.end(self.why + f' (LES_SUM, before segment {seg})')
                if self.sum_lost(s):
                    return self.end(f'LES lost: LES_SUM {s:.2f} below {SUM_FRAC:g} x launch value {self.sum0:.2f} '
                                    f'for {SUM_MIN} min')
                if self.low_sum == 0:
                    break
                self.say(f'  LES_SUM low before segment {seg}: {s:.2f} ({self.low_sum}/{SUM_MIN} min); waiting')
                if self.stop_requested():
                    return self.end(f'STOP file before segment {seg}')
                self.io.sleep(a.poll_s)
            free = self.io.disk_free_gb()
            if free < MIN_FREE_GB:
                return self.end(f'disk: {free:.1f} GB free, below {MIN_FREE_GB:g} GB, before segment {seg}')
            self.say(f'segment {seg} starting (LES_SUM {s:.2f})')
            rc, text, g0, g1 = self.io.run_segment(seg)
            tripped = 'AUTOSTOP' in text
            w = [float(x) for x in re.findall(r'watch: .*? rms ([0-9.]+) counts', text)]
            ok, txt = self.v1_at_rest()
            self.say(f'segment {seg} ended: exit {rc}, FE {g0:.0f}-{g1:.0f}, {len(w)} watcher readings'
                     + (f', median {statistics.median(w):.2f}, max {max(w):.2f}' if w else '')
                     + ('; AUTOSTOP' if tripped else '') + f'; {txt}')
            if not ok:
                return self.end(f'V1 NOT AT REST after segment {seg} ({txt}). By hand: caput {V1}_SW2S 768, then '
                                f'caput {V1}_OFFSET 0')
            if 'NOT SAFE' in text:
                return self.end(f'segment {seg}: NOT SAFE in its log')
            if tripped and rc == 0:
                return self.end(f'segment {seg}: AUTOSTOP in its log but exit code 0, so the auto-stop did not stop '
                                f'the drive (ctr_probe without the SIGINT fix?)')
            overran = '!!! TIMEOUT' in text or '!!! LOOP: segment overran' in text
            crashed = ('Traceback' in text and not tripped) or overran     # an old ctr_probe ends a real trip in a
                                                                           # KeyboardInterrupt Traceback: not a crash
            self.tb_run = self.tb_run + 1 if crashed else 0
            if self.tb_run >= TB_MAX:
                return self.end(f'{TB_MAX} segments in a row ended in a Traceback (last: segment {seg})')
            if a.live and not crashed and not probe_readback_at_rest(text):
                return self.end(f"segment {seg}: ctr_probe's own readback line is missing or not at rest")
            if a.fetch and a.live:
                self.say(f'  {self.io.fetch_segment(seg, g0, g1)}')
            if self.io.exists('STOP_NOW'):
                return self.end(f'STOP_NOW during segment {seg}')
            if tripped or crashed:
                if 'no LES reading' in text:
                    self.say(f'segment {seg}: auto-stop was a lost LES reading; the pause waits for NDS to come back')
                if crashed:
                    self.say(f'segment {seg}: {"overran its time limit" if overran else "Traceback in its log"} ({self.tb_run} in a row; the run ends at {TB_MAX}); '
                             f'V1 verified at rest, so this is handled like a trip')
                why = self.pause(seg, 'Traceback' if crashed else 'auto-stop')
                if why:
                    return self.end(why)
            elif rc != 0:
                return self.end(f'segment {seg}: exit code {rc} without an auto-stop')
            else:
                t_end = self.io.now() + a.gap_s
                while self.io.now() < t_end and not self.stop_requested():
                    self.io.sleep(min(5, a.gap_s))
        return self.end('all segments done')

    def end(self, why):
        ok, txt = self.v1_at_rest()
        self.say(f'LOOP ENDED: {why}. Pauses {self.pauses}. Final readback: {txt}' + ('' if ok else '  !!! NOT AT REST'))
        self.io.notify(why, txt + ('' if ok else '  !!! NOT AT REST'))
        return why


def parse(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', required=True, help='output folder: logs, run CSVs, fe/ data, STOP file')
    p.add_argument('--freq', type=float, required=True)
    p.add_argument('--amp', type=float, required=True)
    p.add_argument('--levels', type=float, nargs='+', default=[1000, 4000], help='V_dc pattern, repeated (default 1000 4000)')
    p.add_argument('--steps', type=int, default=74, help='steps per segment (default 74 = 22.2 min, the tested arm length)')
    p.add_argument('--step-s', type=float, default=15)
    p.add_argument('--band', type=float, nargs=2, default=[28.5, 37.5])
    p.add_argument('--autostop', type=float, default=30.0)
    p.add_argument('--nseg', type=int, required=True)
    p.add_argument('--first', type=int, default=1, help='number of the first segment (to continue numbering)')
    p.add_argument('--gap-s', type=float, default=None, help='wait between segments (default 30 s live, 1 s dry)')
    p.add_argument('--poll-s', type=float, default=None, help='wait between pause checks (default 60 s live, 1 s dry)')
    p.add_argument('--min-sum', type=float, default=18.4,
                   help='refuse to start if LES_SUM is below this (default 18.4 = half of the 2026-12-23 level, 36.8)')
    p.add_argument('--no-outputs', dest='outputs', action='store_false',
                   help='leave V1\'s output switch off (acceptance test: nothing reaches the electrode)')
    p.add_argument('--no-fetch', dest='fetch', action='store_false', help='do not save fe h5 after each segment')
    p.add_argument('--live', action='store_true', help='run the segments live; needs Molly\'s go')
    p.add_argument('--sim-trip', type=int, default=None, help='dry runs only: treat this segment number as tripped')
    a = p.parse_args(argv)
    if a.live and a.sim_trip is not None:
        p.error('--sim-trip is for dry runs only')
    if a.steps % len(a.levels):
        p.error('--steps must be a multiple of the number of --levels')
    if a.amp > min(a.levels):
        p.error('amp must not exceed the lowest V_dc level (HV amp input must stay positive: dc >= amp)')
    a.gap_s = a.gap_s if a.gap_s is not None else (30 if a.live else 1)
    a.poll_s = a.poll_s if a.poll_s is not None else (60 if a.live else 1)
    a.out = os.path.abspath(a.out)
    return a


def main():
    a = parse()
    os.makedirs(a.out, exist_ok=True)
    why = Loop(a, RealIO(a)).run()
    sys.exit(0 if why == 'all segments done' else 1)


if __name__ == '__main__':
    main()
