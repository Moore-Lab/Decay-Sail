# Same m=16 phase measure as phase_check.py, for the brake_offsets spin-up (outputs ON, the method that does spin it):
# where in tracker angle do its pushes sit relative to the map? Usage: spin_phase.py DATA RUNDIR [clockfile]
import sys, glob, numpy as np, h5py, pandas as pd
d = sys.argv[1]
def ld(c):
    f = h5py.File(glob.glob(f'{d}/fe/Y1_RDS-OUTS_{c}_OUT_DQ_*.h5')[0]); return f['data'][:], f.attrs['sample_rate'], f.attrs['gps_start']
V = {}
for c in ('V2', 'V4', 'V3'): V[c], fs, g0 = ld(c)
t = g0 + np.arange(len(V['V2'])) / fs
c0, c1, ct = np.loadtxt(sys.argv[2] + '/' + (sys.argv[3] if len(sys.argv) > 3 else 'clock.txt')); off = lambda h: c0 + c1 * (h - ct)
b = pd.read_csv(glob.glob(f'{d}/spin/brake_*.csv')[0], comment='#'); b = b[b.ncc >= 0.8]
fe = (b.frame_t + off(b.frame_t)).values; th = np.unwrap(np.radians(b.angle.values))
w = np.gradient(th) / np.gradient(b.frame_t.values)
fast = np.degrees(np.abs(w)) > 100                     # spinning part (> ~0.28 Hz)
m = (t > fe[fast][0]) & (t < fe[fast][-1]); thi = np.interp(t[m], fe, th)
K0, C8, S8, C16, S16 = 0.0022, 0.085, -0.0898, -0.58, 0.0043; SH = {'V2': 0.0, 'V4': -15.0, 'V3': 15.0}
def F(x): x = 8 * x; return K0 + C8*np.cos(x) + S8*np.sin(x) + C16*np.cos(2*x) + S16*np.sin(2*x)
v = np.stack([F(thi - np.radians(SH[c])) for c in ('V2', 'V4', 'V3')]); pmax = abs(K0)+np.hypot(C8,S8)+np.hypot(C16,S16)
mc = np.argmax(v, 0); mc[v.max(0) <= 0.15 * pmax] = -1
for i, c in enumerate(('V2', 'V4', 'V3')):
    blk = (V[c][m] > 1600).astype(float); mp = (mc == i).astype(float)
    zb = np.mean((blk - blk.mean()) * np.exp(-16j * thi)); zm = np.mean((mp - mp.mean()) * np.exp(-16j * thi))
    print(f'{c}: pushes sit {-np.degrees(np.angle(zb / zm))/16:+.2f} deg of rotor angle after the map (|z| {abs(zb):.3f}, on {blk.mean():.2f})')
