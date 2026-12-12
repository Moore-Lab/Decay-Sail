#!/usr/bin/env python3
"""Feed the y1rds governor block (lab_utils/rcg/govern.c) from the live tracker. DRAFT, branch cgov, 2026-12-12; not run on
hardware. Needs the model change in lab_utils/rcg/GOVERN_EDITS.md built. Plan: y1rds_model_change_commutation.md (revision
2026-12-11), DECISIONS 2026-12-11.

    python3 govern_feed.py run [--enable] [--enable-outputs] [--ftarget 1.0] [--level 3200] [--lead 0.03,0.03]
                               [--duration 600] [--port 5005] [--outdir DIR] [--live]
    python3 govern_feed.py stop --live          # ENABLE 0 (the block ramps to 0 in 0.25 s and stays off)
    python3 govern_feed.py selftest             # Mac: this script's loop -> mock front end -> the compiled govern.c -> rotor sim

Tracker as for brake_offsets.py (one UDP datagram per frame, "k,host_time,angle_deg,ncc"):
    python3 camera_utils/tracking/live_blob_track.py --centre 117.5,165.1 --publish 127.0.0.1:5005 --outdir DIR

WHAT IT SENDS. For each 2nd frame (25/s): a quadratic fit of the last 8 frames, timed by frame index x 20 ms, evaluated at the
newest frame: THETA (unwrapped deg), OMEGA (deg/s), ALPHA (deg/s^2). Written in this order:
    GOV_TFRAME = the frame's time on worker2's clock (s since this run started + 1000), then THETA, OMEGA, ALPHA, then
    GOV_SEQ = TFRAME + THETA + OMEGA + ALPHA.
The block takes a sample only when SEQ matches that sum of the four values it holds (a burst split by the 8 Hz intake, a late
channel or a lost write is skipped, not mixed).
Frame time = (earliest arrival line over the last 60 s) + 20 ms x frame index: free of host receive jitter and of the bunching
after a tracker stall (U18 2026-11-12). The delay from exposure to that line is fixed and invisible to the block; --lead covers
it (plan step 5 calibrates it per direction).

HANDOVER (the block's levels and V{n}_OFFSET add in the same sum). The block only holds/raises a rate the rotor already has
(>= --fmin along --dir). Spin up first with brake_offsets.py --spin-to 0.6 --stop-on-target 3 (it zeroes its offsets and
coasts), then start this within a few seconds. This script:
  - refuses to start if any V{n}_OFFSET is non-zero, the oscillator is on, an input/OFFSET bit is off, LES/MON is not
    isolated (voltage_steps.preflight), or the block reports a model without the GOV channels;
  - while enabled, sets ENABLE 0 and stops if any V{n}_OFFSET becomes non-zero (something else is driving).
SAFETY: ENABLE 0 and stop on: --duration; Ctrl-C/SIGTERM/SIGHUP; no fresh frame for --stale s; ncc < --ncc-min for 5 frames;
|w| > --w-cap for 3 frames (the block also trips at WCAP); the block reports tripped (STATE bit 2). If this script dies without
its finally, SEQ stops changing and the block's watchdog (WDOG_S) ramps to 0 and latches. Outputs: only with --enable-outputs
(sw2 | 1024 by bit, restored by bit; a whole SW2 word is never written). Without --enable the block computes and reports
(GOV_THP/FMEAN/STATE) but outputs 0: the step 4 outputs-off test. --live is required for any write.
Log: one row per frame -> OUTDIR/govern_<host>.csv; block monitors every 0.25 s in the same file (rows starting 'M,').
"""
import argparse
import math
import os
import signal
import socket
import sys
import time
from collections import deque

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voltage_steps as vs  # noqa: E402
import brake_offsets as bo  # noqa: E402

PREFIX, CHANS = vs.PREFIX, vs.CHANS
G = PREFIX + '_GOV_'
G2_MAP = dict(const=0.0022, c8=0.085, s8=-0.0898, c16=-0.58, s16=0.0043)      # analysis/spinup_g2_20261203/pushmap_g2.json
G2_SHIFT = (0.0, -15.0, 15.0)
KPUSH_G2 = -0.3548 / -0.58          # rad/s^2 per g1 unit at 1600 counts (pushmap_g2.json coef_rad_s2_at_1600 / coef)
FRAME_DT = 0.02                     # camera isochronous at 50 fps (brake_offsets, U18)


