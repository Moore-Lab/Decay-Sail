#!/usr/bin/env python3
"""Tests for govern.c (y1rds push-map spin governor, cdsFunctionCall) on the Mac: no RCG, no MATLAB, no hardware.

    python3 test_govern.py            # unit checks + closed loop, 12 cells (2 dir x 3 plants x 2 seeds), ~5 min
    python3 test_govern.py quick      # unit checks + 2 closed-loop cells
    python3 test_govern.py units      # unit checks only

1. RCG build check, emulated (FunctionCall.pm's parse): 23 inputs (RCG counts only up to 25), 9 outputs, literal indices,
   all used; no helper functions (RCG includes the file inside a block: they would be nested functions).
2. Compile as plain C (-Wall -Wextra, FE_RATE 2048, sincos via a libm shim).
3. Unit checks: outputs 0 unless enabled; electrode choice equals brake_offsets.push (g2 map) at the same angle;
   watchdog trips, latches, re-arms only on an ENABLE edge; speed cap trips; LEVEL clamp; 0 below FMIN.
4. Closed loop (the compiled C every model cycle): plant = analysis/spinup_g2_20261203/sim_g2.py (post-knock trap M4/M12,
   g2 push x k x (level/1600)^2, per-electrode x(1 + 0.1 N), damping 3.5e-4); level 3200; start: free coast along DIR at
   0.5 Hz. Sensing as live: 50 fps tracker (0.3 deg noise, 25 ms processing, quadratic over 8 frames); worker2 writes
   TFRAME first, then THETA/OMEGA/SEQ (SEQ = their checksum) at 25 updates/s, ~0.2 ms apart; each channel lands on the model's 8 Hz
   intake (its own, so a burst can split); the front-end clock runs 1.23 ms/s fast of worker2's; 1/400 writes lost.
   Pass (plan G1): 1 Hz reached (3 turns within 1 %) by 300 s, then every turn of the next 300 s within 1 %.
"""
import ctypes, json, math, os, re, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
SRC = os.path.join(HERE, 'govern.c')
FE_RATE = 2048
NIN, NOUT = 23, 9
RCG_MAXCNT = 25                         # FunctionCall.pm checkInputConnect: $maxCnt
KAPPA = 1.23e-3
H0 = 1797000000.0
G2D = os.path.join(REPO, 'analysis', 'spinup_g2_20261203')
LU = os.path.join(REPO, 'lab_utils')
if os.path.exists(os.path.join(LU, 'brake_offsets.py')):
    os.environ.setdefault('ALT_LAB_UTILS', LU)
sys.path.insert(0, G2D)
import sim_g2 as S  # noqa: E402
B = S.B
G2 = json.load(open(os.path.join(G2D, 'pushmap_g2.json')))
MAP = [G2['coef'][k] for k in ('const', 'c8', 's8', 'c16', 's16')] + list(G2['shift'])
TRAPS = {m: (lambda TR: (lambda a: a - a.mean())(np.interp(S.TH, TR['theta_deg'], TR['acc'], period=360.0)))(
    json.load(open(os.path.join(G2D, f'trap_postknock_{m}.json')))) for m in ('M4', 'M12')}
ok_all = True
tmp = os.environ.get('GOVERN_TMP') or tempfile.mkdtemp()
os.environ['GOVERN_TMP'] = tmp          # worker processes (spawn) reuse the built library
lib = os.path.join(tmp, 'libgovern.so')


def check(name, cond, detail):
    global ok_all
    ok_all &= bool(cond)
    print('  %-66s %s  (%s)' % (name, 'PASS' if cond else 'FAIL', detail), flush=True)


def rcg_parse(path, func):
    start = False; inv = outv = None; ins = set(); outs = set(); bad = []
    for line in open(path):
        line = line.rstrip('\n')
        if re.match(r'^\t* *//', line) or re.match(r'^ *#', line):
            continue
        if start and re.match(r'^}', line):
            break
        if start and 'void ' in line:
            bad.append(line)
        if start:
            ins |= {int(k) for k in re.findall(re.escape(inv) + r'\[(\d+)\]', line)}
            outs |= {int(k) for k in re.findall(re.escape(outv) + r'\[(\d+)\]', line)}
        if not start and re.search(r'void %s *\(' % func, line):
            w = re.split(r'[:*(,\s/]+', line); inv, outv = w[3], w[7]; start = True
    return ins, outs, bad


