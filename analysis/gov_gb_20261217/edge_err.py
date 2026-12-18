# Each rising edge of V2/V4/V3 OUT_DQ during the feed: tracker angle at the edge minus where the map's sector for that
# electrode starts (deg, wrapped to +-11.25). Spread and dependence on FE time mod 1/8 s and mod 1/16 s.
import sys, glob, numpy as np, h5py, pandas as pd
d, r = sys.argv[1], sys.argv[2]
V = {}
for c in ('V2', 'V4', 'V3'):
    f = h5py.File(glob.glob(f'{d}/fe/Y1_RDS-OUTS_{c}_OUT_DQ_*.h5')[0]); V[c] = f['data'][:]; fs = f.attrs['sample_rate']; g0 = f.attrs['gps_start']
lines = [l for l in open(glob.glob(f'{d}/govern_*.csv')[0]) if not l.startswith(('M,', '#'))]
hdr = lines[0].strip().split(','); g = pd.DataFrame([l.rstrip('\n').split(',')[:len(hdr)] for l in lines[1:]], columns=hdr).replace('', np.nan)
for c in ('frame_t', 'angle', 'ncc'): g[c] = g[c].astype(float)
g = g[g.ncc >= 0.8]
c0, c1, ct = np.loadtxt(r + '/clock_fixeddrift.txt'); fe = (g.frame_t + c0 + c1 * (g.frame_t - ct)).values
th = np.degrees(np.unwrap(np.radians(g.angle.values)))
start = {'V2': 7.5, 'V4': 15.0, 'V3': 0.0}          # map sector starts (deg mod 22.5) read off push_vs_angle.png: A 7.5, B 15, C 0/22.5
for c in V:
    e = np.flatnonzero(np.diff((V[c] > 1600).astype(int)) == 1) + 1; te = g0 + e / fs
    k = (te > fe[0] + 5) & (te < fe[-1] - 5); te = te[k]
    a = np.interp(te, fe, th); err = (a - start[c] + 11.25) % 22.5 - 11.25
    p8 = (te % 0.125) / 0.125
    lo, hi = err[p8 < 0.5], err[p8 >= 0.5]
    print(f'{r} {c}: {len(err)} edges, err median {np.median(err):+.2f} deg, IQR {np.percentile(err,25):+.1f}..{np.percentile(err,75):+.1f}; '
          f'half-cycle medians of FE t mod 1/8 s: {np.median(lo):+.2f} / {np.median(hi):+.2f}')
