# Phase of each electrode's push pattern against the tracker angle (m=16 harmonic), block (OUT_DQ) vs push map.
import sys, glob, numpy as np, h5py, pandas as pd
d = sys.argv[1]
def ld(c):
    f = h5py.File(glob.glob(f'{d}/fe/Y1_RDS-OUTS_{c}_OUT_DQ_*.h5')[0]); return f['data'][:], f.attrs['sample_rate'], f.attrs['gps_start']
V = {}; 
for c in ('V2', 'V4', 'V3'): V[c], fs, g0 = ld(c)
t = g0 + np.arange(len(V['V2'])) / fs
lines = [l for l in open(glob.glob(f'{d}/govern_*.csv')[0]) if not l.startswith(('M,', '#'))]
hdr = lines[0].strip().split(','); g = pd.DataFrame([l.rstrip('\n').split(',')[:len(hdr)] for l in lines[1:]], columns=hdr).replace('', np.nan)
for c in ('frame_t', 'angle', 'ncc'): g[c] = g[c].astype(float)
g = g[g.ncc >= 0.8]
c0, c1, ct = np.loadtxt(sys.argv[2] + '/' + (sys.argv[4] if len(sys.argv) > 4 else 'clock.txt')); off = lambda h: c0 + c1 * (h - ct)   # FE - host, from push_angles.py
fe = (g.frame_t + off(g.frame_t)).values; th = np.unwrap(np.radians(g.angle.values))
K0, C8, S8, C16, S16 = 0.0022, 0.085, -0.0898, -0.58, 0.0043; SH = {'V2': 0.0, 'V4': -15.0, 'V3': 15.0}
m = (t > fe[0] + 5) & (t < fe[-1] - 5)   # feed frames only (govern csv)
thi = np.interp(t[m], fe, th)                        # tracker angle at each FE sample (rad)
def F(x): x = 8 * x; return K0 + C8*np.cos(x) + S8*np.sin(x) + C16*np.cos(2*x) + S16*np.sin(2*x)
deg = np.degrees(thi)
v = np.stack([F(np.radians(deg - SH[c])) for c in ('V2', 'V4', 'V3')]); pmax = abs(K0)+np.hypot(C8,S8)+np.hypot(C16,S16)
mc = np.argmax(v, 0); mc[v.max(0) <= 0.15 * pmax] = -1
w = np.gradient(np.unwrap(thi)) * fs                 # rad/s
for i, c in enumerate(('V2', 'V4', 'V3')):
    blk = (V[c][m] > 1600).astype(float); mp = (mc == i).astype(float)
    zb = np.mean((blk - blk.mean()) * np.exp(-16j * thi)); zm = np.mean((mp - mp.mean()) * np.exp(-16j * thi))
    dph = -np.angle(zb / zm)                           # rad of the 16th harmonic; + = block later in angle
    print(f'{c}: block |z| {abs(zb):.3f}, map |z| {abs(zm):.3f}; block pushes sit {np.degrees(dph)/16:+.2f} deg of rotor angle '
          f'after the map (~{np.degrees(dph)/16/np.degrees(np.median(w))*1e3:+.0f} ms at {np.degrees(np.median(w)):.0f} deg/s)')
agree = np.mean(np.stack([(V[c][m] > 1600) for c in ('V2','V4','V3')]).argmax(0)[(V['V2'][m]>1600)|(V['V4'][m]>1600)|(V['V3'][m]>1600)] == mc[(V['V2'][m]>1600)|(V['V4'][m]>1600)|(V['V3'][m]>1600)])
print(f'agreement (block on-electrode = map choice at tracker angle, no shift): {agree*100:.1f} %')
# plot: fraction of time each channel is on vs rotor angle mod 22.5 deg (the m=16 period), block vs map (intended wiring)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ph = np.mod(deg, 22.5); bins = np.linspace(0, 22.5, 46); cen = (bins[1:] + bins[:-1]) / 2
fig, ax = plt.subplots(3, 1, figsize=(9, 8), sharex=True)
for i, (c, lab) in enumerate((('V2', 'A'), ('V4', 'B'), ('V3', 'C'))):
    blk = V[c][m] > 1600
    hb = np.histogram(ph[blk], bins)[0] / np.maximum(np.histogram(ph, bins)[0], 1)
    for j, (cc, l2, col) in enumerate((('V2', 'A', 'C0'), ('V4', 'B', 'C1'), ('V3', 'C', 'C2'))):
        hm = np.histogram(ph[mc == j], bins)[0] / np.maximum(np.histogram(ph, bins)[0], 1)
        ax[i].plot(cen, hm, '--', color=col, lw=1, label=f'map: {l2} should be on')
    ax[i].fill_between(cen, hb, step='mid', color='k', alpha=0.35, label=f'block output on {c}')
    ax[i].set_ylabel(f'{c} on (fraction)'); ax[i].legend(fontsize=7, loc='upper right')
ax[0].set_title(sys.argv[3] + ' (outputs off): where in rotor angle each output is on, vs the push map (A=V2, B=V4, C=V3)')
ax[2].set_xlabel('rotor angle mod 22.5 deg (tracker)'); fig.tight_layout(); fig.savefig(sys.argv[2] + '/push_vs_angle.png', dpi=110)
