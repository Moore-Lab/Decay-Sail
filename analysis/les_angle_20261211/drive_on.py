"""Does the drive contaminate LES? Map fitted on a field-off coast; applied to the field-on spin-up that preceded each
test coast (spin_start_host -> field_off_host). Clock offset from the coast's own fit (same clock, minutes apart).
Reports map R2 on drive-off vs drive-on, and how much of the drive-on residual the electrode outputs V2-V4 explain."""
import sys, numpy as np, h5py, les_common as L, fit_offset as F, invert as I, ekf as E
K, dec = 8, 8
def outdq(ch, fe0, fe1):
    p = L.D + f'/fe/Y1_RDS-OUTS_{ch}_OUT_DQ_1480468629_1480521890.h5'
    with h5py.File(p) as f:
        g0 = f['segments/gps_start'][0]; i0, i1 = int((fe0 - g0) * 1024), int((fe1 - g0) * 1024)
        return f['data'][i0:i1].astype(float)
rows = {r['name']: r for r in L.series()}
for tr, te in zip(sys.argv[1::2], sys.argv[2::2]):
    o = F.run(tr, chans=('PIT',))['PIT'][0]
    tf, X, tt, tu = I.load(tr, o); z = E.blockmean(X.sum(1), dec); t = E.blockmean(tf, dec)
    A = F.design(np.interp(t + o, tt, tu), K); C = np.linalg.lstsq(A, z, rcond=None)[0]; r2off = 1 - (z - A @ C).var() / z.var()
    o2 = F.run(te, chans=('PIT',))['PIT'][0]; r = rows[te]
    h0, h1 = float(r['spin_start_host']) + 3, float(r['field_off_host']) - 1
    tp, xp = L.les('PIT', h0 - o2, h1 - o2); _, xy = L.les('YAW', h0 - o2, h1 - o2)
    zz = E.blockmean(xp + xy, dec); t2 = E.blockmean(tp, dec)
    tT, aT, nT = L.tracker(); m = (tT > h0 - 5) & (tT < h1 + 5)
    th = np.interp(t2 + o2, tT[m], np.unwrap(np.radians(aT[m])))
    res = zz - F.design(th, K) @ C; r2on = 1 - res.var() / zz.var()
    V = np.c_[[E.blockmean(outdq(c, h0 - o2, h1 - o2), dec)[:len(res)] for c in ('V2', 'V3', 'V4')]].T
    V = np.c_[np.ones(len(V)), V, V ** 2]; n = min(len(V), len(res))
    cV = np.linalg.lstsq(V[:n], res[:n], rcond=None)[0]; fr = 1 - (res[:n] - V[:n] @ cV).var() / res[:n].var()
    w = np.diff(th[[0, -1]])[0] / (t2[-1] - t2[0]) / (2 * np.pi)
    print(f'{tr}(off)->{te} spin-up {h1-h0:.0f} s, mean {w:+.2f} Hz: map R2 drive-off {r2off:.3f}, drive-on {r2on:.3f}; '
          f'residual sd off {np.sqrt((z-A@C).var()):.0f} on {res.std():.0f}; V2-V4 (lin+sq) explain {fr*100:.1f} % of drive-on residual', flush=True)
