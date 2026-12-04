"""Independent re-derivation of the G1 pulse test (reviewer, 2026-12-03). Read-only on data."""
import numpy as np, pandas as pd, glob, os
from scipy.signal import savgol_filter
ROOT = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup')
NIGHTS = {'1111': ('2026-11-11/g1', 'tracker'), '1203': ('2026-12-03/g1_remeasure', 'tracker2')}
ELEC = {'V2': 'A', 'V4': 'B', 'V3': 'C'}
FRAME_LAG = 0.010   # ASSUMED: host_time stamps frame arrival; mid-exposure (15 ms) + readout ~10 ms earlier

def load(night):
    g, tr = NIGHTS[night]
    d = pd.read_csv(glob.glob(f'{ROOT}/{g}/{tr}/blob_live*.csv')[0], comment='#')
    w = pd.read_csv(glob.glob(f'{ROOT}/{g}/vsteps_*/writes.csv')[0])
    b = pd.read_csv(glob.glob(f'{ROOT}/{g}/vsteps_*/blocks.csv')[0])
    z = np.load(glob.glob(f'{ROOT}/{g}/vsteps_*/out_dq.npz')[0])
    return d, w, b, z

def pulses(night, verbose=False):
    """Field-on windows in HOST time from the front-end output record.
    FE->host map is linear (FE clock rate differs), fitted so that land-write delay sits in a 125 ms band."""
    d, w, b, z = load(night)
    fs, g0 = z['fs'].item(), z['gps0'].item()
    won, woff = w.iloc[::2].reset_index(drop=True), w.iloc[1::2].reset_index(drop=True)
    off0 = b.host_a[0] - b.fe_gps[0]
    # all ~0.25 s runs per channel in the FE record, time-ordered, matched in order to the 50 writes
    found = []
    for ch in ELEC:
        v = z[ch]; k = np.flatnonzero(np.abs(v) > 300)
        for r in np.split(k, np.flatnonzero(np.diff(k) > 5) + 1):
            if 0.2 * fs < len(r) < 0.45 * fs and g0 + r[0] / fs > won.host_t0[0] - off0 - 0.5:
                found.append((r[0], r[-1] + 1, ch, float(np.median(v[r[20]:r[-20]]))))
    found.sort()
    assert len(found) == len(won), (len(found), len(won))
    rows = []
    for i, (a0, a1, ch, pl) in enumerate(found):
        assert won[ch][i] != 0 and abs(pl - won[ch][i]) < 0.1 * won[ch][i], (i, ch, pl)
        rows.append(dict(i=i, ch=ch, el=ELEC[ch], lvl=int(won[ch][i]), w_on=won.host_t0[i], w_off=woff.host_t0[i],
                         fe_on=g0 + a0 / fs, fe_off=g0 + a1 / fs, on_samp=a0, plateau=pl))
    p = pd.DataFrame(rows)
    # linear map host = al + be*fe ; choose be minimising the spread of (host_land - write)
    x = p.fe_on.values - p.fe_on.values[0]; y = p.w_on.values
    best = None
    for be in np.linspace(0.995, 1.005, 20001):
        r = be * x - (y - y[0]); s = r.max() - r.min()
        if best is None or s < best[0]: best = (s, be, r.min())
    s, be, rmin = best
    LAT0 = 0.017   # ASSUMED minimum write->landing latency (brief: grid + 15-20 ms)
    host_on = y[0] + be * x - rmin + LAT0
    p['t_on'] = host_on; p['t_off'] = host_on + be * (p.fe_off - p.fe_on)
    p['delay_ms'] = (p.t_on - p.w_on) * 1e3
    if verbose:
        print(night, 'FE/host rate', 1 / be, 'delay band width ms', s * 1e3, 'grid phase (samples mod 128)', np.unique(p.on_samp % 128))
    return p

def track(night):
    d = load(night)[0]
    t = d.host_time.values - FRAME_LAG
    th = np.deg2rad(d.angle_deg.values)
    return t, th, d

