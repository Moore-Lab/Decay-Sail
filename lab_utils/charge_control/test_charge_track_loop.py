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
    def clear_stopped(self): self.cleared = True

    def run_segment(self, i):
        self.ran.append(i); self.t += 1362
        rc, text = self.segs.pop(0) if len(self.segs) > 1 else self.segs[0]
        return rc, text, 1e9 + self.t - 1362, 1e9 + self.t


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


def test_nonzero_exit_without_autostop_stops():
    f = Fake([(0, OK), (1, OK)])
    why, log = run(f)
    assert 'exit code 1 without an auto-stop' in why and f.ran == [1, 2]


TB = 'Traceback (most recent call last):\n  nds error\n'


def test_one_traceback_with_v1_at_rest_pauses_then_resumes():
    f = Fake([(0, OK), (1, TB), (0, OK)], watch=[[3, 3, 3]])        # no readback line, non-zero exit: still a pause
    why, log = run(f)
    assert why == 'all segments done' and f.ran == [1, 2, 3]
    assert any('PAUSE 1 after segment 2 (Traceback)' in l for l in log) and any('RESUME' in l for l in log)


def test_three_tracebacks_in_a_row_stop():
    f = Fake([(1, TB)], watch=[[3, 3, 3]])
    why, log = run(f, nseg=10)
    assert '3 segments in a row ended in a Traceback' in why and f.ran == [1, 2, 3]


def test_traceback_count_resets_after_a_clean_segment():
    f = Fake([(1, TB), (1, TB), (0, OK), (1, TB), (1, TB), (0, OK)], watch=[[3, 3, 3]])
    why, log = run(f, nseg=6)
    assert why == 'all segments done' and len(f.ran) == 6


def test_traceback_with_v1_not_at_rest_stops_at_once():
    f = Fake([(1, TB)], v1=[(0.0, 768.0, 0.0), (4000.0, 1792.0, 0.0)], watch=[[3, 3, 3]])
    why, log = run(f)
    assert 'NOT AT REST' in why and f.ran == [1] and not any('PAUSE' in l for l in log)


def test_not_safe_stops_even_with_a_traceback():
    f = Fake([(1, TB + '!!! V1 NOT SAFE. By hand: ...\n')], watch=[[3, 3, 3]])
    why, log = run(f)
    assert 'NOT SAFE' in why and f.ran == [1]


def test_v1_not_at_rest_stops_even_after_a_trip():
    f = Fake([(3, TRIP)], v1=[(0.0, 768.0, 0.0), (0.0, 1792.0, 0.0)], watch=[[3, 3, 3]])
    why, log = run(f)
    assert 'NOT AT REST' in why and f.ran == [1] and not any('PAUSE' in l for l in log)


def test_missing_ctr_probe_readback_line_stops_a_live_run():
    f = Fake([(0, '  watch: LES_PIT 28.5-37.5 Hz rms 3.10 counts (stop at 30)\n')])
    why, log = run(f)
    assert 'readback line' in why


def test_stop_file_between_segments():
    f = Fake([(0, OK)], stop_at={'STOP': 1500})
    why, log = run(f, nseg=5)
    assert 'STOP file' in why and f.ran == [1, 2]      # the file appears during segment 2, which finishes


def test_stop_file_during_pause():
    f = Fake([(3, TRIP)], watch=[[9, 9, 9]], stop_at={'STOP': 1362 + 200})
    why, log = run(f)
    assert why == 'STOP file during pause' and f.ran == [1]


def test_nds_unreadable_during_pause_stops_only_after_30_tries():
    f = Fake([(3, TRIP)], watch=[[9, 9, 9], None])
    why, log = run(f)
    assert 'NDS unreadable for 30 consecutive reads (30 min)' in why
    assert sum('NDS read failed' in l for l in log) == 30


