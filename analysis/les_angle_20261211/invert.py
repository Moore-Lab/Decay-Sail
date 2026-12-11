"""Angle from LES: fit the harmonic map on a training window, then track theta on a test window by
predict (alpha-beta) + local search of the map, sample by sample, as a front-end block could. Score vs the tracker.
usage: python3 invert.py TRAIN_COAST TEST_COAST [lp_hz] [decim]"""
import sys, numpy as np, les_common as L, fit_offset as F

def load(name, off):
    row = [r for r in L.series() if r['name'] == name][0]
    h0, h1 = L.coast_window(row, pad=20)
    t, a, n = L.tracker(); m = (t > h0 - 5) & (t < h1 + 5)
    tp, xp = L.les('PIT', h0 - off, h1 - off); _, xy = L.les('YAW', h0 - off, h1 - off)
    return tp, np.c_[xp, xy], t[m], np.unwrap(np.radians(a[m]))

def lowpass(x, fc, fs):
    if fc <= 0: return x
    al = 1 - np.exp(-2 * np.pi * fc / fs); y = np.empty_like(x); y[0] = x[0]
    for i in range(1, len(x)): y[i] = y[i - 1] + al * (x[i] - y[i - 1])
    return y

def fit_map(tf, X, off, th_t, th_u):
    th = np.interp(tf + off, th_t, th_u); A = F.design(th)
    C = np.linalg.lstsq(A, X, rcond=None)[0]; sd = (X - A @ C).std(0)
    return C, sd

def track(tf, X, C, sd, th0, w0, decim, win=np.radians(25)):
    fs = L.FS / decim; dt = 1 / fs
    grid = np.linspace(-win, win, 201)
    th, w = th0, w0; out = np.empty(len(tf)); a_, b_ = 0.3, 0.02
    for i in range(len(tf)):
        thp = th + w * dt
        cand = thp + grid
        pred = F.design(cand) @ C
        e = (((pred - X[i]) / sd) ** 2).sum(1)
        meas = cand[np.argmin(e)]
        r = meas - thp
        th = thp + a_ * r; w = w + b_ * r / dt
        out[i] = th
    return out

if __name__ == '__main__':
    tr, te = sys.argv[1], sys.argv[2]; lp = float(sys.argv[3]) if len(sys.argv) > 3 else 20; dec = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    o_tr = F.run(tr, chans=('PIT',))['PIT'][0]; o_te = F.run(te, chans=('PIT',))['PIT'][0]
    tf, X, tt, tu = load(tr, o_tr)
    Xl = np.c_[lowpass(X[:, 0], lp, L.FS), lowpass(X[:, 1], lp, L.FS)]
    C, sd = fit_map(tf[::dec], Xl[::dec], o_tr, tt, tu)
    tf2, X2, tt2, tu2 = load(te, o_te)
    X2l = np.c_[lowpass(X2[:, 0], lp, L.FS), lowpass(X2[:, 1], lp, L.FS)][::dec]; tf2 = tf2[::dec]
    ref = np.interp(tf2 + o_te, tt2, tu2)
    w0 = (ref[50] - ref[0]) / (tf2[50] - tf2[0])
    est = track(tf2, X2l, C, sd, ref[0], w0, dec)
    err = np.degrees(est - ref); keep = slice(int(5 * L.FS / dec), None)    # drop 5 s settling
    e = err[keep]; bias = np.median(e)
    # wrap error to nearest multiple of 180 to expose branch slips (LES is mostly 2f)
    slips = np.round((e - bias) / 180.0)
    print(f'train {tr} test {te} lp {lp} Hz fs {L.FS/dec:.0f} Hz: bias {bias:+.2f} deg (includes lowpass lag), '
          f'rms {np.std(e-bias):.2f} deg, p95 |err| {np.percentile(abs(e-bias),95):.2f}, max {abs(e-bias).max():.1f}; '
          f'samples off by a 180 deg branch {np.mean(slips!=0)*100:.2f} %')
    np.savez(f'invert_{tr}_{te}_lp{lp:g}.npz', t=tf2, err=err, ref=ref, est=est)
