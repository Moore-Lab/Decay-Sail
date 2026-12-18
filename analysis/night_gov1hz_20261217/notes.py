#!/usr/bin/env python3
"""HTML notes for the 12-17/18 governor nights at 1 Hz, compared with 12-06/07 at 0.47 Hz. Read-only.
usage: python3 notes.py OUT_HTML"""
import base64, csv, io, os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(REPO, 'analysis', 'tilt_tuning_20261123'))
from tilt_readout import read_window, turns, FPS
DB = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup')
L17 = f'{DB}/2026-12-17/laser'
RUNS = [('b', f'{L17}/night_gov1hz_b', f'{L17}/night_gov1hz/tracker/blob_live_gps1481603720.csv', 0),
        ('c', f'{L17}/night_gov1hz_c', f'{L17}/night_gov1hz/tracker/blob_live_gps1481603720.csv', 14),
        ('12-06', f'{DB}/2026-12-06/laser/nd2_alt_420_L3200_cbm_beamoff',
         f'{DB}/2026-12-06/laser/nd2_alt_420_L3200_cbm_beamoff/tracker/blob_live_gps1480641161.csv', 0)]
F06 = 0.485
BANDS = {'gB975': (0.935, 0.975), 'gB965': (0.935, 0.965)}   # between n = 14 (0.912) and n = 13 (0.983); fixed before use by the 12-18 blind re-derivation


def coasts(run, d, trk, off):
    st = {r['event'].split()[1]: r['state'] for r in csv.DictReader(open(f'{d}/laser.csv')) if r['event'].startswith('coast_start')}
    out = []
    for r in csv.DictReader(open(f'{d}/series.csv')):
        if not r.get('coast_end_host'): continue
        t0 = float(r['field_off_host']) + 5; R = read_window(trk, t0, float(r['coast_end_host']) - 2)
        if len(R) < 500: continue
        k, h, a, rr, n = R.T; t = k / FPS; t = t + np.median(h - t) - t0
        tr, _ = turns(t, np.degrees(np.unwrap(np.radians(a))), int(r['dir']), n >= 0.5)
        T, F = tr[:, 0], tr[:, 1]
        p = np.polyfit(T, np.log(F), 1)
        gb = {}
        for key, (lo, hi) in BANDS.items():   # fit only between the drag peaks (1 Hz coasts)
            s = (F >= lo) & (F <= hi); gb[key + 'all'] = -1e6 * np.polyfit(T[s], np.log(F[s]), 1)[0] if s.sum() >= 20 else np.nan
            up = np.where(F > hi)[0]   # final passage: only turns after the coast last leaves the band from above
            if len(up): s &= T > T[up[-1]]
            gb[key] = -1e6 * np.polyfit(T[s], np.log(F[s]), 1)[0] if s.sum() >= 20 else np.nan
        out.append(dict(run=run, name=r['name'], pair=int(r['pair']) + off, dir=int(r['dir']), state=st.get(r['name'], ''),
                        t=t0, T=T, F=F, g=-1e6 * p[0], fm=F.mean(), res=F - np.exp(np.polyval(p, T)), **gb))
    return out


def img(fig):
    b = io.BytesIO(); fig.savefig(b, format='png', dpi=110, bbox_inches='tight'); plt.close(fig)
    return '<img src="data:image/png;base64,' + base64.b64encode(b.getvalue()).decode() + '">'


def pairs(C, key='g'):
    P = {}
    for c in C: P.setdefault(c['pair'], []).append(c)
    out = []
    for p, v in sorted(P.items()):
        if len(v) != 2 or v[0]['state'] != v[1]['state'] or {x['dir'] for x in v} != {1, -1}: continue
        g = {x['dir']: x[key] for x in v}
        if not all(np.isfinite(list(g.values()))): continue
        out.append(dict(pair=p, state=v[0]['state'], dg=g[-1] - g[1], t=min(x['t'] for x in v)))
    return out


def stats(P):
    on = np.array([p['dg'] for p in P if p['state'] == 'on']); off = np.array([p['dg'] for p in P if p['state'] == 'off'])
    res = np.r_[on - on.mean(), off - off.mean()]
    return dict(n_on=len(on), n_off=len(off), on=on.mean(), off=off.mean(), on_sem=on.std(ddof=1) / len(on) ** .5,
                off_sem=off.std(ddof=1) / len(off) ** .5, eff=on.mean() - off.mean(),
                err=np.hypot(on.std(ddof=1) / len(on) ** .5, off.std(ddof=1) / len(off) ** .5),
                sd=np.sqrt((res ** 2).sum() / (len(res) - 2)))


