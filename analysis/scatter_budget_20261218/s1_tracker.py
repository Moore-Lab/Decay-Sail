"""Per-coast gamma (tracker) + tracker covariates + spin-up/series covariates. usage: s1_tracker.py RUNKEY
gamma in uHz (1e-6/s). 0.47 Hz nights: constant-gamma phase fit, window field_off+20 s .. coast_end-5 s (method of bounce_repeat_20261218/s1_gamma.py).
1 Hz nights: turn-period fit of ln f on the LAST pass down through 0.935-0.975 Hz (notes.py BANDS['gB975']), window field_off+5 .. coast_end-2."""
import sys, re, numpy as np, pandas as pd
from scipy.optimize import least_squares
from common import *
key = sys.argv[1]; r = RUNS[key]; hz1 = r['hz1']; FPS = 50.0
s = series(r)
trk = pd.read_csv(trkpath(r), comment='#', usecols=['frame', 'host_time', 'angle_deg', 'r_px', 'ncc'], engine='c')
H = trk.host_time.values; FR = trk.frame.values; A = trk.angle_deg.values; RP = trk.r_px.values; NC = trk.ncc.values

def turns(t, th, d, good):
    x = d * (th - th[0]); n = np.floor(x / 360.0); idx = np.where(np.diff(n) > 0)[0]
    tc = np.array([t[i] + (360.0 * n[i + 1] - x[i]) / (x[i + 1] - x[i]) * (t[i + 1] - t[i]) for i in idx])
    bad_t = t[~good]; out = []
    for j in range(1, len(tc)):
        if bad_t.size and np.any((bad_t >= tc[j - 1]) & (bad_t <= tc[j])): continue
        out.append((0.5 * (tc[j] + tc[j - 1]), 1.0 / (tc[j] - tc[j - 1])))
    return np.array(out).reshape(-1, 2)

def phasefit(t, th):
    w0 = (th[200] - th[0]) / (t[200] - t[0])
    def res(p): return p[0] + p[1] / p[2] * (1 - np.exp(-p[2] * t)) - th
    q = least_squares(res, [th[0], w0, 2e-3], x_scale=[1, abs(w0), 1e-3])
    return q.x, np.std(q.fun)

T0, T1 = (5., 2.) if hz1 else (20., 5.)
rows = []; cache = {}
for i, c in s.iterrows():
    i0, i1 = np.searchsorted(H, [c.field_off_host + T0, c.coast_end_host - T1])
    h = H[i0:i1]; t0 = c.field_off_host + T0
    t = FR[i0:i1] / FPS; t = t + np.median(h - t) - t0     # frame-exact, s from window start
    a = A[i0:i1]; n = NC[i0:i1]; rp = RP[i0:i1]
    th = np.rad2deg(np.unwrap(np.deg2rad(a)))
    row = dict(run=key, night=r['night'], name=c['name'], pair=c.pair, pos=c.pos, dir=int(c['dir']), laser=c.laser, order_idx=i,
               host_fieldoff=c.field_off_host, n_frames=len(t), win_s=t[-1] - t[0] if len(t) else np.nan)
    if len(t) < 500: rows.append(row); continue
    ok07 = n >= 0.7
    x, rs = phasefit(t[ok07], th[ok07]); sgn = np.sign(x[1])
    tr = turns(t, th, int(c['dir']), n >= 0.5); Tt, Ff = tr[:, 0], tr[:, 1]
    row.update(gamma_pf=1e6 * x[2], phase_rms_deg=rs, sgn_ok=int(sgn == c['dir']),
               f_start_pf=abs(x[1]) / 360, f_mean=abs(th[-1] - th[0]) / 360 / (t[-1] - t[0]), f_first_turn=Ff[0], f_turnmean=Ff.mean(),
               gamma_turn_all=-1e6 * np.polyfit(Tt, np.log(Ff), 1)[0])
    if hz1:
        lo, hi = 0.935, 0.975
        sel = (Ff >= lo) & (Ff <= hi); up = np.where(Ff > hi)[0]
        if len(up): sel &= Tt > Tt[up[-1]]
        if sel.sum() >= 20:
            row.update(gamma=-1e6 * np.polyfit(Tt[sel], np.log(Ff[sel]), 1)[0], f_start=Ff[sel][0], f_fitmean=Ff[sel].mean(), t_fitstart=Tt[sel][0] + T0, n_fitturns=int(sel.sum()))
        else: row.update(gamma=np.nan, f_start=np.nan, f_fitmean=np.nan, t_fitstart=np.nan, n_fitturns=int(sel.sum()))
    else:
        row.update(gamma=1e6 * x[2], f_start=abs(x[1]) / 360, f_fitmean=row['f_mean'], t_fitstart=T0, n_fitturns=len(Ff))
    row.update(r_mean=rp.mean(), r_sd=rp.std(), ncc_mean=n.mean(), ncc_min=n.min(), frac_ncc_lt07=(n < 0.7).mean(), maxgap=np.diff(t).max())
    # series covariates
    lt = [float(v) for v in str(c.last_turns_hz).split(',') if v.strip() not in ('', 'nan')] if isinstance(c.last_turns_hz, str) else []
    row.update(f_last3=np.mean(lt) if lt else np.nan, f_start_err=row['f_start'] - r['target'], on_target=c.on_target,
               spinup_dur=c.field_off_host - c.spin_start_host, drive_to_fieldoff=np.nan, free_gb=c.free_gb)
    sr = str(c.stop_reason); row['stop_ontarget'] = int(sr.startswith('on target')); row['stop_duration'] = int(sr.startswith('duration')); row['stop_short'] = int(sr.startswith('governor short'))
    m = re.search(r'gov up duration \[([\d.]+)\]', sr); row['gov_up'] = float(m.group(1)) if m else np.nan
    m = re.search(r'gov brake duration \[([\d.]+)\]', sr); row['gov_brake'] = float(m.group(1)) if m else np.nan
    row['spinup_type'] = c.get('spinup_type', np.nan); row['spinup_s_logged'] = c.get('spinup_s', np.nan)
    row['spin_start_host'] = c.spin_start_host; row['coast_end_host'] = c.coast_end_host
    # settling: local turn fits in successive 60 s windows (time since field-off = t + T0)
    wg = []
    for w0 in range(0, 420, 60):
        m_ = (Tt + T0 >= w0) & (Tt + T0 < w0 + 60)
        wg.append(-1e6 * np.polyfit(Tt[m_], np.log(Ff[m_]), 1)[0] if m_.sum() >= 8 else np.nan)
        row[f'gw{w0}'] = wg[-1]
    rows.append(row); cache[c['name']] = np.c_[Tt + T0, Ff]
df = pd.DataFrame(rows)
# previous coast gamma / direction (within the run), and clock time
df['prev_gamma'] = df.gamma.shift(1); df['prev_dir'] = df.dir.shift(1); df['same_dir_as_prev'] = (df.dir == df.prev_dir).astype(float)
df['clock_h'] = (df.host_fieldoff - df.host_fieldoff.iloc[0]) / 3600
df['gap_prev_s'] = c_gap = df.host_fieldoff - df.host_fieldoff.shift(1)
df.to_csv(f"{HERE}/cache/coasts_s1_{key}.csv", index=False)
np.savez_compressed(f"{CACHE}/turns_{key}.npz", **{k: v for k, v in cache.items()})
print(key, len(df), 'coasts; gamma mean/sd', df.gamma.mean(), df.gamma.std(), 'nan', df.gamma.isna().sum(), 'sign ok', df.sgn_ok.mean())