def test_nds_outage_of_29_minutes_is_survived():
    f = Fake([(3, TRIP), (0, OK)], watch=[None] * 29 + [[3, 3, 3]])
    why, log = run(f, nseg=2)
    assert why == 'all segments done' and any('NDS readable again after 29 failed reads' in l for l in log)


def test_nds_outage_between_segments_waits_then_carries_on():
    f = Fake([(0, OK)], sums=[40.0, 40.0] + [None] * 10 + [40.0])
    why, log = run(f, nseg=2)
    assert why == 'all segments done' and f.ran == [1, 2]


def test_nds_outage_is_not_called_a_lost_beam():
    f = Fake([(0, OK)], sums=[40.0, None])
    why, log = run(f, nseg=2)
    assert 'NDS unreadable' in why and 'LES lost' not in why and f.ran == []


def test_stop_file_during_an_nds_outage():
    f = Fake([(0, OK)], sums=[40.0, 40.0, None], stop_at={'STOP': 1362 + 200})
    why, log = run(f, nseg=3)
    assert 'STOP file' in why and f.ran == [1]


def test_one_failed_read_is_retried():
    f = Fake([(3, TRIP), (0, OK)], watch=[None, None, [3, 3, 3]])
    why, log = run(f, nseg=2)
    assert why == 'all segments done'


def test_sum_below_half_for_five_minutes_stops_during_pause():
    f = Fake([(3, TRIP)], watch=[[9, 9, 9]], sums=[40.0, 40.0, 10.0])
    why, log = run(f)
    assert 'LES_SUM 10.00 below 0.5 x launch value 40.00' in why


def test_sum_low_before_a_segment_waits_then_stops_or_recovers():
    f = Fake([(0, OK)], sums=[40.0, 10.0, 10.0, 39.0])           # recovers after two low minutes
    why, log = run(f, nseg=1)
    assert why == 'all segments done' and sum('LES_SUM low' in l for l in log) == 2
    f = Fake([(0, OK)], sums=[40.0, 10.0])                        # never recovers
    why, log = run(f, nseg=1)
    assert 'LES lost' in why and f.ran == []


def test_no_sum_at_launch_stops_before_any_segment():
    f = Fake([(0, OK)], sums=[None])
    why, log = run(f)
    assert 'at launch' in why and f.ran == []


def test_v1_not_at_rest_at_launch_stops():
    f = Fake([(0, OK)], v1=[(1000.0, 1792.0, 0.0)])
    why, log = run(f)
    assert why == 'V1 not at rest at launch' and f.ran == []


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


def test_autostop_with_exit_0_means_the_stop_failed_and_ends_the_run():
    f = Fake([(0, OK), (0, TRIP)], watch=[[3, 3, 3]])
    why, log = run(f)
    assert 'did not stop' in why and f.ran == [1, 2] and not any('PAUSE' in l for l in log)


def test_overrun_or_timeout_is_counted_like_a_traceback():
    f = Fake([(4, '!!! TIMEOUT: the run has lasted 1500 s\n' + REST), (0, OK)], watch=[[3, 3, 3]])
    why, log = run(f, nseg=2)
    assert why == 'all segments done' and any('overran its time limit' in l for l in log)
    f = Fake([(-15, REST + '!!! LOOP: segment overran its expected length; SIGTERM sent\n')], watch=[[3, 3, 3]])
    why, log = run(f, nseg=9)
    assert '3 segments in a row' in why and f.ran == [1, 2, 3]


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


def test_low_sum_at_launch_refuses_to_start():
    f = Fake([(0, OK)], sums=[12.0])
    why, log = run(f)
    assert '--min-sum' in why and f.ran == []


def test_every_end_writes_a_notice():
    f = Fake([(1, OK)])
    why, log = run(f)
    assert f.notified is not None and 'exit code 1' in f.notified[0] and 'V1_OFFSET 0.0' in f.notified[1]
    f = Fake([(0, OK)])
    run(f)
    assert f.notified[0] == 'all segments done'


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