def trap_coef_file(path):
    """[C1, S1, .., C4, S4] rad/s^2 from a trap table JSON (theta_deg, acc), as analysis/spinup_g2_20261203/trap_postknock_*.json."""
    import json
    d = json.load(open(path)); th = np.arange(0.0, 360.0, 0.5)
    a = np.interp(th, d['theta_deg'], d['acc'], period=360.0); a = a - a.mean(); out = []
    for n in range(1, 5):
        out += [2 * float(np.mean(a * np.cos(n * np.radians(th)))), 2 * float(np.mean(a * np.sin(n * np.radians(th))))]
    return out


def settings(a):
    """Block settings (channel suffix -> value), all but ENABLE."""
    s = dict(DIR=a.dir, FTARGET=a.ftarget, LEVEL=a.level, PBAND=a.pband, LEADP=a.lead[0], LEADN=a.lead[1], WDOG_S=a.wdog,
             FMIN=a.fmin, WCAP=a.w_cap, MINPUSH=a.min_push, MAP_K0=G2_MAP['const'], MAP_C8=G2_MAP['c8'], MAP_S8=G2_MAP['s8'],
             MAP_C16=G2_MAP['c16'], MAP_S16=G2_MAP['s16'], SHIFT_A=G2_SHIFT[0], SHIFT_B=G2_SHIFT[1], SHIFT_C=G2_SHIFT[2],
             MODEL_ON=1 if a.model else 0, KPUSH=a.kpush * KPUSH_G2)
    tc = trap_coef_file(a.trap) if a.model else [0.0] * 8
    for n in range(4):
        s[f'TRAP_C{n + 1}'], s[f'TRAP_S{n + 1}'] = tc[2 * n], tc[2 * n + 1]
    return s


class FrameClock:
    """Frame time on worker2's clock = earliest arrival line over the last `win` s + FRAME_DT x frame index."""
    def __init__(self, win=60.0):
        self.q = deque(); self.win = win

    def add(self, k, ht):
        self.q.append((ht, ht - FRAME_DT * k))
        while self.q and ht - self.q[0][0] > self.win:
            self.q.popleft()
        return min(x[1] for x in self.q) + FRAME_DT * k


def fit(hist_k):
    """Quadratic over the frames in hist_k [(k, unwrapped angle)], timed by frame index, at the newest frame."""
    k0 = hist_k[-1][0]
    p = np.polyfit([(h[0] - k0) * FRAME_DT for h in hist_k], [h[1] for h in hist_k], 2)
    return float(p[2]), float(p[1]), float(2 * p[0])


def cmd_stop(a, ep=None):
    if not a.live:
        print('  dry: would write', G + 'ENABLE = 0'); return 0
    ep = ep or vs.Epics(); ep.put(G + 'ENABLE', 0); print('  ', G + 'ENABLE = 0'); return 0


