# m=16 phase of V2 pushes vs the map, per 60 s window of the feed (does the push timing wander during the run?)
import sys, glob, numpy as np, h5py, pandas as pd
d = sys.argv[1]
f = h5py.File(glob.glob(f'{d}/fe/Y1_RDS-OUTS_V2_OUT_DQ_*.h5')[0]); V2 = f['data'][:]; fs = f.attrs['sample_rate']; g0 = f.attrs['gps_start']
t = g0 + np.arange(len(V2)) / fs
lines = [l for l in open(glob.glob(f'{d}/govern_*.csv')[0]) if not l.startswith(('M,', '#'))]
hdr = lines[0].strip().split(','); g = pd.DataFrame([l.rstrip('\n').split(',')[:len(hdr)] for l in lines[1:]], columns=hdr).replace('', np.nan)
for c in ('frame_t', 'angle', 'ncc'): g[c] = g[c].astype(float)
g = g[g.ncc >= 0.8]
c0, c1, ct = np.loadtxt(sys.argv[2] + '/clock_fixeddrift.txt'); fe = (g.frame_t + c0 + c1 * (g.frame_t - ct)).values
th = np.unwrap(np.radians(g.angle.values))
K0, C8, S8, C16, S16 = 0.0022, 0.085, -0.0898, -0.58, 0.0043
for a in np.arange(fe[0] + 5, fe[-1] - 60, 60):
    m = (t > a) & (t < a + 60); thi = np.interp(t[m], fe, th)
    x = 8 * thi; v = K0 + C8*np.cos(x) + S8*np.sin(x) + C16*np.cos(2*x) + S16*np.sin(2*x)
    blk = (V2[m] > 1600).astype(float)
    zb = np.mean((blk - blk.mean()) * np.exp(-16j * thi)); zm = np.mean((v - v.mean()) * np.exp(-16j * thi))
    print(f'{a - fe[0]:4.0f} s: V2 phase {-np.degrees(np.angle(zb / zm)) / 16:+6.2f} deg, |z| {abs(zb):.3f}, on {blk.mean():.2f}')
