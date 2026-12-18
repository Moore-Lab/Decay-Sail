# G-b runs 12-17 (usage: push_angles.py DATA OUTDIR ROUGH): do the governor's (outputs-off) pushes in V2/V4/V3_OUT_DQ match the push map at the tracker angle?
# 1) FE<->host clock from the spin-up: brake_offsets OFFSET writes (host write_t1) vs their edges in OUT_DQ.
# 2) Feed: electrode chosen in OUT_DQ vs map choice at the tracker angle, scanned over an extra time shift.
import sys, glob, numpy as np, h5py, pandas as pd
d = sys.argv[1]
def ld(c):
    f = h5py.File(glob.glob(f'{d}/fe/Y1_RDS-OUTS_{c}_OUT_DQ_*.h5')[0]); return f['data'][:], f.attrs['sample_rate'], f.attrs['gps_start']
V2, fs, g0 = ld('V2'); V4, _, _ = ld('V4'); V3, _, _ = ld('V3')
tfe = g0 + np.arange(len(V2)) / fs
dqc = np.full(len(V2), -1); dqc[V2 > 1600] = 0; dqc[V4 > 1600] = 1; dqc[V3 > 1600] = 2   # A=V2, B=V4, C=V3
# --- 1) clock: commanded electrode (host time, from brake writes) vs OUT_DQ, offset scanned per 60 s window
b = pd.read_csv(glob.glob(f'{d}/spin/brake_*.csv')[0], comment='#')
w = b[b.write_t1.notna()].copy()
w['c'] = np.select([w.V2 > 1600, w.V4 > 1600, w.V3 > 1600], [0, 1, 2], -1)
wt, wc = w.write_t1.values, w.c.values
rough = float(sys.argv[3])            # FE gps at launch - host time at launch, from run_log (good to a few s)
def cmd_at(t):
    i = np.searchsorted(wt, t) - 1; c = np.where(i >= 0, wc[np.clip(i, 0, None)], -1); return c
pairs = []
for t1 in np.arange(wt[0] + 5, wt[-1] - 30, 30.0):
    hs = np.arange(t1, t1 + 30, 0.005); cc = cmd_at(hs)
    if np.mean(cc >= 0) < 0.005: continue
    best = None
    for o in np.arange(rough - 6, rough + 6, 0.002):
        k = np.clip(np.round((hs + o - g0) * fs).astype(int), 0, len(dqc) - 1)
        a_ = np.mean(dqc[k] == cc)
        if best is None or a_ > best[1]: best = (o, a_)
    pairs.append((t1 + 15, best[0], best[1]))
pairs = np.array(pairs); print('clock windows (host mid, FE-host, agreement):'); print(np.round(pairs - [pairs[0,0], rough, 0], 4))
t0 = pairs[:, 0].mean(); co = np.polyfit(pairs[:, 0] - t0, pairs[:, 1], 1)[::-1]
r = pairs[:, 1] - (co[0] + co[1] * (pairs[:, 0] - t0))
np.savetxt(sys.argv[2] + '/clock.txt', [co[0], co[1], t0], header='FE-host at t0, drift s/s, t0 host')
print(f'clock: FE - host = {co[0]:.4f} at host {t0:.0f}; drift {co[1]*1e3:.3f} ms/s; window residuals {np.round(r*1e3,1)} ms')
off = lambda t: co[0] + co[1] * (t - t0)
# --- 2) feed
import io
lines = [l for l in open(glob.glob(f'{d}/govern_*.csv')[0]) if not l.startswith('M,') and not l.startswith('#')]
hdr = lines[0].strip().split(','); rows = [l.rstrip('\n').split(',')[:len(hdr)] for l in lines[1:]]
g = pd.DataFrame(rows, columns=hdr).replace('', np.nan).astype({'frame_t': float, 'angle': float, 'ncc': float, 'theta': float})
g = g[(g.ncc >= 0.8) & g.theta.notna()]
K0, C8, S8, C16, S16 = 0.0022, 0.085, -0.0898, -0.58, 0.0043; SH = np.array([0.0, -15.0, 15.0]); MINP = 0.15
pmax = abs(K0) + np.hypot(C8, S8) + np.hypot(C16, S16)
def mapc(th):
    x = np.radians(8 * (th[:, None] - SH[None, :]))
    v = K0 + C8 * np.cos(x) + S8 * np.sin(x) + C16 * np.cos(2 * x) + S16 * np.sin(2 * x)
    c = np.argmax(v, 1); c[v.max(1) <= MINP * pmax] = -1; return c
