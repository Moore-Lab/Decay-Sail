import sys, csv, re
import numpy as np, h5py
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
d = sys.argv[1]
f = h5py.File(d + '/s1_fe/Y1_RDS-OUTS_V1_OUT_DQ_1481578272_1481579858.h5')
x = f['data'][:]; fs = f.attrs['sample_rate']; g0 = f.attrs['gps_start']
t = g0 + np.arange(len(x)) / fs
sched = list(csv.DictReader(l for l in open(d + '/ctr_probe_sweep_20261217_110008_schedule.csv') if not l.startswith('#')))
ev = list(csv.DictReader(l for l in open(d + '/ctr_probe_sweep_20261217_110008.csv') if not l.startswith('#')))
on = float(ev[0]['fe_gps'])

# per-segment fit: const + sine at scheduled freq, skip first 3 s (2 s ramp)
rows = []
for s in sched:
    a = float(s['fe_gps_start']); fr = float(s['freq'])
    m = (t > a + 3) & (t < a + 15)
    tt = t[m] - a
    A = np.c_[np.ones(m.sum()), np.sin(2*np.pi*fr*tt), np.cos(2*np.pi*fr*tt)]
    c, *_ = np.linalg.lstsq(A, x[m], rcond=None)
    r = x[m] - A @ c
    rows.append((a, int(s['vdc']), fr, c[0], np.hypot(c[1], c[2]), r.std(), np.abs(r).max()))
rows = np.array(rows)
print('segments', len(rows))
for v in (1200, 4000):
    k = rows[:, 1] == v
    print(v, 'offset %.2f-%.2f' % (rows[k,3].min(), rows[k,3].max()), 'amp %.2f-%.2f' % (rows[k,4].min(), rows[k,4].max()),
          'resid rms max %.3f, |resid| max %.3f' % (rows[k,5].max(), rows[k,6].max()))

# step edge timing: time to reach midpoint after each vdc change
edges = []
for e in ev:
    mm = re.match(r'vdc (\d+)', e['event'])
    if not mm: continue
    g = float(e['fe_gps'])
    w = (t > g - 2) & (t < g + 4)
    if w.sum() == 0: continue
    lo = np.median(x[(t > g - 1.5) & (t < g - 0.2)]) if ((t > g - 1.5) & (t < g - 0.2)).any() else 0
    edges.append((g, lo, int(mm.group(1))))

# driver reads (5 s caget, host clock EST) -> FE via output_on 11:00:09
drv = []
for l in open(d + '/s1_prep/go2_driver.txt'):
    mm = re.match(r'(\d+):(\d+):(\d+) EXCMON (\S+) OFFSET (\S+) SW2R (\S+) OUTMON (\S+)', l)
    if mm:
        h, mi, se = map(int, mm.groups()[:3]); exc, off, sw, out = map(float, mm.groups()[3:])
        drv.append((on + (h*3600+mi*60+se) - (11*3600+0*60+9), exc, off, sw, out))
drv = np.array(drv)

fig, ax = plt.subplots(4, 1, figsize=(11, 13))
# 1 full run
k = (t > on - 20) & (t < rows[-1,0] + 30)
dec = 64
xx = x[k][: (k.sum()//dec)*dec].reshape(-1, dec); tt = t[k][: (k.sum()//dec)*dec].reshape(-1, dec)[:, 0] - on
ax[0].fill_between(tt, xx.min(1), xx.max(1), color='C0', lw=0, label='V1_OUT_DQ (recorded, min-max)')
plan_t = [rows[0,0]-on-18, rows[0,0]-on] ; plan_v=[1200,1200]
ax[0].step(rows[:,0]-on, rows[:,1], where='post', color='k', lw=0.8, label='planned V_dc')
ax[0].set_xlabel('s after output on (11:00:09 EST)'); ax[0].set_ylabel('counts'); ax[0].legend(loc='center right')
ax[0].set_title('S1 12-17: V1 output, whole run (64 segments, 15 s each)')
# 2 zoom one step 1200->4000
g = rows[3,0]
w = (t > g - 1) & (t < g + 4)
ax[1].plot(t[w]-g, x[w], lw=0.6, label='V1_OUT_DQ')
ax[1].axvspan(0, 2, color='orange', alpha=0.2, label='2 s offset ramp (TRAMP)')
ax[1].set_xlabel('s after segment start (V_dc 1200 -> 4000)'); ax[1].set_ylabel('counts'); ax[1].legend(loc='lower right')
ax[1].set_title('Zoom on one V_dc step')
# 3 residual per segment
c = np.where(rows[:,1] == 4000, 'C3', 'C0')
ax[2].scatter(rows[:,0]-on, rows[:,5], c=c, s=14)
ax[2].set_ylabel('rms residual (counts)'); ax[2].set_xlabel('s after output on')
ax[2].set_title('Recorded output minus (constant + fitted sine), each segment after the ramp  (blue 1200, red 4000)')
# 4 driver mismatch
mis = drv[:,4] - (drv[:,2] + drv[:,1])
act = drv[:,3] != 768
b13 = drv[:,3] == 9984
ax[3].scatter(drv[act & ~b13,0]-on, mis[act & ~b13], s=12, label='SW2R 1792')
ax[3].scatter(drv[b13,0]-on, mis[b13], s=22, marker='x', color='C3', label='SW2R 9984 (+8192 bit)')
ax[3].scatter(drv[~act,0]-on, mis[~act], s=10, color='gray', label='output off')
ax[3].axhspan(-400, 400, color='gray', alpha=0.12, label='+/-400 = any two instants of a 200-count sine')
for gg in rows[:,0]-on: ax[3].axvline(gg, color='k', lw=0.2, alpha=0.4)
ax[3].set_ylabel('OUTMON - (OFFSET+EXCMON)'); ax[3].set_xlabel('s after output on (host clock, +/- few s)')
ax[3].set_title('5 s caget reads (go2_driver.txt); thin lines = V_dc steps'); ax[3].legend(fontsize=8, loc='upper right')
fig.tight_layout(); fig.savefig(sys.argv[2], dpi=110)
print('driver reads', len(drv), 'active', act.sum(), '9984', b13.sum())
q = act & ~b13
print('mismatch non-ramp-flag |max| %.0f, within 400: %d/%d' % (np.abs(mis[q]).max(), (np.abs(mis[q]) <= 400).sum(), q.sum()))
# 9984 reads: time since nearest preceding step
st = rows[:,0]
dts = [ (tt_ - st[st <= tt_].max()) if (st <= tt_).any() else np.nan for tt_ in drv[b13,0]]
print('9984 reads, s after last step (host clock):', np.round(dts, 1))
