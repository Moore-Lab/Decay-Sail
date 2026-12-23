"""Independent re-analysis of the two filament block runs (read-only on the Dropbox h5). Own lock-in (complex, boxcar-free
least squares at the drive frequency), own pairing, three hypotheses for the ON effect."""
import glob, os, h5py, numpy as np
PV = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-22/zres_newrotor/postvent')
FS = 1024; F = 33.31; LAG = 3
RUNS = {'filament2 (no bias)': ('filament2', [(1482037548, 1482037725), (1482037907, 1482038081), (1482038269, 1482038447)]),
        'filament_bias (-10 V)': ('filament_bias', [(1482040029, 1482040202), (1482040390, 1482040562), (1482040727, 1482040936)])}
def load(d, ch):
    fn = glob.glob(f'{PV}/{d}/fe/Y1_RDS-{ch}_*.h5')[0]
    with h5py.File(fn, 'r') as f:
        return float(f['segments/gps_start'][0]), f['data'][:].astype(float)
def lsq(x, t):
    A = np.c_[np.cos(2*np.pi*F*t), np.sin(2*np.pi*F*t), np.ones_like(t), t - t.mean()]
    p = np.linalg.lstsq(A, x, rcond=None)[0]
    return p[0] - 1j*p[1]            # x ~ Re[X e^{i w t}]
for name, (d, on) in RUNS.items():
    t0, v1 = load(d, 'OUTS_V1_OUT_DQ')
    on = [(a - LAG, b - LAG) for a, b in on]
    # level segmentation from 0.5 s means
    b = FS//2; nb = len(v1)//b
    lev = np.round(v1[:nb*b].reshape(nb, b).mean(1)/500)*500
    segs = []; i = 0
    while i < nb:
        j = i
        while j < nb and lev[j] == lev[i]: j += 1
        if lev[i] in (1000, 4000) and (j - i)*0.5 > 10: segs.append((i*b, j*b, lev[i]))
        i = j
    print('\n===', name, ' segments', len(segs))
    out = {}
    for ch in ('YAW', 'PIT'):
        _, x = load(d, f'LES_{ch}_IN1_DQ')
        rows = []
        for s, e, L in segs:
            k0, k1 = s + 5*FS, e - FS//2          # drop first 5 s (ring time Q/(pi f0) ~ 2.4 s)
            t = np.arange(k0, k1)/FS
            V = lsq(v1[k0:k1], t); X = lsq(x[k0:k1], t)
            if abs(abs(V) - 400) > 10: continue
            rows.append((t0 + (k0 + k1)/2/FS, L, X/ (V/abs(V))))
        tm = np.array([r[0] for r in rows]); L = np.array([r[1] for r in rows]); X = np.array([r[2] for r in rows])
        out[ch] = (tm, L, X)
        for lv in (1000, 4000):
            m = L == lv
            ph = np.degrees(np.angle(X[m]))
            print(f'  {ch} V_dc {lv}: n {m.sum()}  |A| mean {abs(X[m]).mean():.2f} sd {abs(X[m]).std(ddof=1):.2f}; phase mean {np.degrees(np.angle(X[m].mean())):.1f} deg sd {ph.std(ddof=1):.1f}')
        # ratio per 4000 window vs neighbouring 1000 windows
        rho = []; rhoc = []
        for i in np.where(L == 4000)[0]:
            nbs = [j for j in (i-1, i+1) if 0 <= j < len(L) and L[j] == 1000]
            if not nbs: continue
            a1 = np.mean(abs(X[nbs]))
            rho.append((tm[i], abs(X[i])/a1))
            # detuning-corrected: a Lorentzian line gives |A| = A_res*cos(phi) with phi measured from the on-resonance phase.
            rhoc.append((tm[i], X[i], np.mean(X[nbs])))
        rho = np.array(rho); t = rho[:, 0]; r = rho[:, 1]
        x_on = np.array([any(a + 20 <= ti <= b_ for a, b_ in on) for ti in t], float)
        x_after = (t > on[0][0] + 20).astype(float)                      # persistent step at the first ON
        cum = np.array([sum(max(0, min(ti, b_) - a) for a, b_ in on) for ti in t])/180.   # cumulative ON time, units of 3 min
        pre = r[t < on[0][0]]; post = r[t > on[-1][1]]
        print(f'  {ch}: rho mean {r.mean():.2f}; before first ON {pre.mean():.2f} +- {pre.std(ddof=1)/np.sqrt(len(pre)):.2f} (n{len(pre)}); after last ON {post.mean():.2f} +- {post.std(ddof=1)/np.sqrt(len(post)):.2f} (n{len(post)}); pair sd {r.std(ddof=1):.2f}')
        for lab, reg, drift in (('reversible ON step + linear drift (author model)', x_on, True),
                                ('persistent step at first ON + linear drift', x_after, True),
                                ('persistent step at first ON, no drift', x_after, False),
                                ('per 3 min of cumulative ON time, no drift term', cum, False)):
            cols = [np.ones_like(t)] + ([(t - t.mean())/100] if drift else []) + [reg]
            A = np.c_[tuple(cols)]
            p = np.linalg.lstsq(A, r, rcond=None)[0]; res = r - A @ p
            e = np.sqrt(np.diag(np.linalg.inv(A.T @ A))*res.var(ddof=A.shape[1]))
            print(f'     {lab}: {p[-1]:+.2f} +- {e[-1]:.2f}')
    # phase difference between levels -> detuning
    tm, L, X = out['YAW']
    d_ph = np.angle(X[L == 4000].mean()) - np.angle(X[L == 1000].mean())
    print(f'  YAW phase(4000) - phase(1000) = {np.degrees(d_ph):.1f} deg')
    for ch in ('YAW', 'PIT'):
        tm, L, X = out[ch]
        print(f'  {ch} ratio of mean amplitudes {abs(X[L==4000]).mean()/abs(X[L==1000]).mean():.2f}; complex ratio of means {abs(X[L==4000].mean())/abs(X[L==1000].mean()):.2f}')
    # V2-V4
    for n in (2, 3, 4):
        _, v = load(d, f'OUTS_V{n}_OUT_DQ'); print(f'  V{n}_OUT_DQ min {v.min():.3g} max {v.max():.3g}', end=';')
    print()