def build():
    shim = os.path.join(tmp, 'shim.h')
    open(shim, 'w').write('#include <math.h>\n#define FE_RATE %d\n#define sincos(x, s, c) (*(s) = sin(x), *(c) = cos(x))\n' % FE_RATE)
    return subprocess.run(['cc', '-O2', '-Wall', '-Wextra', '-Wno-unused-parameter', '-shared', '-fPIC', '-include', shim, SRC,
                           '-o', lib], capture_output=True, text=True)


class Block:
    """A fresh instance of the compiled block (own copy of the library: static state reset)."""
    n = 0
    def __init__(self):
        p = os.path.join(tmp, 'libg_%d_%d.so' % (os.getpid(), Block.n)); Block.n += 1
        subprocess.run(['cp', lib, p], check=True)
        self.L = ctypes.CDLL(p)
        self.L.GOVERN.argtypes = [ctypes.POINTER(ctypes.c_double), ctypes.c_int, ctypes.POINTER(ctypes.c_double), ctypes.c_int]
        self.inp = (ctypes.c_double * NIN)(); self.out = (ctypes.c_double * NOUT)()
        self.set(THETA=0, OMEGA=0, SEQ=0, TFRAME=0, ENABLE=0, DIR=1, FTARGET=1.0, LEVEL=3200, PBAND=0.12, LEADP=0.0,
                 LEADN=0.0, WDOG_S=0.5, FMIN=0.4, WCAP=500.0, MINPUSH=0.15)
        for k, v in enumerate(MAP):
            self.inp[15 + k] = v
    NAMES = ['THETA', 'OMEGA', 'SEQ', 'TFRAME', 'ENABLE', 'DIR', 'FTARGET', 'LEVEL', 'PBAND', 'LEADP', 'LEADN', 'WDOG_S',
             'FMIN', 'WCAP', 'MINPUSH', 'MAP_K0', 'MAP_C8', 'MAP_S8', 'MAP_C16', 'MAP_S16', 'SHIFT_A', 'SHIFT_B', 'SHIFT_C']
    def set(self, **kw):
        for k, v in kw.items():
            self.inp[self.NAMES.index(k)] = float(v)
    def step(self):
        self.L.GOVERN(self.inp, NIN, self.out, NOUT)
        return list(self.out)