def cmd_run(a, ep=None, src=None):
    s = settings(a)
    print('=' * 72)
    print(f'  govern_feed: target {a.ftarget:g} Hz dir {a.dir:+d}, level {a.level:g}, PBAND {a.pband:g}, LEAD {a.lead[0]:g}/'
          f'{a.lead[1]:g} s, FMIN {a.fmin:g} Hz, WCAP {a.w_cap:g} deg/s, model {"ON (" + os.path.basename(a.trap) + ")" if a.model else "OFF"}; '
          f'{"ENABLE" if a.enable else "NOT enabled (block computes, outputs 0)"}; outputs '
          f'{"ON" if a.enable_outputs else "OFF"}; {"LIVE" if a.live else "DRY"}; up to {a.duration:g} s')
    print('=' * 72)
    if a.enable_outputs and not a.enable:
        print('! --enable-outputs without --enable does nothing useful; refusing (say which you mean).'); return 1
    if not a.live:
        for k, v in s.items():
            print(f'    {G}{k} = {v:.6g}')
        print('  dry: nothing written. Start the tracker (--publish 127.0.0.1:%d), then add --live.' % a.port); return 0
    ep = ep or vs.Epics()
    no = vs.preflight(ep, [dict(block=0, pattern='govern', rate=8.0, step=0, t=0.0, V2=0.0, V4=0.0, V3=0.0)])
    st0 = ep.get(G + 'STATE')
    if st0 is None:
        no.append(f'{G}STATE does not answer: is the y1rds model with the GOV block (GOVERN_EDITS.md) running?')
    if no:
        print('! refusing:\n    ' + '\n    '.join(no)); return 1
    if src is None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); sock.bind(('127.0.0.1', a.port)); sock.settimeout(0.05)

        def src():
            try:
                k, ht, ang, ncc = sock.recv(256).decode().split(',')
                return int(k), float(ht), float(ang), float(ncc)
            except socket.timeout:
                return None
    os.makedirs(a.outdir, exist_ok=True)
    fn = os.path.join(a.outdir, f'govern_{int(ep.now())}.csv')
    log = open(fn, 'w', buffering=1)
    log.write('# govern_feed.py ' + ' '.join(sys.argv[1:]) + '\n# settings ' + repr(s) + '\n')
    log.write('host_t,frame,frame_t,angle,ncc,theta,omega,alpha,tframe,sent\n')
    log.write('# M,host_t,THP,FMEAN,STATE,GAIN,V2_OFFSET,V4_OFFSET,V3_OFFSET\n')
    sw2_before = {n: int(ep.get(f'{PREFIX}_V{n}_SW2R') or 0) for n in CHANS}
    fc = FrameClock(); hist_k = []; low_ncc = 0; over_cap = 0; nfr = 0; reason = 'duration'
    TT = bo.TurnTimer(a.dir); enabled = False; last_mon = -1.0; tf0 = None

    def killed(signum, frame):
        for sg in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
            signal.signal(sg, signal.SIG_IGN)
        raise KeyboardInterrupt(signal.Signals(signum).name)
    for sg in (signal.SIGTERM, signal.SIGHUP):
        try:
            signal.signal(sg, killed)
        except ValueError:          # not the main thread (selftest)
            pass
    try:
        ep.put(G + 'ENABLE', 0)
        for k_, v_ in s.items():
            ep.put(G + k_, v_, wait=False)
        ep.flush()
        for _ in range(1000):                          # drop frames queued during preflight
            m0 = src()
            if m0 is None or ep.now() - m0[1] < 0.1:
                break
        t0 = ep.now(); last_frame = t0
        while True:
            m = src(); now = ep.now()
            if now - t0 >= a.duration:
                reason = 'duration'; break
            if m is None:
                if now - last_frame > a.stale:
                    reason = f'no fresh angle for {a.stale} s'; break
                continue
            k, ht, ang, ncc = m
            if now - ht > a.stale:
                if now - last_frame > a.stale:
                    reason = f'frames older than {a.stale} s'; break
                continue
            last_frame = now
            low_ncc = low_ncc + 1 if ncc < a.ncc_min else 0
            if low_ncc >= 5:
                reason = f'ncc < {a.ncc_min} for 5 frames'; break
            ang_u = ang if not hist_k else bo.unwrap_to(hist_k[-1][1], ang)
            hist_k.append((k, ang_u)); hist_k = hist_k[-8:]
            tf = fc.add(k, ht); nfr += 1
            if tf0 is None:
                tf0 = tf
            r_new = TT.add(k, ang_u)
            row = f'{now:.6f},{k},{ht:.6f},{ang:.3f},{ncc:.3f}'
            if len(hist_k) >= 5:
                th, w, al = fit(hist_k)
                over_cap = over_cap + 1 if abs(w) > a.w_cap else 0
                if over_cap >= 3:
                    reason = f'speed {w:.0f} deg/s above --w-cap {a.w_cap:g} (3 frames running)'; break
                sent = 0
                if nfr % a.every == 0:
                    tfv = tf - tf0 + 1000.0                 # relative: small numbers keep full precision in the records
                    ep.put(G + 'TFRAME', tfv, wait=False); ep.put(G + 'THETA', th, wait=False)
                    ep.put(G + 'OMEGA', w, wait=False); ep.put(G + 'ALPHA', al, wait=False)
                    ep.put(G + 'SEQ', tfv + th + w + al, wait=False); ep.flush(); sent = 1
                    if a.enable and not enabled and now - t0 >= a.warm:
                        bad = {k_: (v_, ep.get(G + k_)) for k_, v_ in s.items()}
                        bad = {k_: v_ for k_, v_ in bad.items() if v_[1] is None or abs(v_[1] - v_[0]) > 1e-6 * (1 + abs(v_[0]))}
                        if bad:
                            reason = f'settings did not read back (wanted, read): {bad}'; break
                        ep.put(G + 'ENABLE', 1); enabled = True
                        if a.enable_outputs:
                            for n in CHANS:
                                if not sw2_before[n] & vs.SW2_OUTPUT_ON:
                                    ep.put(f'{PREFIX}_V{n}_SW2S', sw2_before[n] | vs.SW2_OUTPUT_ON)
                        print(f'  enabled at {now - t0:.1f} s' + (' (outputs on)' if a.enable_outputs else ' (outputs off)'))
                row += f',{th:.3f},{w:.2f},{al:.1f},{tf:.4f},{sent}'
            else:
                row += ',,,,,0'
            log.write(row + (f',turn_rate={r_new:.4f}' if r_new else '') + '\n')
            if now - last_mon >= 0.25:
                last_mon = now
                mon = [ep.get(G + c) for c in ('THP', 'FMEAN', 'STATE', 'GAIN')] + [ep.get(f'{PREFIX}_V{n}_OFFSET') for n in CHANS]
                log.write('M,%.6f,' % now + ','.join('' if v is None else f'{v:.4f}' for v in mon) + '\n')
                stt = int(mon[2] or 0)
                if enabled and stt & 2:
                    reason = f'block tripped (STATE {stt}: 4 watchdog, 8 speed cap)'; break
                if enabled and any(v is None or abs(v) > 1 for v in mon[4:]):
                    reason = f'an offset is non-zero ({mon[4:]}): something else is driving'; break
    except KeyboardInterrupt as e:
        reason = f'killed ({e})' if str(e) else 'Ctrl-C'
    except Exception as e:
        reason = f'error: {e!r}'
    finally:
        ep.put(G + 'ENABLE', 0); ep.flush(); ep.sleep(0.5)          # gain ramps to 0 in 0.25 s
        if a.enable_outputs:
            for n in CHANS:
                sw2 = int(ep.get(f'{PREFIX}_V{n}_SW2R') or 0)
                want = (sw2 & ~vs.SW2_OUTPUT_ON) | (sw2_before[n] & vs.SW2_OUTPUT_ON)
                if want != sw2:
                    ep.put(f'{PREFIX}_V{n}_SW2S', want)
        rates = TT.rates[-5:]
        print(f'\n  stop: {reason}; last turn rates {[round(x, 4) for x in rates]}; ENABLE 0; log -> {fn}')
        log.write(f'# stop: {reason}\n'); log.close()
    return 0 if reason in ('duration', 'Ctrl-C') else 2