ALL = [c for r in RUNS for c in coasts(*r)]
N1 = [c for c in ALL if c['run'] in 'bc']; N06 = [c for c in ALL if c['run'] == '12-06']
bad = {('c', 'O20'): 'governor short (0.28 Hz)', ('c', 'O17'): 'early rate dip'}
G1 = [c for c in N1 if (c['run'], c['name']) not in bad]
# 12-06: same whole-coast fit, moved to 0.485 Hz with the night slope (method B), for a like-for-like comparison
fm = np.array([c['fm'] for c in N06]); gg = np.array([c['g'] for c in N06]); dd = np.array([c['dir'] for c in N06])
sl = np.linalg.lstsq(np.column_stack([dd == 1, dd == -1, fm]).astype(float), gg, rcond=None)[0][2]
for c in N06: c['gB'] = c['g'] + sl * (F06 - c['fm'])
for c in N1: c['gB'] = c['g']
S1, S1all, S06 = stats(pairs(G1)), stats(pairs([c for c in N1 if (c['run'], c['name']) != ('c', 'O20')])), stats(pairs(N06, 'gB'))
NB = [c for c in N1 if (c['run'], c['name']) != ('c', 'O20')]   # between-peak fits keep c-O17
SB, SB65 = stats(pairs(NB, 'gB975')), stats(pairs(NB, 'gB965'))
SBall = stats(pairs(NB, 'gB975all'))   # all in-band turns, including c-O17's early dip
SBno17 = stats(pairs([c for c in NB if (c['run'], c['name']) != ('c', 'O17')], 'gB975all'))
SBmed = np.median([q['dg'] for q in pairs(NB, 'gB975') if q['state'] == 'on']) - np.median([q['dg'] for q in pairs(NB, 'gB975') if q['state'] == 'off'])
PBp = pairs(NB, 'gB975'); loo = [stats([q for q in PBp if q is not x])['eff'] for x in PBp]
fB = np.mean([np.mean(c['F'][(c['F'] >= 0.935) & (c['F'] <= 0.975)]) for c in NB if np.isfinite(c['gB975'])])
gBm = np.nanmean([c['gB975'] for c in NB]); pcB = np.nanstd([c['gB975'] for c in NB], ddof=1)
f1 = np.mean([c['fm'] for c in G1]); f06 = np.mean([c['fm'] for c in N06])
expB = S06['eff'] * F06 / fB
exp1 = S06['eff'] * F06 / f1
rms1 = np.array([1e3 * c['res'].std() for c in G1]); rms06 = np.array([1e3 * c['res'].std() for c in N06])
pc1 = np.std([c['g'] for c in G1], ddof=1); pc06 = np.std([c['gB'] for c in N06], ddof=1)
figs = {}

# 1 the night: per-coast gamma vs time
fig, ax = plt.subplots(1, 2, figsize=(13, 4), gridspec_kw={'width_ratios': [2, 1]})
t00 = min(c['t'] for c in N1)
for c in N1:
    if (c['run'], c['name']) == ('c', 'O20'): continue
    col = 'C0' if c['dir'] == 1 else 'C3'
    ax[0].plot((c['t'] - t00) / 3600, c['g'], 'o', color=col, mfc=col if c['state'] == 'on' else 'none', ms=7)
    if (c['run'], c['name']) in bad: ax[0].annotate(f"{c['run']}-{c['name']}: {bad[(c['run'], c['name'])]}", ((c['t'] - t00) / 3600, c['g']), fontsize=8, xytext=(8, 0), textcoords='offset points')
