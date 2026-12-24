"""Tests for charge_track_loop.Loop with a fake outside world (no EPICS, no NDS, no subprocess)."""
import charge_track_loop as ctl

REST = 'readback: V1_OFFSET 0.0, SW2R 768.0, EXCMON 0.0\n'
OK = '  watch: LES_PIT 28.5-37.5 Hz rms 3.10 counts (stop at 30)\n' + REST
TRIP = '  watch: LES_PIT 28.5-37.5 Hz rms 41.00 counts (stop at 30)\n!!! AUTOSTOP: LES_PIT too large. Stopping\n' + REST


class Fake:
    def __init__(self, segs, watch=None, sums=None, v1=None, stop_at=None):
        self.t = 0.0
        self.segs = list(segs)              # (rc, text) per segment run
        self.watch = list(watch or [])      # successive read_watch results (list or None); last one repeats
        self.sums = list(sums or [40.0])    # successive read_sum results; last one repeats
        self.v1 = list(v1 or [(0.0, 768.0, 0.0)])
        self.stop_at = stop_at or {}        # {'STOP': time} file appears at fake time
        self.ran = []
        self.free = 50.0
        self.notified = None

    def now(self): return self.t
    def sleep(self, s): self.t += s
    def exists(self, name): return name in self.stop_at and self.t >= self.stop_at[name]
    def _pop(self, lst): return lst.pop(0) if len(lst) > 1 else lst[0]
    def read_watch(self): return self._pop(self.watch)
    def read_sum(self): return self._pop(self.sums)
    def read_v1(self): return self._pop(self.v1)
    def fetch_segment(self, i, g0, g1): return 'fe (fake)'
    def disk_free_gb(self): return self.free
    def notify(self, why, readback): self.notified = (why, readback)
    def alert(self, what): self.alerts = getattr(self, 'alerts', []) + [what]
    def clear_stopped(self): self.cleared = True

    def run_segment(self, i):
        self.ran.append(i); self.t += getattr(self, 'seg_s', 1362)
        rc, text = self.segs.pop(0) if len(self.segs) > 1 else self.segs[0]
        return rc, text, 1e9 + self.t - getattr(self, 'seg_s', 1362), 1e9 + self.t


def run(fake, nseg=3, live=True):
    a = ctl.parse(['--out', '/tmp/x', '--freq', '33.05', '--amp', '800', '--nseg', str(nseg)] + (['--live'] if live else []))
    log = []
    why = ctl.Loop(a, fake, say=log.append).run()
    return why, log


def test_clean_run_does_all_segments():
    f = Fake([(0, OK)])
    why, log = run(f)
    assert why == 'all segments done' and f.ran == [1, 2, 3]


def test_trip_pauses_then_resumes_after_five_quiet_minutes():
    f = Fake([(0, OK), (3, TRIP), (0, OK)], watch=[[9, 9, 9], [5, 5, 5], [8, 8, 8], [5] * 3, [5] * 3, [5] * 3, [5] * 3, [4] * 3])
    why, log = run(f)
    assert why == 'all segments done' and f.ran == [1, 2, 3]
    checks = [l for l in log if 'pause check' in l]
    assert len(checks) == 8                      # a loud minute resets the count: 9, 5, 8, then five quiet in a row
    assert any('RESUME after pause 1' in l for l in log)


def test_repeated_trips_never_stop_the_run():
    f = Fake([(3, TRIP)], watch=[[3, 3, 3]])
    why, log = run(f, nseg=6)
    assert why == 'all segments done' and len(f.ran) == 6 and sum('RESUME' in l for l in log) == 6


def test_autostop_with_nonzero_exit_is_still_a_pause():
    f = Fake([(130, TRIP), (0, OK)], watch=[[3, 3, 3]])
    why, log = run(f, nseg=2)
    assert why == 'all segments done'


def test_long_pause_writes_a_note_and_keeps_waiting():
    f = Fake([(3, TRIP), (0, OK)], watch=[[9, 9, 9]] * 130 + [[3, 3, 3]])
    why, log = run(f, nseg=2)
    assert why == 'all segments done' and any('NOTE: pause 1 has lasted 2 h' in l for l in log)


