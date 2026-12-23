"""Tests for the stop paths of ctr_probe.py that need no hardware: the auto-stop must interrupt the main thread even when
the process inherited SIGINT ignored (background launch), a dead NDS must not kill the watcher, and a teardown must not
be stopped by a print that fails."""
import os
import signal
import subprocess
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))

# child: fake NDS giving a large 33.5 Hz line, real ctr_probe.watch + install_signals, main thread asleep like a V_dc step
CHILD = textwrap.dedent('''
    import sys, time, types, threading, signal
    import numpy as np
    sys.path.insert(0, %r)
    MODE = sys.argv[1]
    class Buf:
        sample_rate = 1024.0
        data = (%s * np.sin(2 * np.pi * 33.5 * np.arange(8 * 1024) / 1024.0)).astype('float32')
    class Conn:
        def fetch(self, a, b, chans):
            if MODE == 'ndsdown':
                raise RuntimeError('nds down')
            return [Buf()]
    def connection(host, port):
        if MODE == 'noconnect':
            raise RuntimeError('connection refused')
        return Conn()
    sys.modules['nds2'] = types.SimpleNamespace(connection=connection)
    import ctr_probe as c
    c.fe_gps = lambda: 1482100000.0
    c.NOREAD_S = 3
    print('SIGINT at start:', signal.getsignal(signal.SIGINT), flush=True)
    if MODE != 'nofix':
        c.install_signals()
    stopper = threading.Event()
    threading.Thread(target=c.watch, args=(stopper, True, 10.0, (33.0, 35.0)), daemon=True).start()
    t0 = time.time()
    try:
        time.sleep(25)
        print('NOT INTERRUPTED', flush=True)
    except KeyboardInterrupt:
        print(f'INTERRUPTED after {time.time() - t0:.1f} s, tripped={c.TRIPPED.is_set()}', flush=True)
''')


def child(mode, amp='100.0', ignore_sigint=True):
    pre = (lambda: signal.signal(signal.SIGINT, signal.SIG_IGN)) if ignore_sigint else None
    r = subprocess.run([sys.executable, '-c', CHILD % (HERE, amp), mode], capture_output=True, text=True, timeout=60,
                       preexec_fn=pre)
    return r.stdout + r.stderr


def test_autostop_interrupts_main_thread_when_sigint_was_inherited_ignored():
    out = child('trip')
    assert 'SIGINT at start: 1' in out or 'SIG_IGN' in out          # the bad condition really is present
    assert '!!! AUTOSTOP: LES_PIT too large' in out
    assert 'INTERRUPTED after' in out and 'tripped=True' in out
    assert float(out.split('INTERRUPTED after ')[1].split(' s')[0]) < 12   # two readings 5 s apart, then at once


def test_without_the_fix_an_ignored_sigint_swallows_the_stop():
    out = child('nofix')            # documents the 2026-12-23 fault: the watcher fires, nothing stops
    assert '!!! AUTOSTOP' in out and 'NOT INTERRUPTED' in out


def test_autostop_interrupts_when_launched_normally():
    out = child('trip', ignore_sigint=False)
    assert 'INTERRUPTED after' in out and 'tripped=True' in out


def test_quiet_les_does_not_trip():
    out = child('trip', amp='1.0')
    assert 'NOT INTERRUPTED' in out and 'AUTOSTOP' not in out


def test_nds_refusing_connections_trips_after_noread_instead_of_killing_the_watcher():
    out = child('noconnect')
    assert 'watch: LES read failed' in out and 'no LES reading for 3 s' in out and 'INTERRUPTED after' in out


def test_nds_fetch_errors_trip_after_noread():
    out = child('ndsdown')
    assert 'no LES reading for 3 s' in out and 'INTERRUPTED after' in out


def test_say_never_raises_with_a_closed_stdout(monkeypatch):
    sys.path.insert(0, HERE)
    import ctr_probe as c

    class Broken:
        def write(self, s):
            raise OSError(28, 'No space left on device')

        def flush(self):
            raise OSError(28, 'No space left on device')
    monkeypatch.setattr(sys, 'stdout', Broken())
    c.say('x')                                  # must not raise
    c.put('Y1:RDS-OUTS_V1_OFFSET', 0, False)    # dry put: only prints; must not raise
    c.log(Broken(), 'vdc 0', False)             # a log file on a full disk must not raise either


def test_with_timeout_raises_on_a_hung_call():
    sys.path.insert(0, HERE)
    import time
    import pytest
    import ctr_probe as c
    with pytest.raises(TimeoutError):
        c.with_timeout(lambda: time.sleep(5), 0.3)
    assert c.with_timeout(lambda: 7, 1) == 7
    with pytest.raises(ValueError):
        c.with_timeout(lambda: (_ for _ in ()).throw(ValueError('x')), 1)


def test_second_stop_signal_is_silent():
    sys.path.insert(0, HERE)
    import pytest
    import ctr_probe as c
    c.STOPPING.clear()
    with pytest.raises(KeyboardInterrupt):
        c.stop_signal(signal.SIGTERM, None)
    assert c.stop_signal(signal.SIGINT, None) is None       # no second KeyboardInterrupt into the teardown
    c.STOPPING.clear()
