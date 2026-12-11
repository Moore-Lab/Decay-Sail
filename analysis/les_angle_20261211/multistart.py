"""Separate acquisition from tracking: restart the EKF at several points of a test coast (each run 40 s, first 5 s
discarded), with the map fitted on a training coast. Lock = mod-180 rms < 10 deg over the scored 35 s.
usage: python3 multistart.py TRAIN TEST [TRAIN TEST ...]"""
import sys, numpy as np, les_common as L, fit_offset as F, invert as I, ekf as E, ekf2 as E2
dec, sa, K = 8, 0.5, 8
def prep(name):
    o = F.run(name, chans=('PIT',))['PIT'][0]
    tf, X, tt, tu = I.load(name, o)
    z = E.blockmean(X.sum(1), dec); t = E.blockmean(tf, dec)
    return o, z, t, np.interp(t + o, tt, tu), tt, tu
a = sys.argv[1:]
for tr, te in zip(a[::2], a[1::2]):
    o, zt, t, th, tt, tu = prep(tr)
    A = F.design(th, K); C = np.linalg.lstsq(A, zt, rcond=None)[0]; R = (zt - A @ C).var()
    m = (tt > t[0] + o) & (tt < t[-1] + o); co, _, _ = E2.fit_alpha(tt[m], tu[m])
    o2, z, t2, ref, _, _ = prep(te); dt = dec / L.FS
    res = []
    for s0 in np.arange(10, (t2[-1] - t2[0]) - 45, 30):
        i0, i1 = int(s0 / dt), int((s0 + 40) / dt)
        w0 = (ref[i0 + 10] - ref[i0]) / (10 * dt)
        est, w = E2.ekf2(z[i0:i1], dt, C, K, R, ref[i0], w0, sa, co)
        _, m180 = E2.score(est, ref[i0:i1], dt)
        res.append(m180.std())
    res = np.array(res); ok = res < 10
    print(f'{tr}->{te}: lock {ok.sum()}/{len(ok)} starts; locked rms median {np.median(res[ok]) if ok.any() else np.nan:.2f} deg, '
          f'worst locked {res[ok].max() if ok.any() else np.nan:.2f}', flush=True)