TB = 'Traceback (most recent call last):\n  nds error\n'


def test_traceback_with_v1_not_at_rest_stops_at_once():
    f = Fake([(1, TB)], v1=[(0.0, 768.0, 0.0), (4000.0, 1792.0, 0.0)], watch=[[3, 3, 3]])
    why, log = run(f)
    assert 'NOT AT REST' in why and f.ran == [1] and not any('PAUSE' in l for l in log)


def test_not_safe_text_with_v1_driven_by_caget_stops():
    f = Fake([(1, '!!! V1 NOT SAFE. By hand: ...\n')], v1=[(0.0, 768.0, 0.0), (4000.0, 1792.0, 800.0)], watch=[[3, 3, 3]])
    why, log = run(f)
    assert 'NOT AT REST' in why and f.ran == [1]


def test_v1_not_at_rest_stops_even_after_a_trip():
    f = Fake([(3, TRIP)], v1=[(0.0, 768.0, 0.0), (0.0, 1792.0, 0.0)], watch=[[3, 3, 3]])
    why, log = run(f)
    assert 'NOT AT REST' in why and f.ran == [1] and not any('PAUSE' in l for l in log)


def test_odd_ctr_probe_readback_line_never_stops_the_run():
    w = '  watch: LES_PIT 28.5-37.5 Hz rms 3.10 counts (stop at 30)\n'
    for text in (w + 'readback: V1_OFFSET 0.0, SW2R 768.0, EXCMON -0.0\n', w + 'readback: V1_OFFSET None, SW2R ?, EXCMON nan\n',
                 w + 'readback: V1_OFFSET 1000.0, SW2R 1792.0, EXCMON 0.0\n'):
        f = Fake([(0, text)])
        why, log = run(f)
        assert why == 'all segments done' and f.ran == [1, 2, 3] and not any('PAUSE' in l for l in log)
    assert any('carries on' in l for l in log)


def test_caget_unreadable_is_reread_until_it_answers():
    f = Fake([(0, OK)], v1=[(0.0, 768.0, 0.0)] + [(None, None, None)] * 40 + [(0.0, 768.0, 0.0)])
    why, log = run(f)
    assert why == 'all segments done' and f.ran == [1, 2, 3]
    assert any('could not be read by caget' in l for l in log)


def test_caget_unreadable_forever_ends_only_on_a_stop_file():
    f = Fake([(0, OK)], v1=[(0.0, 768.0, 0.0), (None, 768.0, 0.0)], stop_at={'STOP': 90000})
    why, log = run(f)
    assert 'STOP file while V1 could not be read' in why and f.ran == [1] and f.t >= 90000


def test_stop_file_between_segments():
    f = Fake([(0, OK)], stop_at={'STOP': 1500})
    why, log = run(f, nseg=5)
    assert 'STOP file' in why and f.ran == [1, 2]      # the file appears during segment 2, which finishes


def test_stop_file_during_pause():
    f = Fake([(3, TRIP)], watch=[[9, 9, 9]], stop_at={'STOP': 1362 + 200})
    why, log = run(f)
    assert why == 'STOP file during pause' and f.ran == [1]


def test_nds_unreadable_during_pause_never_stops_the_run():
    f = Fake([(3, TRIP), (0, OK)], watch=[[9, 9, 9]] + [None] * 95 + [[3, 3, 3]])
    why, log = run(f)
    assert why == 'all segments done' and f.ran == [1, 2, 3]
    assert sum('NOTE: NDS unreadable' in l for l in log) == 3 and any('readable again after 95' in l for l in log)


def test_nds_outage_of_29_minutes_is_survived():
    f = Fake([(3, TRIP), (0, OK)], watch=[None] * 29 + [[3, 3, 3]])
    why, log = run(f, nseg=2)
    assert why == 'all segments done' and any('NDS readable again after 29 failed reads' in l for l in log)