ax[0].axvspan(((min(c['t'] for c in N1 if c['run'] == 'c')) - t00) / 3600 - 2.8, (min(c['t'] for c in N1 if c['run'] == 'c') - t00) / 3600 - 0.1, color='0.9')
ax[0].text(4.6, 196, 'stopped 04:06 → resume 06:57', fontsize=8, color='0.4')
for lab, col in (('+ dir', 'C0'), ('− dir', 'C3')): ax[0].plot([], [], 'o', color=col, label=lab)
ax[0].plot([], [], 'o', color='k', label='laser on'); ax[0].plot([], [], 'o', color='k', mfc='none', label='laser off')
ax[0].legend(fontsize=8, ncol=2); ax[0].set_xlabel('hours since 23:55'); ax[0].set_ylabel('γ per coast (µHz)')
ax[0].set_title('per-coast γ, whole-coast fit, f ≈ 0.95 Hz')
for k, (s, col) in enumerate(((1, 'C0'), (-1, 'C3'))):
    for j, st in enumerate(('off', 'on')):
        g = [c['g'] for c in G1 if c['dir'] == s and c['state'] == st]
        ax[1].errorbar(2 * k + j, np.mean(g), np.std(g, ddof=1) / len(g) ** .5, fmt='o', color=col, mfc=col if st == 'on' else 'none', capsize=3)
ax[1].set_xticks(range(4)); ax[1].set_xticklabels(['+ off', '+ on', '− off', '− on']); ax[1].set_title('means ± sem (2 outliers out)')
ax[1].set_ylabel('µHz')
figs['fig1'] = img(fig)

# 2 pairs: dgamma vs pair, both nights
fig, ax = plt.subplots(1, 2, figsize=(13, 4), gridspec_kw={'width_ratios': [2, 1]})
for P, lab, col, scale in ((pairs(G1), '12-17/18, 0.95 Hz', 'C2', 1), (pairs(N06, 'gB'), '12-06/07, 0.485 Hz (× 0.485/0.95)', 'C7', F06 / f1)):
    for st in ('off', 'on'):
        Q = [p for p in P if p['state'] == st]
        ax[0].plot([p['pair'] for p in Q], [scale * p['dg'] for p in Q], 'o' if st == 'on' else 's', color=col,
                   mfc=col if st == 'on' else 'none', label=f'{lab}, laser {st}', ms=6)
ax[0].axhline(0, color='k', lw=0.5); ax[0].legend(fontsize=8); ax[0].set_xlabel('pair'); ax[0].set_ylabel('Δγ = γ(−) − γ(+) (µHz at 0.95 Hz)')
ax[0].set_title('pair Δγ; 12-06 scaled to the same torque')
for k, (S, lab, scale) in enumerate(((S1, '1 Hz', 1), (S06, '0.47 Hz scaled', F06 / f1))):
    ax[1].errorbar(k, scale * S['eff'], scale * S['err'], fmt='o', color=('C2', 'C7')[k], capsize=4, ms=8)
ax[1].axhline(exp1, color='C7', ls=':', lw=1); ax[1].axhline(0, color='k', lw=0.5)
ax[1].set_xticks([0, 1]); ax[1].set_xticklabels(['12-17/18\n1 Hz', '12-06/07\nscaled']); ax[1].set_xlim(-0.6, 1.6)
ax[1].set_title('laser effect (µHz at 0.95 Hz)')
figs['fig2'] = img(fig)

# 3 rate wander: turn rate minus a straight ln f fit
pick = [('c', 'O17'), ('b', 'O05'), ('c', 'O12')]
fig, ax = plt.subplots(1, 2, figsize=(13, 4))
for (r, n), col in zip(pick, ('C3', 'C0', 'C1')):
    c = next(x for x in N1 if x['run'] == r and x['name'] == n)
    ax[0].plot(c['T'], 1e3 * c['res'], '-', color=col, lw=1, label=f'{r}-{n} (1 Hz, γ {c["g"]:.0f})')
for c, col in zip(N06[10:12], ('0.3', '0.6')):
    ax[0].plot(c['T'], 1e3 * c['res'], '-', color=col, lw=1, label=f'12-06 {c["name"]} (0.47 Hz)')
ax[0].axhline(0, color='k', lw=0.5); ax[0].legend(fontsize=8); ax[0].set_xlabel('s into coast'); ax[0].set_ylabel('turn rate − fit (mHz)')
ax[0].set_title('rate wander about a straight ln f fit')
bins = np.linspace(0, max(rms1.max(), rms06.max()) * 1.05, 30)
ax[1].hist(rms06, bins, color='C7', alpha=0.7, label=f'12-06, 0.47 Hz (median {np.median(rms06):.2f})')
ax[1].hist(rms1, bins, color='C2', alpha=0.7, label=f'12-17/18, 0.95 Hz (median {np.median(rms1):.2f})')
ax[1].set_xlabel('rms of turn rate − fit per coast (mHz)'); ax[1].set_ylabel('coasts'); ax[1].legend(fontsize=8)
ax[1].set_title('per-coast wander')
figs['fig3'] = img(fig)