mc = mapc(g.angle.values)
ft = g.frame_t.values; fe_t = ft + off(ft)
on = (fe_t > tfe[0] + 1) & (fe_t < tfe[-1] - 1)
active = np.zeros(len(ft), bool)
res = []
for dl in np.arange(-0.200, 0.2001, 0.002):
    k = np.clip(np.round((fe_t + dl - g0) * fs).astype(int), 0, len(dqc) - 1)
    c = dqc[k]; m = on & (c >= 0) | on & (mc >= 0)
    res.append((dl, np.mean(c[m] == mc[m]), m.sum()))
res = np.array(res); j = np.argmax(res[:, 1])
w_dps = np.median(np.abs(np.diff(g.theta.values) / np.diff(ft)))
print(f'feed: {on.sum()} frames; agreement at shift 0: {res[np.argmin(abs(res[:,0])),1]*100:.1f} %; best {res[j,1]*100:.1f} % at '
      f'shift {res[j,0]*1e3:+.0f} ms (~{res[j,0]*w_dps:+.1f} deg at {w_dps:.0f} deg/s); chance level ~{100/3:.0f} %')
np.savetxt(f'{d}/../gov_gb_agreement.txt' if False else sys.argv[2] + '/agreement_vs_shift.txt', res, header='shift_s agreement n', fmt='%.4f')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(10, 7))
ax[0].plot(res[:, 0] * 1e3, res[:, 1] * 100); ax[0].axvline(0, color='k', lw=0.5)
ax[0].set_xlabel('extra shift of tracker time (ms); + = compare to block output later'); ax[0].set_ylabel('agreement (%)')
ax[0].set_title('G-b 12-17: electrode chosen by the block (OUT_DQ) vs push map at the tracker angle')
# zoom: 2 s of the feed
i0 = np.flatnonzero(on)[len(np.flatnonzero(on)) // 3]; sel = (ft > ft[i0]) & (ft < ft[i0] + 2)
kk = (tfe > fe_t[i0]) & (tfe < fe_t[i0] + 2)
ax[1].step(tfe[kk] - fe_t[i0], dqc[kk], where='post', label='block choice (OUT_DQ)')
ax[1].plot(fe_t[sel] - fe_t[i0], mc[sel], 'o', ms=3, label='map at tracker angle (shift 0)')
ax[1].set_yticks([-1, 0, 1, 2]); ax[1].set_yticklabels(['none', 'A (V2)', 'B (V4)', 'C (V3)']); ax[1].legend(fontsize=8); ax[1].set_xlabel('s')
fig.tight_layout(); fig.savefig(sys.argv[2] + '/push_angles.png', dpi=110)
# --- 3) per 30 s window: best shift and agreement (a drift error would smear the whole-run scan)
print('per-window (s into feed, best shift ms, best agreement %, agreement at 0 %):')
win = []
for a0 in np.arange(fe_t[on][0], fe_t[on][-1] - 30, 30.0):
    m0 = on & (fe_t >= a0) & (fe_t < a0 + 30)
    sc = []
    for dl in np.arange(-0.400, 0.4001, 0.002):
        k = np.clip(np.round((fe_t[m0] + dl - g0) * fs).astype(int), 0, len(dqc) - 1)
        sc.append(np.mean(dqc[k] == mc[m0]))
    sc = np.array(sc); jj = np.argmax(sc); dls = np.arange(-0.400, 0.4001, 0.002)
    win.append((a0 - fe_t[on][0], dls[jj], sc[jj], sc[200])); print('  %5.0f  %+5.0f  %5.1f  %5.1f' % (win[-1][0], dls[jj]*1e3, sc[jj]*100, sc[200]*100))
np.savetxt(sys.argv[2] + '/per_window.txt', np.array(win), header='t_into_feed best_shift_s best_agree agree_at0', fmt='%.4f')