def test_nds_outage_between_segments_waits_then_carries_on():
    f = Fake([(0, OK)], sums=[40.0, 40.0] + [None] * 10 + [40.0])
    why, log = run(f, nseg=2)
    assert why == 'all segments done' and f.ran == [1, 2]


def test_stop_file_during_an_nds_outage():
    f = Fake([(0, OK)], sums=[40.0, 40.0, None], stop_at={'STOP': 1362 + 200})
    why, log = run(f, nseg=3)
    assert 'STOP file' in why and f.ran == [1]


def test_one_failed_read_is_retried():
    f = Fake([(3, TRIP), (0, OK)], watch=[None, None, [3, 3, 3]])
    why, log = run(f, nseg=2)
    assert why == 'all segments done'


def test_sim_trip_is_refused_with_live():
    import pytest
    with pytest.raises(SystemExit):
        ctl.parse(['--out', '/tmp/x', '--freq', '33.05', '--amp', '800', '--nseg', '1', '--sim-trip', '1', '--live'])


def test_dry_run_does_not_enforce_v1_at_rest():
    f = Fake([(0, OK)], v1=[(1000.0, 1792.0, 400.0)])
    why, log = run(f, nseg=2, live=False)
    assert why == 'all segments done' and f.ran == [1, 2]


def test_amp_above_lowest_level_is_refused():
    import pytest
    with pytest.raises(SystemExit):
        ctl.parse(['--out', '/tmp/x', '--freq', '33.05', '--amp', '1200', '--nseg', '1'])


# ---- review fixes 2026-12-23 ---------------------------------------------------------------------------------------
TRIP_OLD = ('  watch: LES_PIT 28.5-37.5 Hz rms 41.00 counts (stop at 30)\n!!! AUTOSTOP: LES_PIT too large. Stopping\n' + REST +
            'Traceback (most recent call last):\n  File "ctr_probe.py", line 369, in main\nKeyboardInterrupt\n')


def test_old_style_trip_with_keyboardinterrupt_traceback_is_a_pause_not_a_crash():
    f = Fake([(-2, TRIP_OLD)], watch=[[3, 3, 3]])
    why, log = run(f, nseg=5)                       # five real trips in a row: policy says never stop for that
    assert why == 'all segments done' and len(f.ran) == 5 and not any('Traceback in its log' in l for l in log)


def test_autostop_with_exit_0_and_v1_at_rest_is_handled_as_a_trip():
    f = Fake([(0, OK), (0, TRIP), (0, OK)], watch=[[3, 3, 3]])
    why, log = run(f)
    assert why == 'all segments done' and f.ran == [1, 2, 3]
    assert any('AUTOSTOP in its log but exit code 0' in l for l in log) and any('PAUSE 1' in l for l in log)


def test_low_disk_stops_before_the_segment():
    f = Fake([(0, OK)]); f.free = 4.0
    why, log = run(f)
    assert 'disk: 4.0 GB free' in why and f.ran == []


def test_one_bad_v1_read_is_retried():
    f = Fake([(0, OK)], v1=[(0.0, 768.0, 0.0), (None, None, None), (0.0, 768.0, 0.0)])
    why, log = run(f, nseg=2)
    assert why == 'all segments done' and sum('reading again' in l for l in log) == 1


def test_three_bad_v1_reads_stop():
    f = Fake([(0, OK)], v1=[(0.0, 768.0, 0.0), (0.0, 1792.0, 0.0)])
    why, log = run(f)
    assert 'NOT AT REST' in why and sum('reading again' in l for l in log) >= 2