# 4 local gamma vs speed: 12-17 free coast (field off, 0.97 -> 0.44 Hz) and all 1 Hz coasts
FREE = f'{DB}/2026-12-17/coast_1hz/tracker/blob_live_gps1481599212.csv'
R = read_window(FREE, 1797564000, 1797567250); k, h, a, rr, n = R.T; t = k / FPS; t = t + np.median(h - t) - 1797564000
tr, _ = turns(t, np.degrees(np.unwrap(np.radians(a))), 1, n >= 0.5)


def local(T, F, w=15):
    Fs = np.convolve(F, np.ones(w) / w, 'valid'); return Fs, -1e6 * np.gradient(np.log(Fs), T[w // 2:-(w // 2)])


fF, fg = local(tr[:, 0], tr[:, 1])
nF, ng = map(np.concatenate, zip(*[local(c['T'], c['F']) for c in N1 if c['fm'] > 0.8]))
NF = 12.77   # D: main-series n*f; blind fit 12.771 +- 0.004, this pipeline 12.76-12.78 with 5-turn smoothing (12.79-12.81 with 15); see review_blind_20261218
fig, ax = plt.subplots(2, 1, figsize=(13, 7.5))
for a_, lo, hi in ((ax[0], 0.43, 0.98), (ax[1], 0.88, 1.01)):
    a_.plot(fF, fg, '-', color='C0', lw=0.8, label='12-17 free coast from 1 Hz (+ dir)')
    if hi > 1: a_.plot(nF, ng, ',', color='C2', alpha=0.5); a_.plot([], [], '.', color='C2', label='12-17/18 night coasts (54)')
    for m in range(13, 30):
        if lo < NF / m < hi: a_.axvline(NF / m, color='r', lw=0.6, ls=':'); a_.text(NF / m, 640, f'n={m}', fontsize=7, color='r', ha='center')
    a_.set_xlim(lo, hi); a_.set_ylim(150, 680); a_.set_ylabel('local γ = −d ln f/dt (µHz)'); a_.legend(fontsize=8, loc='upper left')
ax[1].set_xlabel('rotation rate f (Hz)'); ax[0].set_title(f'drag vs speed (15-turn smoothing); red: f = {NF} Hz / n')
figs['fig4'] = img(fig)

# ---- PI-style figures (style of the 2026-12-10 Yale status slides) ----
PI = {'font.family': 'Arial', 'font.size': 12, 'xtick.direction': 'in', 'ytick.direction': 'in', 'xtick.top': True,
      'ytick.right': True, 'axes.titleweight': 'bold', 'axes.titlesize': 13, 'axes.linewidth': 1.0}
BL, RD, GR = '#1f3f9f', '#c00000', '#1e7b3c'
with plt.rc_context(PI):
    # P1 spin rate vs time, first two pairs of the night (signed, from the tracker angle in 2 s bins)
    ser = list(csv.DictReader(open(f'{L17}/night_gov1hz_b/series.csv')))
    ta, tb = float(ser[0]['spin_start_host']) + 300, float(ser[3]['coast_end_host'])
    R = read_window(RUNS[0][2], ta, tb); k, h, a, rr, n = R.T; t = k / FPS; t = t + np.median(h - t)
    ang = np.degrees(np.unwrap(np.radians(a))); ok = n >= 0.5
    e = np.arange(t[0], t[-1], 2.0); i = np.searchsorted(t, e)
    rate = np.diff(ang[i]) / np.diff(t[i]) / 360; good = np.array([ok[i0:i1].mean() > 0.9 for i0, i1 in zip(i[:-1], i[1:])])
    sgn = int(ser[0]['dir']) * np.sign(np.median(rate[good][:50]))   # tracker sign -> series dir
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.plot((e[1:][good] - ta) / 60, sgn * rate[good], 'k.', ms=1.5)
    for r in ser[:4]:
        ax.axvspan((float(r['spin_start_host']) - ta) / 60, (float(r['field_off_host']) - ta) / 60, color='0.85', lw=0)
    ax.axhline(0, color='0.5', lw=0.6); ax.set_xlabel('Time (min)'); ax.set_ylabel('Spin rate (Hz)')
    ax.set_title('Spin rate vs. time (12-17/18, governor to 1 Hz)'); ax.set_xlim(0, (tb - ta) / 60)
    figs['pi1'] = img(fig)

    # P2 dgamma per pair vs time, with means +- sem bands and a side histogram
    # whole-coast pairs and between-peak pairs (0.935-0.975 Hz)
    PB = PBp
    t0p = min(p['t'] for p in pairs(G1))
    for key, P, ttl in (('pi2', pairs(G1), '12-17/18, whole-coast fits (c-O17, c-O20 out)'),
                        ('pi2b', PB, '12-17/18, fits between the drag peaks, 0.935–0.975 Hz (c-O17 kept)')):
        fig, ax = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={'width_ratios': [3, 1], 'wspace': 0.04}, sharey=True)
        for st, col, mfc in (('on', GR, GR), ('off', 'k', 'none')):
            Q = [p for p in P if p['state'] == st]; y = np.array([p['dg'] for p in Q]); m, se = y.mean(), y.std(ddof=1) / len(y) ** .5
            ax[0].plot([(p['t'] - t0p) / 3600 for p in Q], y, 'o', color=col, mfc=mfc, ms=6)
            ax[0].axhline(m, color=col, lw=1.2); ax[0].axhspan(m - se, m + se, color=col, alpha=0.2, lw=0)
            bins = np.arange(-10, 10.01, 1.5); c, b = np.histogram(y, bins); cen = (b[1:] + b[:-1]) / 2
            ax[1].errorbar(c[c > 0], cen[c > 0], xerr=np.sqrt(c[c > 0]), fmt='o', color=col, mfc=mfc, ms=6, capsize=0)
            yy = np.linspace(-10, 10, 300); sd = y.std(ddof=1)
            ax[1].plot(len(y) * 1.5 / (sd * np.sqrt(2 * np.pi)) * np.exp(-(yy - m) ** 2 / (2 * sd ** 2)), yy, color=col)
            ax[1].text(4.2, m + (2.2 if st == 'on' else -2.6), f'laser {st}', color=col, fontsize=12)
        ax[0].axhline(0, color='0.6', lw=0.6); ax[1].axhline(0, color='0.6', lw=0.6)
        ax[0].axvspan(4.2, 7.0, color='0.92', lw=0); ax[0].text(5.6, -9, 'stop / resume', ha='center', fontsize=9, color='0.4')
        ax[0].set_xlabel('Time (h)'); ax[0].set_ylabel('Δγ per pair (µHz)'); ax[1].set_xlabel('Pairs'); ax[1].set_xlim(0, 7)
        ax[0].set_ylim(-10, 10); ax[0].set_title(ttl, loc='left')
        figs[key] = img(fig)

    # P3 example pair: rotation rate and residual (µHz), 1 Hz vs 0.47 Hz, same residual scale
    def ex(C, pair):
        v = sorted([c for c in C if c['pair'] == pair], key=lambda c: -c['dir'])
        return v
    fig = plt.figure(figsize=(11, 5))
    gs = fig.add_gridspec(2, 2, height_ratios=[2.2, 1], hspace=0.08, wspace=0.28)
    for j, (C, pr, lab) in enumerate(((G1, 5, '12-17/18, 1 Hz'), (N06, 1, '12-06/07, 0.47 Hz'))):
        v = ex(C, pr); a0 = fig.add_subplot(gs[0, j]); a1 = fig.add_subplot(gs[1, j], sharex=a0)
        for c in v:
            col = BL if c['dir'] == 1 else RD
            a0.plot(c['T'] + 5, c['F'], 'o', color=col, ms=1.5, mfc='none'); a0.plot(c['T'] + 5, c['F'] - c['res'], '-', color='k', lw=0.6)
            a1.plot(c['T'] + 5, 1e6 * c['res'], '-', color=col, lw=1)
            a0.text(c['T'][-1] + 14, c['F'][-1], '+' if c['dir'] == 1 else '−', color=col, fontsize=14, ha='left', va='center', fontweight='bold')
        a1.axhline(0, color='0.6', lw=0.6); a1.set_ylim(-5000, 3000)
        a0.set_title(f"Example pair ({lab}, laser {v[0]['state']})"); a0.set_ylabel('rotation rate (Hz)')
        a1.set_ylabel('resid. (µHz)'); a1.set_xlabel('time after field off (s)'); plt.setp(a0.get_xticklabels(), visible=False)
        a0.set_xlim(0, 450)
    figs['pi3'] = img(fig)

    # P4 drag vs speed
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.plot(fF, fg, '-', color='k', lw=0.8, label='free coast from 1 Hz (12-17)')
    ax.plot(nF, ng, '.', color=GR, ms=0.6, alpha=0.4); ax.plot([], [], '.', color=GR, label='night coasts (12-17/18)')
    for m in range(13, 24):
        ax.axvline(NF / m, color=RD, lw=0.7, ls=':'); ax.text(NF / m, 690, f'{m}', color=RD, fontsize=9, ha='center')
    ax.text(0.425, 690, 'n =', color=RD, fontsize=9); ax.axvspan(0.44, 0.49, color=BL, alpha=0.08, lw=0)
    ax.text(0.465, 165, '0.47 Hz\nnights', color=BL, fontsize=9, ha='center')
    ax.set_xlim(0.42, 1.01); ax.set_ylim(150, 720); ax.legend(loc='upper left', frameon=False, fontsize=10, bbox_to_anchor=(0.12, 0.98))
    ax.set_xlabel('rotation rate f (Hz)'); ax.set_ylabel('local γ (µHz)')
    ax.set_title(f'Damping vs. spin rate: peaks at f = {NF} Hz / n')
    figs['pi4'] = img(fig)

# ---- 12-18 checks: 33.5 Hz bounce vs pair noise (12-04), and the 12.8 Hz search (12-17 free coast) ----
import glob, h5py
from scipy.signal import spectrogram
BV = os.path.join(HERE, '..', 'bounce_vs_gamma_20261218', 'pairs1204.csv')
Q = list(csv.DictReader(open(BV)))
x = np.array([float(q['d_LES_PIT_335']) for q in Q]); y = np.array([float(q['r']) for q in Q]); stq = [q['state'] for q in Q]
rB = np.corrcoef(x, y)[0, 1]; slB = np.polyfit(x, y, 1)
with plt.rc_context(PI):
    fig, ax = plt.subplots(figsize=(6.5, 4.6))
    for st, col, mfc in (('on', GR, GR), ('off', 'k', 'none')):
        m = np.array([q == st for q in stq]); ax.plot(x[m], y[m], 'o', color=col, mfc=mfc, ms=6, label=f'laser {st}')
    xx = np.linspace(x.min(), x.max(), 10); ax.plot(xx, np.polyval(slB, xx), color=RD, lw=1.2)
    ax.axhline(0, color='0.6', lw=0.6); ax.axvline(0, color='0.6', lw=0.6); ax.legend(frameon=False, fontsize=10)
    ax.set_xlabel('bounce amplitude, (−) − (+) coast (LES PIT counts)'); ax.set_ylabel('Δγ − laser-state mean (µHz)')
    ax.set_title(f'12-04/05 pairs: Δγ vs 33.5 Hz bounce (r = {rB:.2f})')
    figs['pi5'] = img(fig)

    # spectrogram and harmonic amplitudes, 12-17 free coast (FE - host offset near 23:30; ±3 s over the window)
    OFF = -315944593.0; FE = f'{DB}/2026-12-17/coast_1hz/fe'
    Tt = tr[:, 0] + 1797564000; Ft = tr[:, 1]
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6), gridspec_kw={'width_ratios': [1.3, 1]})
    for ch, col in (('LES_PIT', BL), ('LES_YAW', RD), ('LES_SUM', GR)):
        hf = h5py.File(glob.glob(f'{FE}/Y1_RDS-{ch}_IN1_DQ_*.h5')[0]); xs = hf['data'][:].astype(float)
        fr, ts, Sg = spectrogram(xs - xs.mean(), 1024, nperseg=8192, noverlap=4096)
        th = float(hf['segments/gps_start'][0]) + ts - OFF; m = (th > Tt[0]) & (th < Tt[-1]); Sg = Sg[:, m]; fro = np.interp(th[m], Tt, Ft)
        if ch == 'LES_PIT':
            b = (fr > 8) & (fr < 18)
            ax[0].pcolormesh(fro, fr[b], np.log10(Sg[b] + 1e-12), shading='auto', cmap='Greys')
            ax[0].axhline(NF, color=RD, lw=1, ls='--'); ax[0].set_xlim(fro.max(), fro.min())
            ax[0].set_xlabel('rotation rate (Hz)'); ax[0].set_ylabel('frequency (Hz)'); ax[0].set_title('LES PIT spectrogram, free coast')
            ax[0].text(0.95, 12.95, '12.8 Hz', color=RD, fontsize=10)
        Fk, Ak = [], []
        for j in range(Sg.shape[1]):
            for kk in range(6, 40):
                fk = kk * fro[j]
                if 10 < fk < 16: i = np.argmin(abs(fr - fk)); Fk.append(fk); Ak.append(np.sqrt(Sg[i - 1:i + 2, j].sum()))
        Fk, Ak = np.array(Fk), np.array(Ak); o = np.argsort(Fk); be = np.arange(10, 16.01, 0.1); med = [np.median(Ak[(Fk >= u) & (Fk < u + 0.1)]) for u in be[:-1]]
        ax[1].semilogy(be[:-1] + 0.05, np.array(med) / np.median(Ak), '-', color=col, lw=1.5, label=ch)
    ax[1].axvline(NF, color=RD, lw=1, ls='--'); ax[1].axvline(12.91, color=RD, lw=0.8, ls=':')
    ax[1].set_xlabel('harmonic frequency k·f (Hz)'); ax[1].set_ylabel('harmonic amplitude (median, rel.)'); ax[1].legend(frameon=False, fontsize=10)
    ax[1].set_title('Harmonic amplitude vs frequency (LES)'); ax[1].set_ylim(0.2, 5)
    ax[1].set_yticks([0.2, 0.5, 1, 2, 5]); ax[1].set_yticklabels(['0.2', '0.5', '1', '2', '5']); ax[1].minorticks_off()
    figs['pi6'] = img(fig)