# ------------------------------------------------------------------------------------------- selftest
def selftest():
    """This script's loop against a mock front end that holds the compiled govern.c (8 Hz intake per channel, FE clock 1.23 ms/s
    fast) and the rotor sim of analysis/spinup_g2_20261203 (trap M4, push k 0.7). Virtual time. Mac only (needs cc, the repo)."""
    import contextlib, io, types
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, 'rcg'))
    os.environ.setdefault('ALT_LAB_UTILS', here)
    import test_govern as T
    r = T.build()
    if r.returncode:
        print(r.stderr); return 1
    S = T.S; S.B.set_map('g2')
    ok = True

    class FE:
        """Mock EPICS + front end + rotor. Host time = virtual; FE time = host x (1 + KAPPA)."""
        def __init__(self, f0=0.55, seed=0, outputs=True, offset_at=None, missing=()):
            self.rng = np.random.default_rng(seed); self.t = 1797000000.0; self.h0 = self.t
            self.blk = T.Block(); self.pend = {}; self.pv = {}; self.last = {}; self.missing = set(missing)
            for n in (1, 2, 3, 4):
                self.pv.update({f'{PREFIX}_V{n}_OFFSET': 0.0, f'{PREFIX}_V{n}_SW1R': 12, f'{PREFIX}_V{n}_SW2R': 1792 if outputs else 768,
                                f'{PREFIX}_V{n}_LIMIT': vs.LIMIT})
            self.pv.update({f'{PREFIX}_DRVON': 0, f'{PREFIX}_DRV_SINGAIN': 0, f'{PREFIX}_DRV_COSGAIN': 0})
            for c in ('LES_YAW', 'LES_SUM', 'MON'):
                self.pv.update({f'Y1:RDS-{c}_GAIN': 1.0, f'Y1:RDS-{c}_SW2R': 768})
            self.TRAP = T.TRAPS['M4']; self.FP = S.tables(0.7 * 4.0 * np.ones(3))
            self.th, self.w = S.coast_start(f0, 1, 0.3, sg=1); self.ts = self.t; self.out = [0.0] * 7
            self.tick0 = self.rng.uniform(0, 0.125); self.k = 0; self.tfr = self.t; self.offset_at = offset_at
            self.wmax = 0.0; self.ncyc = 0

        def now(self):
            return self.t

        def sleep(self, s):
            self.advance(self.t + max(s, 0.0))

        def get(self, pv):
            self.t += 0.0005
            if pv.startswith(G):
                c = pv[len(G):]
                if c in ('LVL_A', 'LVL_B', 'LVL_C', 'THP', 'FMEAN', 'STATE', 'GAIN'):
                    return self.out[['LVL_A', 'LVL_B', 'LVL_C', 'THP', 'FMEAN', 'STATE', 'GAIN'].index(c)]
                return None if c in self.missing else self.last.get(c)
            return self.pv.get(pv)

        def put(self, pv, val, wait=True):
            self.t += 0.0003
            if pv.endswith('_SW2S'):
                self.pv[pv[:-1] + 'R'] = int(val); return
            if pv.startswith(G) and pv[len(G):] in self.missing:
                return
            if pv.startswith(G):
                self.pend.setdefault(pv[len(G):], []).append((self.t + 0.002, float(val))); self.last[pv[len(G):]] = float(val); return
            self.pv[pv] = val

        def flush(self):
            self.t += 0.0002

        def advance(self, t_to):
            dt = 1.0 / T.FE_RATE / (1 + T.KAPPA)
            while self.ts < t_to:
                tfe = (self.ts - self.h0) * (1 + T.KAPPA)
                if self.ncyc == 0 or int((tfe - self.tick0) / 0.125) != int((tfe - dt * (1 + T.KAPPA) - self.tick0) / 0.125):
                    for c, lst in self.pend.items():
                        ready = [x for x in lst if x[0] <= self.ts]
                        if ready:
                            self.blk.set(**{c: ready[-1][1]}); self.pend[c] = [x for x in lst if x[0] > self.ts]
                o = self.blk.step(); self.out = o; self.ncyc += 1
                if self.offset_at is not None and self.ts - self.h0 > self.offset_at:
                    self.pv[f'{PREFIX}_V2_OFFSET'] = 500.0
                lv = [o[i] if self.pv[f'{PREFIX}_V{n}_SW2R'] & vs.SW2_OUTPUT_ON else 0.0 for i, n in enumerate(CHANS)]
                a_f = sum(S.look(self.FP[q], self.th) * (lv[q] / 3200.0) ** 2 for q in range(3) if lv[q] > 0)
                self.w += (S.look(self.TRAP, self.th) + a_f - 0.5 * S.GAMMA * self.w) * dt
                self.th += math.degrees(self.w * dt); self.ts += dt; self.wmax = max(self.wmax, abs(math.degrees(self.w)))

        def __call__(self):                              # tracker: next frame, 50 fps, 25 ms + jitter to arrive
            self.tfr += FRAME_DT; self.advance(self.tfr); self.k += 1
            ht = self.tfr + 0.025 + abs(self.rng.normal(0, 0.003))
            if self.k % 500 == 0:                        # an occasional tracker stall: frames arrive bunched
                ht += 0.1
            self.t = max(self.t, ht)
            return self.k, ht, (self.th + self.rng.normal(0, 0.3)) % 360.0, 0.95

    def ns(**kw):
        d = dict(enable=True, enable_outputs=True, ftarget=1.0, dir=1, level=3200.0, pband=0.12, lead=(0.03, 0.03), wdog=0.5,
                 fmin=0.4, w_cap=500.0, min_push=0.15, model=True, kpush=0.7, every=2, warm=1.0, duration=120.0, stale=0.5,
                 ncc_min=0.8, port=0, outdir='/tmp/govern_selftest', live=True,
                 trap=os.path.join(T.G2D, 'trap_postknock_M4.json'))
        d.update(kw); return types.SimpleNamespace(**d)

    def run(label, a, fe, want):
        nonlocal ok
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cmd_run(a, ep=fe, src=fe)
        txt = buf.getvalue(); stop = [l for l in txt.splitlines() if 'stop:' in l]
        good = want(fe, txt, rc)
        print(f'  {label}: {"PASS" if good else "FAIL"}  ({stop[0].strip() if stop else txt.strip()[-300:]}; wmax {fe.wmax:.0f} deg/s; '
              f'ENABLE {fe.last.get("ENABLE")}; SW2 {[fe.pv[f"{PREFIX}_V{n}_SW2R"] for n in CHANS]})')
        ok &= bool(good)

    def rates_ok(fe, txt, rc):
        r = [float(x) for x in txt.split('last turn rates [')[1].split(']')[0].split(',')] if 'last turn rates [' in txt else []
        return rc == 0 and len(r) == 5 and all(abs(x - 1.0) < 0.01 for x in r) and fe.pv[f'{PREFIX}_V2_SW2R'] == 768
    run('0.55 Hz -> 1 Hz in 120 s, outputs switched on and restored', ns(), FE(outputs=False), rates_ok)
    run('not enabled (outputs-off test): rotor coasts, block outputs 0', ns(enable=False, enable_outputs=False, duration=30.0),
        FE(), lambda fe, txt, rc: rc == 0 and fe.wmax < 300 and max(fe.out[:3]) == 0 and 'ENABLE 0' in txt)
    run('offset becomes non-zero while enabled: stop, ENABLE 0', ns(duration=60.0), FE(offset_at=20.0),
        lambda fe, txt, rc: rc == 2 and 'something else is driving' in txt and fe.last.get('ENABLE') == 0)
    run('a setting record missing (e.g. a misnamed channel): never enables', ns(duration=10.0), FE(missing=('TRAP_S3',)),
        lambda fe, txt, rc: rc == 2 and 'did not read back' in txt and fe.last.get('ENABLE') == 0 and fe.wmax < 300)
    fe = FE(); fe.pv[f'{PREFIX}_V3_OFFSET'] = 200.0
    run('refuses to start with an offset non-zero', ns(duration=5.0), fe, lambda fe, txt, rc: rc == 1 and 'refusing' in txt)
    print('SELFTEST', 'PASSED' if ok else 'FAILED')
    return 0 if ok else 1