def test_segment_command():
    base = ['--out', '/tmp/x', '--freq', '33.05', '--amp', '800', '--nseg', '1']
    c = ctl.segment_cmd(ctl.parse(base))
    assert '--enable-outputs' in c and '--live' not in c and c[c.index('--freq') + 1] == '33.05'
    assert c[c.index('--levels') + 1:c.index('--step-s')] == ['1000', '4000'] * 37
    assert c[c.index('--band') + 1:c.index('--band') + 3] == ['28.5', '37.5'] and c[c.index('--autostop') + 1] == '30'
    c = ctl.segment_cmd(ctl.parse(base + ['--live', '--no-outputs', '--autostop', '0.1', '--steps', '4']))
    assert '--enable-outputs' not in c and c[-1] == '--live' and c[c.index('--autostop') + 1] == '0.1'
    assert c[c.index('--levels') + 1:c.index('--step-s')] == ['1000', '4000'] * 2


def test_a_stale_stopped_file_is_cleared_at_launch():
    f = Fake([(0, OK)])
    run(f, nseg=1)
    assert f.cleared is True


def test_readback_negative_zero_counts_as_rest():
    import charge_track_loop as c
    assert c.probe_readback_at_rest('x\nreadback: V1_OFFSET 0.0, SW2R 768.0, EXCMON -0.0\n')
    assert c.probe_readback_at_rest(REST)
    assert not c.probe_readback_at_rest('readback: V1_OFFSET 0.0, SW2R 1792.0, EXCMON 0.0\n')
    assert not c.probe_readback_at_rest('readback: V1_OFFSET 1000.0, SW2R 768.0, EXCMON 0.0\n')
    assert not c.probe_readback_at_rest('readback: V1_OFFSET 0.0, SW2R 768.0, EXCMON 3.0\n')
    assert not c.probe_readback_at_rest('readback: V1_OFFSET None, SW2R 768.0, EXCMON 0.0\n')
    assert not c.probe_readback_at_rest('no line')


# ---- 2026-12-24 policy: only caget-confirmed V1 not at rest, a STOP file or the disk floor end the run ---------------
def test_failed_segments_wait_ten_minutes_and_never_end_the_run():
    for bad in ((1, TB), (1, OK), (1, TB + '!!! V1 NOT SAFE. By hand: ...\n'), (4, '!!! TIMEOUT: the run has lasted 1500 s\n' + REST),
                (-15, REST + '!!! LOOP: segment overran its expected length; SIGTERM sent\n')):
        f = Fake([bad], watch=[[3, 3, 3]])
        why, log = run(f, nseg=12)
        assert why == 'all segments done' and len(f.ran) == 12, bad
        assert sum('FAILED segment' in l for l in log) == 12
        assert sum('(failed segment)' in l for l in log) == 12          # the motion check follows every failed segment
        assert f.t >= 12 * (1362 + 600 + 4 * 60)              # ten minutes, then five quiet checks, after each failure
        assert len(f.alerts) == 3 and all(f'{n} segment(s) in a row' in x for n, x in zip((1, 3, 10), f.alerts))


def test_failure_count_resets_after_a_clean_segment():
    f = Fake([(1, TB), (1, TB), (0, OK), (1, TB), (1, TB), (0, OK)], watch=[[3, 3, 3]])
    why, log = run(f, nseg=6)
    assert why == 'all segments done' and len(f.ran) == 6 and len(f.alerts) == 2     # one alert per first failure


def test_stop_file_during_the_wait_after_a_failed_segment():
    f = Fake([(1, TB)], watch=[[3, 3, 3]], stop_at={'STOP': 1362 + 100})
    why, log = run(f, nseg=5)
    assert 'STOP file after failed segment 1' in why and f.ran == [1]


def test_lost_beam_before_a_segment_pauses_alerts_and_carries_on_when_it_is_back():
    f = Fake([(0, OK)], sums=[40.0] + [10.0] * 30 + [39.0])
    why, log = run(f, nseg=2)
    assert why == 'all segments done' and f.ran == [1, 2]
    assert any('BEAM LOST before segment 1' in l for l in log) and any('BEAM BACK' in l for l in log)
    assert 'BEAM LOST' in f.alerts[0] and 'beam back' in f.alerts[1]
    assert sum('LES_SUM low' in l for l in log) == 4          # four low minutes are waited out before it counts as lost