rows = ''.join(f'<tr><td>{lab}</td><td>{f:.3f}</td><td>{S["n_off"]}/{S["n_on"]}</td><td>{S["eff"]:+.2f} ± {S["err"]:.2f}</td>'
               f'<td>{S["off"]:+.2f} ± {S["off_sem"]:.2f}</td><td>{S["sd"]:.2f}</td><td>{S["sd"] * f:.2f}</td><td>{pc:.2f}</td><td>{pc * f:.2f}</td><td>{np.median(rm):.2f}</td></tr>'
               for lab, f, S, pc, rm in (('12-17/18 governor (2 coasts out)', f1, S1, pc1, rms1),
                                         ('12-17/18, c-O17 kept', f1, S1all, np.std([c['g'] for c in N1 if (c['run'], c['name']) != ('c', 'O20')], ddof=1), rms1),
                                         ('12-17/18 between peaks, 0.935–0.975 Hz (c-O17 kept; headline)', fB, SB, pcB, rms1),
                                         ('12-06/07 (method B at 0.485)', F06, S06, pc06, rms06)))
html = open(os.path.join(HERE, 'template.html')).read().format(rows=rows, S1=S1, S06=S06, exp1=exp1, f1=f1, n1=len(G1), n06=len(N06),
                                                                rB=rB, slB0=slB[0], NF=NF, rat=(S1['sd'] * f1) / (S06['sd'] * F06), S1all=S1all, SB=SB, SB65=SB65, fB=fB, expB=expB, gBm=gBm, loo0=min(loo), loo1=max(loo), ratB=(SB['sd'] * fB) / (S06['sd'] * F06), scB=SB['sd'] * fB, SBall=SBall, SBno17=SBno17, SBmed=SBmed, sc06=S06['sd'] * F06, m1=np.median(rms1), m06=np.median(rms06), **figs)
open(sys.argv[1], 'w').write(html); print('->', sys.argv[1])
print(f"between peaks, all in-band turns: {SBall['eff']:+.2f} ± {SBall['err']:.2f} sd {SBall['sd']:.2f}")
print(f"between peaks, final passage: eff {SB['eff']:+.2f} ± {SB['err']:.2f} sd {SB['sd']:.2f} n {SB['n_off']}/{SB['n_on']}; 0.965: {SB65['eff']:+.2f} ± {SB65['err']:.2f}; loo {min(loo):+.2f}..{max(loo):+.2f}; fB {fB:.3f} gB {gBm:.1f}")
print(f"1 Hz: eff {S1['eff']:+.2f} ± {S1['err']:.2f} sd {S1['sd']:.2f}; 12-06: eff {S06['eff']:+.2f} ± {S06['err']:.2f} sd {S06['sd']:.2f}; exp {exp1:.2f}; rms {np.median(rms1):.2f}/{np.median(rms06):.2f}")