def track(night):
    """Frame times from the camera clock (linear map to host, lower envelope), minus FRAME_LAG."""
    g, tr = NIGHTS[night]
    d = load(night)[0]
    c = pd.read_csv(glob.glob(f'{ROOT}/{g}/{tr}/output_basler*.csv')[0])
    n = min(len(c), len(d)); d = d.iloc[:n].reset_index(drop=True); c = c.iloc[:n]
    assert np.allclose(c.host_time.values, d.host_time.values)
    cam = (c.cam_timestamp_ns.values - c.cam_timestamp_ns.values[0]) * 1e-9; h = d.host_time.values
    be = np.polyfit(cam, h - h[0], 1)[0]
    for _ in range(3):   # lower envelope: refit on the earliest-arriving 20 %
        r = h - h[0] - be * cam; m = r < np.quantile(r, 0.2); be2, al = np.polyfit(cam[m], (h - h[0])[m], 1); be = be2
    r = h - h[0] - be * cam
    t = h[0] + be * cam + np.quantile(r, 0.02) - FRAME_LAG
    return t, np.deg2rad(d.angle_deg.values), d

NP = 7  # trap polynomial order
def basis(x):  # x = theta - theta_c (rad)
    return np.vstack([x ** k for k in range(NP + 1)]).T

def fit_trap(t, th, quiet, thc):
    """Regress SG-derived theta'' on poly(theta) and theta' using quiet samples only (measured -> derived)."""
    dt = np.median(np.diff(t))
    w = savgol_filter(th, 11, 4, deriv=1, delta=dt); acc = savgol_filter(th, 11, 4, deriv=2, delta=dt)
    X = np.hstack([basis(th[quiet] - thc), -w[quiet][:, None]])
    c, *_ = np.linalg.lstsq(X, acc[quiet], rcond=None)
    return c[:-1], c[-1], (acc[quiet] - X @ c).std()

def simulate(tt, th0, w0, cF, gam, thc, a=0.0, t_on=None, t_off=None, h=0.004):
    """RK4 of theta'' = F(theta) - gam*theta' + a*[t_on<t<t_off]; returns theta at times tt (tt[0] = start)."""
    def f(t, y):
        x = y[0] - thc; F = 0.0
        for k in range(NP, -1, -1): F = F * x + cF[k]
        if a and t_on <= t < t_off: F += a
        return np.array([y[1], F - gam * y[1]])
    # break the grid at the pulse edges so the step discontinuity is exact
    edges = [tt[0], tt[-1]] + ([t_on, t_off] if a is not None and t_on is not None else [])
    edges = sorted(set(e for e in edges if tt[0] <= e <= tt[-1]))
    T = [tt[0]]; Y = [np.array([th0, w0])]
    for e0, e1 in zip(edges[:-1], edges[1:]):
        n = max(1, int(np.ceil((e1 - e0) / h))); hh = (e1 - e0) / n; y = Y[-1]
        for i in range(n):
            tc = e0 + i * hh + 1e-12
            k1 = f(tc, y); k2 = f(tc + hh / 2, y + hh / 2 * k1); k3 = f(tc + hh / 2, y + hh / 2 * k2); k4 = f(e0 + (i + 1) * hh - 1e-9, y + hh * k3)
            y = y + hh / 6 * (k1 + 2 * k2 + 2 * k3 + k4); T.append(e0 + (i + 1) * hh); Y.append(y)
    T = np.array(T); Y = np.array(Y)
    return np.interp(tt, T, Y[:, 0])

from scipy.optimize import least_squares
def fit_pulse(t, th, t_on, t_off, cF, gam, thc, W=1.0):
    m = (t >= t_on - W) & (t <= t_off + W); tt = t[m]; y = th[m]
    if m.sum() < 0.9 * (t_off - t_on + 2 * W) / 0.02: return None
    w0 = (y[3] - y[0]) / (tt[3] - tt[0])
    fun = lambda q: simulate(tt, q[0], q[1], cF, gam, thc, q[2], t_on, t_off) - y
    r = least_squares(fun, [y[0], w0, 0.0], x_scale=[0.01, 0.01, 0.01])
    i_mid = np.argmin(abs(tt - (t_on + t_off) / 2))
    J = r.jac; cov = np.linalg.inv(J.T @ J) * (r.fun @ r.fun) / (len(y) - 3)
    return dict(a=r.x[2], a_err=np.sqrt(cov[2, 2]), th_mid=np.rad2deg(y[i_mid]),
                w_mid=np.rad2deg((y[i_mid + 2] - y[i_mid - 2]) / (tt[i_mid + 2] - tt[i_mid - 2])), res_deg=np.rad2deg(r.fun.std()))
