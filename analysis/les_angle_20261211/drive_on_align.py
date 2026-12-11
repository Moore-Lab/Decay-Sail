"""Check 1: refit the FE->host offset inside each field-on window (scan +-1 s around the coast's offset), self-map R2.
Check 4: R2 in sliding 4 s windows with that offset, using a map fitted on the following field-off coast."""
import sys, numpy as np, les_common as L, fit_offset as F, ekf as E
K, dec = 8, 8
rows = {r['name']: r for r in L.series()}
for te in sys.argv[1:]:
    o2 = F.run(te, chans=('PIT',))['PIT'][0]; r = rows[te]
    h0, h1 = float(r['spin_start_host']) + 3, float(r['field_off_host']) - 1
    tp, xp = L.les('PIT', h0 - o2 - 2, h1 - o2 + 2); _, xy = L.les('YAW', h0 - o2 - 2, h1 - o2 + 2)
    z = E.blockmean(xp + xy, dec); t2 = E.blockmean(tp, dec)
    tT, aT, nT = L.tracker(); m = (tT > h0 - 10) & (tT < h1 + 10); tu = np.unwrap(np.radians(aT[m])); tt = tT[m]
    sel = (t2 + o2 > h0) & (t2 + o2 < h1)
    def r2(off, zz=z, tsel=sel):
        th = np.interp(t2[tsel] + off, tt, tu); A = F.design(th, K); c = np.linalg.lstsq(A, zz[tsel], rcond=None)[0]
        return 1 - (zz[tsel] - A @ c).var() / zz[tsel].var()
    g = np.arange(-1.0, 1.0, 0.01); sc = [r2(o2 + d) for d in g]; j = int(np.argmax(sc))
    g2 = np.arange(g[j] - 0.01, g[j] + 0.01, 0.001); sc2 = [r2(o2 + d) for d in g2]; k = int(np.argmax(sc2)); dbest = g2[k]
    print(f'{te}: field-on {h1-h0:.0f} s; self-map R2 at coast offset {r2(o2):.3f}; best offset shift {dbest*1e3:+.0f} ms -> R2 {sc2[k]:.3f}', flush=True)
    # sliding windows with the best offset, map from the following field-off coast (its own offset)
    hc0, hc1 = float(r['field_off_host']) + 2, float(r['field_off_host']) + 120
    tc, xc = L.les('PIT', hc0 - o2, hc1 - o2); _, yc = L.les('YAW', hc0 - o2, hc1 - o2)
    zc = E.blockmean(xc + yc, dec); tcc = E.blockmean(tc, dec); mm = (tT > hc0 - 5) & (tT < hc1 + 5)
    A = F.design(np.interp(tcc + o2, tT[mm], np.unwrap(np.radians(aT[mm]))), K); C = np.linalg.lstsq(A, zc, rcond=None)[0]
    th = np.interp(t2 + o2 + dbest, tt, tu); res = z - F.design(th, K) @ C
    out = []
    for s in np.arange(h0, h1 - 4, 4.0):
        w = (t2 + o2 > s) & (t2 + o2 < s + 4)
        f = np.diff(th[w][[0, -1]])[0] / 4 / (2 * np.pi)
        out.append(f'{s-h0:3.0f}s f{f:+.2f} R2 {1-res[w].var()/z[w].var():+.2f}')
    print('   sliding 4 s (coast map, best offset):', ' | '.join(out), flush=True)