def test_two_low_minutes_are_not_a_lost_beam():
    f = Fake([(0, OK)], sums=[40.0, 10.0, 10.0, 39.0])
    why, log = run(f, nseg=1)
    assert why == 'all segments done' and sum('LES_SUM low' in l for l in log) == 2 and not getattr(f, 'alerts', [])


def test_lost_beam_during_a_motion_pause_waits_then_resumes():
    f = Fake([(3, TRIP), (0, OK)], watch=[[3, 3, 3]], sums=[40.0, 40.0] + [10.0] * 12 + [40.0])
    why, log = run(f, nseg=2)
    assert why == 'all segments done' and f.ran == [1, 2]
    assert any('BEAM LOST during pause 1' in l for l in log) and any('RESUME after pause 1' in l for l in log)


def test_lost_beam_forever_ends_only_on_a_stop_file():
    f = Fake([(0, OK)], sums=[40.0, 10.0], stop_at={'STOP': 200000})
    why, log = run(f, nseg=2)
    assert 'STOP file' in why and f.ran == [] and f.t >= 200000
    assert sum('NOTE: beam lost' in l for l in log) >= 20     # a note every 2 h


def test_low_sum_at_launch_waits_for_the_beam():
    f = Fake([(0, OK)], sums=[12.0, 12.0, 12.0, 30.0])
    why, log = run(f, nseg=1)
    assert why == 'all segments done' and f.ran == [1] and any('BEAM LOST at launch' in l for l in log)


def test_nds_unreadable_at_launch_waits_then_starts():
    f = Fake([(0, OK)], sums=[None] * 70 + [40.0])
    why, log = run(f, nseg=1)
    assert why == 'all segments done' and f.ran == [1] and sum('NOTE: NDS unreadable' in l for l in log) == 2


def test_nds_unreadable_forever_ends_only_on_a_stop_file():
    f = Fake([(0, OK)], sums=[40.0, None], stop_at={'STOP': 100000})
    why, log = run(f, nseg=2)
    assert 'STOP file' in why and 'BEAM' not in ' '.join(log) and f.ran == [] and f.t >= 100000


def test_v1_not_at_rest_at_launch_stops():
    f = Fake([(0, OK)], v1=[(4000.0, 1792.0, 800.0)])
    why, log = run(f)
    assert 'NOT AT REST at launch' in why and f.ran == []


def test_every_end_writes_a_notice():
    f = Fake([(0, OK)], v1=[(0.0, 768.0, 0.0), (0.0, 1792.0, 0.0)])
    why, log = run(f)
    assert f.notified is not None and 'NOT AT REST' in f.notified[0] and 'SW2R 1792.0' in f.notified[1]
    f = Fake([(0, OK)])
    run(f)
    assert f.notified[0] == 'all segments done'


def test_only_three_kinds_of_end_exist():
    import inspect, re
    src = inspect.getsource(ctl.Loop)
    ends = re.findall(r"self\.end\(f?['\"]([^'\"{]*)", src)
    assert ends and all(e.startswith(('STOP', 'V1 NOT AT REST', 'disk', 'all segments done')) for e in ends), ends
    assert 'TB_MAX' not in src and 'LES lost' not in src


# ---- review fixes to 110d38d --------------------------------------------------------------------------------------
def test_segment_that_never_ran_is_a_failed_segment_not_a_33_second_spin():
    refused = 'ctr_probe kelvin ...\nrefusing:\n  V1_GAIN is 0.0, expected 1\n'            # ctr_probe preflight: exit 0, no readback
    f = Fake([(0, refused)], watch=[[3, 3, 3]])
    f.seg_s = 3
    why, log = run(f, nseg=6)
    assert why == 'all segments done' and sum('it never ran' in l for l in log) == 6
    assert f.t >= 6 * 600 and f.alerts and 'never ran' in f.alerts[0]


def test_partial_caget_showing_a_driven_value_is_not_at_rest():
    for v in ((4000.0, None, None), (None, 1792.0, None), (None, None, 800.0), (0.0, 1792.0, None)):
        f = Fake([(0, OK)], v1=[(0.0, 768.0, 0.0), v])
        why, log = run(f)
        assert 'NOT AT REST' in why and f.ran == [1], v