def pair(s):
    v = tuple(float(x) for x in s.split(','))
    if len(v) != 2 or min(v) < 0:
        raise argparse.ArgumentTypeError(f'expected POS,NEG seconds >= 0, got {s!r}')
    return v


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sp = p.add_subparsers(dest='cmd', required=True)
    r = sp.add_parser('run')
    r.add_argument('--enable', action='store_true', help='set GOV_ENABLE 1 after --warm s of feeding (else: outputs-off test)')
    r.add_argument('--enable-outputs', action='store_true', help='switch the V2/V4/V3 output bits on (by bit) while running')
    r.add_argument('--ftarget', type=float, default=1.0, help='Hz along --dir')
    r.add_argument('--dir', type=int, default=1, choices=(1, -1))
    r.add_argument('--level', type=float, default=3200.0, help='counts at full push (block cap 6400)')
    r.add_argument('--pband', type=float, default=0.12)
    r.add_argument('--lead', type=pair, default=(0.03, 0.03), metavar='POS,NEG', help='s: fixed delay per sign of motion')
    r.add_argument('--wdog', type=float, default=0.5)
    r.add_argument('--fmin', type=float, default=0.4)
    r.add_argument('--w-cap', type=float, default=500.0)
    r.add_argument('--min-push', type=float, default=0.15)
    r.add_argument('--no-model', dest='model', action='store_false', help='MODEL_ON 0: quadratic prediction only')
    r.add_argument('--trap', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'analysis',
                                                  'spinup_g2_20261203', 'trap_postknock_M4.json'))
    r.add_argument('--kpush', type=float, default=0.7, help='the block model\'s push scale k (sim nominal 0.7)')
    r.add_argument('--every', type=int, default=2, help='send every Nth frame (2 = 25/s, as tested)')
    r.add_argument('--warm', type=float, default=2.0, help='s of feeding before ENABLE (clock-offset learning)')
    r.add_argument('--duration', type=float, default=600.0)
    r.add_argument('--stale', type=float, default=0.25)
    r.add_argument('--ncc-min', type=float, default=0.8)
    r.add_argument('--port', type=int, default=5005)
    r.add_argument('--outdir', default=os.path.expanduser('~/brake_runs'))
    r.add_argument('--live', action='store_true')
    s = sp.add_parser('stop')
    s.add_argument('--live', action='store_true')
    sp.add_parser('selftest')
    a = p.parse_args()
    return {'run': cmd_run, 'stop': cmd_stop, 'selftest': lambda a: selftest()}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