def units():
    # disabled -> 0
    b = Block(); b.set(THETA=0, OMEGA=360, SEQ=1)
    for i in range(4096):
        b.set(THETA=360 * i / FE_RATE, SEQ=i // 40)
        o = b.step()
    check('disabled: all levels 0', max(o[:3]) == 0 and min(o[:3]) == 0, 'out %s' % [round(x, 1) for x in o[:3]])
    # enabled, steady 0.8 Hz along +1 (below target): one electrode at a time, the one with most push along +1
    b = Block(); b.set(ENABLE=1, DIR=1, FTARGET=1.0)
    agree = n = 0; nonzero = 0
    for i in range(3 * FE_RATE):
        th = 288.0 * i / FE_RATE
        b.set(THETA=th, OMEGA=288.0, SEQ=i // 80)
        o = b.step()
        if i > 2 * FE_RATE:
            on = [q for q in range(3) if o[q] != 0]
            if len(on) > 1: n += 1000
            vals = [B.push(q, o[3]) for q in range(3)]
            qb = int(np.argmax(vals))
            if on:
                nonzero += 1; agree += (on[0] == qb); n += 1
    B.set_map('g2')
    check('one electrode at a time; choice = brake_offsets.push (g2) at THP', n > 0 and agree == n, f'{agree}/{n} agree')
    check('pushing below target (0.8 Hz vs 1.0)', nonzero > 0.5 * FE_RATE, f'{nonzero} cycles on')
    lv = max(abs(x) for x in o[:3])
    check('level = LEVEL x sqrt(min(1, err/PBAND)) = 3200 at 20 % error', abs(lv - 3200) < 1 or lv == 0, f'{lv:.1f}')
    # watchdog: SEQ stops -> ramps to 0, latches; re-arms only on an ENABLE edge
    b = Block(); b.set(ENABLE=1, WDOG_S=0.3)
    th = 0.0
    for i in range(3 * FE_RATE):
        th = 288.0 * i / FE_RATE; b.set(THETA=th, OMEGA=288.0, SEQ=i // 80); o = b.step()
    g_before = o[6]
    for i in range(FE_RATE):
        o = b.step()
    tripped = int(o[5]) & 2 and int(o[5]) & 4 and o[6] == 0
    for i in range(FE_RATE):
        th += 288.0 / FE_RATE; b.set(THETA=th, SEQ=10000 + i // 80); o = b.step()
    still = o[6] == 0
    b.set(ENABLE=0); b.step(); b.set(ENABLE=1)
    for i in range(FE_RATE):
        th += 288.0 / FE_RATE; b.set(THETA=th, SEQ=20000 + i // 80); o = b.step()
    check('watchdog: trips (state 2|4), gain 0, stays off when updates resume', g_before == 1 and tripped and still,
          f'gain before {g_before}, state {int(o[5])}')
    check('watchdog: re-armed by an ENABLE edge', o[6] == 1 and not int(o[5]) & 2, f'gain {o[6]}, state {int(o[5])}')
    # speed cap
    b = Block(); b.set(ENABLE=1, WCAP=500)
    for i in range(FE_RATE):
        b.set(THETA=600.0 * i / FE_RATE, OMEGA=600.0, SEQ=i // 80); o = b.step()
    check('speed cap: |w| 600 > 500 trips (state 2|8), output 0', int(o[5]) & 10 == 10 and max(o[:3]) == 0, f'state {int(o[5])}')
    # level clamp, below FMIN
    b = Block(); b.set(ENABLE=1, LEVEL=20000, FTARGET=2.0)
    mx = 0.0
    for i in range(3 * FE_RATE):
        b.set(THETA=288.0 * i / FE_RATE, OMEGA=288.0, SEQ=i // 80); o = b.step(); mx = max(mx, max(o[:3]))
    check('LEVEL 20000 clamped to 6400', abs(mx - 6400) < 1e-6, f'max {mx}')
    b = Block(); b.set(ENABLE=1, FMIN=0.4)
    mx = 0.0
    for i in range(3 * FE_RATE):
        b.set(THETA=72.0 * i / FE_RATE, OMEGA=72.0, SEQ=i // 80); o = b.step(); mx = max(mx, max(o[:3]))
    check('0.2 Hz < FMIN 0.4: output 0, state 16', mx == 0 and int(o[5]) & 16, f'state {int(o[5])}')
    # consistency rule: with TFRAME set, a sample is taken only when SEQ = TFRAME + THETA + OMEGA (to 1e-3)
    b = Block(); b.set(ENABLE=0, THETA=10.0, OMEGA=0.0, TFRAME=1001.0, SEQ=1011.0); o = b.step(); th1 = o[3]
    b.set(THETA=50.0, TFRAME=1001.04, SEQ=1011.0); o = b.step(); th2 = o[3]          # new THETA/TFRAME, old SEQ: mixed
    b.set(SEQ=1051.04); o = b.step(); th3 = o[3]
    b.set(TFRAME=1001.08, SEQ=1001.08 + 90.0); o = b.step(); th4 = o[3]             # THETA (90) lost or late: still 50
    b.set(THETA=90.0); o = b.step(); th5 = o[3]                                     # ... until it lands
    check('consistency: mixed burst, then a late/lost THETA, ignored until all agree', abs(th1 - 10) < 1e-6 and
          abs(th2 - 10) < 1e-6 and abs(th3 - 50) < 1e-6 and abs(th4 - 50) < 1e-6 and abs(th5 - 90) < 1e-6,
          f'THP {th1:.1f}, {th2:.1f}, {th3:.1f}, {th4:.1f}, {th5:.1f}')
    b = Block(); b.set(ENABLE=1, WCAP=0.0)
    for i in range(FE_RATE // 4):
        b.set(THETA=288.0 * i / FE_RATE, OMEGA=288.0, SEQ=i // 80); o = b.step()
    check('WCAP 0: refuses to drive (trips, state 2|8)', int(o[5]) & 10 == 10 and o[6] == 0, f'state {int(o[5])}, gain {o[6]}')
    # NaN settings fail safe (review F1): no output, never NaN
    for name, val in (('WDOG_S', float('nan')), ('WCAP', float('nan')), ('FTARGET', float('nan')), ('PBAND', float('nan')),
                      ('FTARGET', float('inf')), ('LEVEL', float('nan')), ('FMIN', float('nan')), ('MAP_C16', float('nan'))):
        b = Block(); b.set(ENABLE=1, **{name: val}); bad = 0; mx = 0.0
        for i in range(2 * FE_RATE):
            b.set(THETA=288.0 * i / FE_RATE, OMEGA=288.0, SEQ=i // 80); o = b.step()
            bad += any(x != x for x in o[:3]); mx = max(mx, max(o[:3]))
        check(f'{name} = {val}: no output, no NaN', bad == 0 and mx == 0, f'max {mx}, NaN cycles {bad}, state {int(o[5])}')
    # sender stops, then ENABLE is toggled with no new sample: output stays 0 (review F2)
    b = Block(); b.set(ENABLE=1)
    for i in range(2 * FE_RATE):
        b.set(THETA=288.0 * i / FE_RATE, OMEGA=288.0, SEQ=i // 80); o = b.step()
    on_before = max(o[:3]) > 0
    for i in range(2 * FE_RATE):
        o = b.step()
    b.set(ENABLE=0); b.step(); b.set(ENABLE=1); mx = 0.0
    for i in range(2 * FE_RATE):
        o = b.step(); mx = max(mx, max(o[:3]))
    st = int(o[5])
    check('ENABLE edge with no fresh sample: output stays 0 (state 64 while waiting)', on_before and mx == 0, f'max {mx}, state {st}')
    # monitors: NACC counts accepted samples; AGE = arrival delay above the floor
    b = Block(); ages = []
    for i in range(FE_RATE):
        if i % 82 == 0:
            tf = 1000 + i / FE_RATE - (0.05 if (i // 82) % 2 else 0.0)     # every 2nd sample arrives 50 ms later
            b.set(TFRAME=tf, THETA=1.0 * i, OMEGA=1.0, SEQ=tf + 1.0 * i + 1.0)
        o = b.step()
        if i % 82 == 0: ages.append(o[8])
    check('monitors: NACC = accepted samples (25); AGE 0 / 0.05 s for on-time / late samples', o[7] == 25 and
          max(abs(x) for x in ages[::2]) < 2e-3 and max(abs(x - 0.05) for x in ages[1::2]) < 2e-3,
          f'NACC {o[7]:.0f}, AGE {ages[:4]}')
    # cost, timed in C (no Python overhead)
    drv = os.path.join(tmp, 'bench.c'); exe = os.path.join(tmp, 'bench')
    open(drv, 'w').write("""#include <stdio.h>
#include <time.h>
void GOVERN(double *argin, int nargin, double *argout, int nargout);
int main(void) { double in[%d] = {0}, out[%d]; int i; struct timespec a, b;
  in[4] = 1; in[5] = 1; in[6] = 1; in[7] = 3200; in[8] = 0.12; in[11] = 0.5; in[12] = 0.4; in[13] = 1e4; in[14] = 0.15;
  for (i = 0; i < 5; i++) in[15 + i] = 0.1 * (i + 1);
  clock_gettime(CLOCK_MONOTONIC, &a);
  for (i = 0; i < 100000; i++) { in[0] = 0.18 * i; in[1] = 360; if (i %% 82 == 0) { in[3] = 1000 + i / 2048.0; in[2] = in[3] + in[0] + in[1]; } GOVERN(in, %d, out, %d); }
  clock_gettime(CLOCK_MONOTONIC, &b);
  printf("%%.2f\\n", ((b.tv_sec - a.tv_sec) * 1e9 + (b.tv_nsec - a.tv_nsec)) / 100000.0 / 1000.0); return 0; }
""" % (NIN, NOUT, NIN, NOUT))
    r = subprocess.run(['cc', '-O2', '-include', os.path.join(tmp, 'shim.h'), SRC, drv, '-o', exe], capture_output=True, text=True)
    us = float(subprocess.run([exe], capture_output=True, text=True).stdout) if r.returncode == 0 else 1e9
    check('cost: mean cycle < 10 % of the 488 us period (Mac, plain C)', us < 48.8, f'{us:.2f} us/cycle {r.stderr.strip()[:200]}')

def closed(cell, T=600.0):
    d, trap, k, seed = cell['d'], cell['trap'], cell['k'], cell['seed']
    rng = np.random.default_rng(1000 * seed + 7 * (d + 2) + int(10 * k))
    B.set_map('g2'); S.TRAP = TRAPS[trap]; TRAP = TRAPS[trap]
    FP = S.tables(k * (3200.0 / 1600.0) ** 2 * (1 + 0.1 * rng.standard_normal(3)))
    th, w = S.coast_start(0.5, d, rng.uniform(), sg=d)
    blk = Block(); blk.set(ENABLE=1, DIR=d, FTARGET=1.0, LEVEL=3200, PBAND=0.12, FMIN=0.4, WDOG_S=0.5, WCAP=500.0,
                           LEADP=cell.get('lead', 0.03), LEADN=cell.get('lead', 0.03))   # LEAD: the fixed delay the clock-offset
                                                                    # learning cannot see (25 ms processing + the fastest transport)
    dt_true = 1.0 / FE_RATE / (1 + KAPPA)          # one model cycle in worker2 (true) time
    tick0 = rng.uniform(0, 0.125); nxt_frame = 0.0; frames = []; writes = []   # writes: (t_true, channel, value)
    seq = 0; last_send = -1.0; TT = B.TurnTimer(d); kfr = 0; t_reach = None; nreach = 0
    chans = ['TFRAME', 'THETA', 'OMEGA', 'SEQ']
    pending = {c: [] for c in chans}; landed = {c: 0 for c in chans}; nmixed = 0; nint = 0
    t = 0.0; ncyc = 0; levels = [0.0, 0.0, 0.0]; wmax = 0.0
    n = int(T / dt_true)
    for i in range(n):
        t = i * dt_true
        if t >= nxt_frame:                                            # camera frame (50 fps)
            nxt_frame += 0.02
            frames.append((t, th + rng.normal(0, cell.get('noise', 0.3)))); frames = frames[-8:]
            kfr += 1
            if TT.add(kfr, th) is not None and t_reach is None and TT.on_target(1.0, 0.01, 3):
                t_reach = t; nreach = len(TT.rates)
            if len(frames) >= 5 and t - last_send >= cell.get('send', 0.04) - 1e-9:     # worker2 sends at 25/s, after processing
                last_send = t
                tt = np.array([f[0] for f in frames]) - t; yy = np.array([f[1] for f in frames])
                p = np.polyfit(tt, yy, 2); seq += 1
                tw = t + 0.025
                for j, (c, v) in enumerate(zip(chans, (1000.0 + t, p[2], p[1], 1000.0 + t + p[2] + p[1]))):   # SEQ = checksum, last
                    if rng.uniform() > cell.get('loss', 1 / 400):
                        pending[c].append((tw + (0.0 if cell.get('together') else 0.0002 * j), v, seq))
        # model intake: every 125 ms of FE time; FE time = t (1 + KAPPA)
        t_fe = t * (1 + KAPPA)
        if ncyc == 0 or int((t_fe - tick0) / 0.125) != int((t_fe - dt_true * (1 + KAPPA) - tick0) / 0.125):
            for c in chans:
                ready = [x for x in pending[c] if x[0] <= t]
                if ready:
                    blk.set(**{c: ready[-1][1]}); landed[c] = ready[-1][2]; pending[c] = [x for x in pending[c] if x[0] > t]
            if len(set(landed.values())) > 1: nmixed += 1
            nint += 1
        o = blk.step(); ncyc += 1
        if 'errlog' in cell and ncyc % 64 == 0:
            cell['errlog'].append(((o[3] - th + 180.0) % 360.0 - 180.0, t, math.degrees(w)))
        a_f = sum(S.look(FP[q], th) * (o[q] / 3200.0) ** 2 for q in range(3) if o[q] > 0)
        w += (S.look(TRAP, th) + a_f - 0.5 * S.GAMMA * w) * dt_true; th += math.degrees(w * dt_true)
        wmax = max(wmax, abs(math.degrees(w)))
        if int(o[5]) & 2:
            break
    rates = np.array(TT.rates); hold = np.array([])
    if t_reach is not None and t_reach <= 300:
        hold = rates[nreach:]; cum = np.cumsum(1 / np.maximum(hold, 1e-3)); hold = hold[cum <= 300]
    ok = hold.size > 250 and bool(np.all(abs(hold - 1) < 0.01))
    el = cell.pop('errlog', None)
    if el is not None and len(el):
        e = np.array(el); e = e[e[:, 1] > 15.0, 0] if len(el) and np.any(np.array(el)[:, 1] > 15.0) else np.array([np.nan]); m = np.median(e)
        cell['err_med'] = float(m); cell['err_rsd'] = float(1.4826 * np.median(abs(e - m))); cell['err_p99'] = float(np.percentile(abs(e - m), 99))
    return dict(cell, t_reach=t_reach, ok=ok, n_hold=int(hold.size), lo=float(hold.min()) if hold.size else 0,
                hi=float(hold.max()) if hold.size else 0, state=int(o[5]), wmax=wmax, mixed=nmixed / max(nint, 1))


if __name__ == '__main__':
    quick = len(sys.argv) > 1 and sys.argv[1] == 'quick'
    print('govern.c tests')
    ins, outs, bad = rcg_parse(SRC, 'GOVERN')
    check(f'RCG parse: {NIN} inputs used, literal indices 0..{NIN - 1}', ins == set(range(NIN)), f'{sorted(ins)}')
    check(f'RCG input count {NIN} <= {RCG_MAXCNT} (FunctionCall.pm checks only up to {RCG_MAXCNT})', NIN <= RCG_MAXCNT, f'{NIN}')
    check(f'RCG parse: {NOUT} outputs used, literal indices 0..{NOUT - 1}', outs == set(range(NOUT)), f'{sorted(outs)}')
    src = open(SRC).read()
    check('no helper functions besides GOVERN (nested under RCG); every #define GOV_ and #undef', len(re.findall(r'^\w[\w\s\*]*\(', src, re.M)) == 1
          and all(m.startswith('GOV_') for m in re.findall(r'#define (\w+)', src))
          and set(re.findall(r'#define (\w+)', src)) == set(re.findall(r'#undef (\w+)', src)), 'see govern.c')
    check("RCG parse: no 'void ' inside the function body", not bad, f'{len(bad)} lines')
    r = build()
    check('compiles as plain C with -Wall -Wextra, no warnings', r.returncode == 0 and not r.stderr.strip(),
          r.stderr.strip()[:300] or 'clean')
    if r.returncode:
        sys.exit(1)
    B.set_map('g2')
    units()
    if len(sys.argv) > 1 and sys.argv[1] == 'units':
        print('ALL PASS' if ok_all else 'SOME FAIL'); sys.exit(0 if ok_all else 1)
    cells = [dict(d=d, trap=tp, k=k, seed=sd) for d in (1, -1) for tp, k in (('M4', 0.7), ('M12', 0.5), ('M4', 1.0)) for sd in (0, 1)]
    if quick:
        cells = cells[:1] + cells[6:7]
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(closed, cells))
    for x in res:
        print('   ', {k: (round(v, 4) if isinstance(v, float) else v) for k, v in x.items()}, flush=True)
    npass = sum(x['ok'] for x in res)
    check(f'closed loop (EPICS 8 Hz, C block every cycle): >= 8/12 reach 1 Hz and hold +-1 %' if not quick else 'closed loop quick: all pass',
          npass >= (8 if not quick else len(res)), f'{npass}/{len(res)}')
    print('ALL PASS' if ok_all else 'SOME FAIL')
    sys.exit(0 if ok_all else 1)