def test_partial_caget_with_nothing_against_rest_waits_and_alerts():
    f = Fake([(0, OK)], v1=[(0.0, 768.0, 0.0)] + [(0.0, None, 0.0)] * 5 + [(0.0, 768.0, 0.0)])
    why, log = run(f, nseg=1)
    assert why == 'all segments done' and len(f.alerts) == 1 and 'cannot be read by caget' in f.alerts[0]


def test_autostop_with_exit_0_writes_an_alert():
    f = Fake([(0, TRIP), (0, OK)], watch=[[3, 3, 3]])
    why, log = run(f, nseg=2)
    assert why == 'all segments done' and len(f.alerts) == 1 and 'AUTOSTOP in its log but exit code 0' in f.alerts[0]


def test_loop_sigterm_after_a_stuck_autostop_is_a_trip_with_an_alert():
    text = TRIP + '!!! LOOP: AUTOSTOP did not stop the segment within 60 s; SIGTERM sent\n'
    f = Fake([(130, text), (0, OK)], watch=[[3, 3, 3]])
    why, log = run(f, nseg=2)
    assert why == 'all segments done' and any('PAUSE 1' in l and 'auto-stop' in l for l in log)
    assert 'the loop had to SIGTERM it' in f.alerts[0] and not any('FAILED' in l for l in log)


def test_nds_outage_alerts_once_at_the_first_note_and_if_v1_is_not_at_rest():
    f = Fake([(3, TRIP), (0, OK)], watch=[[9, 9, 9]] + [None] * 95 + [[3, 3, 3]])
    why, log = run(f, nseg=2)
    assert why == 'all segments done' and len(f.alerts) == 1 and 'NDS unreadable for 30 min' in f.alerts[0]
    f = Fake([(3, TRIP), (0, OK)], watch=[[9, 9, 9]] + [None] * 35 + [[3, 3, 3]], v1=[(0.0, 768.0, 0.0)] * 2 + [(0.0, 1792.0, 0.0)] * 3 + [(0.0, 768.0, 0.0)])
    why, log = run(f, nseg=2)
    assert any('V1 NOT AT REST while waiting for NDS' in x for x in f.alerts)


def test_real_run_segment_sigterms_a_segment_that_drives_on_after_autostop(tmp_path, monkeypatch):
    import sys, types
    child = ("import signal, sys, time\n"
             "signal.signal(signal.SIGTERM, lambda *a: (print('teardown', flush=True), sys.exit(130)))\n"
             "print('!!! AUTOSTOP: LES_PIT too large', flush=True)\n"
             "time.sleep(120)\n")
    monkeypatch.setattr(ctl, 'segment_cmd', lambda a: [sys.executable, '-u', '-c', child])
    monkeypatch.setattr(ctl, 'AUTOSTOP_GRACE_S', 2)
    a = types.SimpleNamespace(out=str(tmp_path), live=True, steps=4, step_s=15, sim_trip=None, band=[28.5, 37.5])
    io = ctl.RealIO(a)
    monkeypatch.setattr(io, '_gps_or_nan', lambda: 0.0)
    t0 = ctl.time.time()
    rc, text, g0, g1 = io.run_segment(1)
    assert rc == 130 and 'teardown' in text and '!!! LOOP: AUTOSTOP did not stop the segment' in text
    assert ctl.time.time() - t0 < 30


def test_real_alert_appends_to_alert_txt_and_never_writes_stopped_txt(tmp_path):
    import types
    io = ctl.RealIO(types.SimpleNamespace(out=str(tmp_path), live=False, band=[28.5, 37.5]))
    io.alert('one'); io.alert('two')
    lines = (tmp_path / 'ALERT.txt').read_text().splitlines()
    assert len(lines) == 2 and lines[0].endswith(' one') and not (tmp_path / 'STOPPED.txt').exists()
