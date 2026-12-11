"""Field-on spin-up windows: fit a map on the field-on data itself (harmonics of theta), plus slow baseline, and report
R2; compare LES mean/rms field-on vs the following field-off coast. Also the last 10 s before field-off (steady ~0.5 Hz)."""
import sys, numpy as np, les_common as L, fit_offset as F, ekf as E
K, dec = 8, 8
rows = {r['name']: r for r in L.series()}
for te in sys.argv[1:]:
    o2 = F.run(te, chans=('PIT',))['PIT'][0]; r = rows[te]
    for lab, h0, h1 in (('on-all', float(r['spin_start_host']) + 3, float(r['field_off_host']) - 1),
                        ('on-last10', float(r['field_off_host']) - 11, float(r['field_off_host']) - 1),
                        ('off-first10', float(r['field_off_host']) + 2, float(r['field_off_host']) + 12)):
        tp, xp = L.les('PIT', h0 - o2, h1 - o2); _, xy = L.les('YAW', h0 - o2, h1 - o2); _, xs = L.les('SUM', h0 - o2, h1 - o2)
        z = E.blockmean(xp + xy, dec); t2 = E.blockmean(tp, dec)
        tT, aT, nT = L.tracker(); m = (tT > h0 - 5) & (tT < h1 + 5)
        th = np.interp(t2 + o2, tT[m], np.unwrap(np.radians(aT[m])))
        tt = (t2 - t2[0]) / (t2[-1] - t2[0])
        A = np.c_[F.design(th, K), tt, tt ** 2]; c = np.linalg.lstsq(A, z, rcond=None)[0]
        r2 = 1 - (z - A @ c).var() / z.var()
        amp2 = np.hypot(c[3], c[4])
        print(f'{te} {lab:11s}: f {np.diff(th[[0,-1]])[0]/(t2[-1]-t2[0])/(2*np.pi):+.2f} Hz, mean z {z.mean():7.0f}, sd {z.std():5.0f}, '
              f'self-map R2 {r2:.3f}, 2f amp {amp2:5.0f}, SUM mean {xs.mean():.0f}', flush=True)
