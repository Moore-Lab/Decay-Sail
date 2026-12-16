import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from lines import occupancy
df = 1 / 30.
WIN = [(1.2, 1.5), (1.8, 2.1), (3.1, 3.9), (4.6, 5.4), (6.5, 7.1), (10.5, 11.8), (11.8, 15.9), (15.8, 16.2), (24.7, 25.1),
       (32.4, 33.0), (33.0, 34.2), (34.2, 34.8), (59.7, 60.1), (119.6, 120.0), (142.3, 142.9), (179.5, 180.0), (239.4, 240.0)]
print('run ch state nmin | window | occ(R>5) | peak f median [5-95] | ratio median | rms counts median')
res = {}
for run in ['1116', '1203', '1204']:
    for ch in ['LES_PIT', 'LES_YAW', 'LES_SUM', 'OUTS_V1_OUT', 'PD']:
        f, t, P, R, rot, rest = occupancy(run, ch); res[run, ch] = (f, t, P, R, rot, rest)
        for sn, m in (('rest', rest), ('rot', rot)):
            if m.sum() < 5: continue
            for a, b in WIN:
                k = (f >= a) & (f < b); fk = f[k]
                Rk = R[m][:, k]; Pk = P[m][:, k]
                ip = Rk.argmax(1); rm = Rk.max(1); pf = fk[ip]
                occ = (rm > 5).mean()
                if sn == 'rot' and occ < 0.05 and not (a == 33.0): continue
                if sn == 'rest' and occ < 0.05 and not (a == 33.0): continue
                base = np.median(P[m][:, k], axis=1, keepdims=True)
                rms = np.sqrt(np.maximum(Pk - base, 0).sum(1) * df)
                print(run, ch, sn, m.sum(), '| %.1f-%.1f | %.2f | %.2f [%.2f %.2f] | %.1f | %.3g' % (a, b, occ, np.median(pf), *np.percentile(pf, [5, 95]), np.median(rm), np.median(rms)))
# 33.6 line wander, figure 1
fig, axs = plt.subplots(2, 3, figsize=(15, 7), gridspec_kw={'width_ratios': [605, 124, 887]})
for j, run in enumerate(['1116', '1203', '1204']):
    for ch, c in (('LES_PIT', 'C0'), ('LES_YAW', 'C1'), ('LES_SUM', 'C2')):
        f, t, P, R, rot, rest = res[run, ch]; k = (f >= 33.0) & (f < 34.2)
        pf = f[k][R[:, k].argmax(1)]; good = R[:, k].max(1) > 20
        h = (t - t[0]) / 3600
        axs[0, j].plot(h[good], pf[good], '.', ms=2, color=c, label=ch)
        axs[1, j].semilogy(h, np.sqrt(np.maximum(P[:, k] - np.median(P[:, k], 1, keepdims=True), 1e-30).sum(1) * df), '.', ms=2, color=c)
    for r in (0, 1):
        ax = axs[r, j]
        hh = (t - t[0]) / 3600
        ax.fill_between(hh, ax.get_ylim()[0], ax.get_ylim()[1], where=rest, color='0.85', step='mid', zorder=0)
    axs[0, j].set_title('night ' + run + ' (grey = rotor at rest by run timeline)'); axs[1, j].set_xlabel('hours since file start')
axs[0, 0].set_ylabel('peak freq in 33.0-34.2 Hz (Hz)'); axs[1, 0].set_ylabel('line rms above median (counts)'); axs[0, 0].legend(markerscale=4)
plt.tight_layout(); plt.savefig('fig1_line_vs_time.png', dpi=110)
# figure 2: rest vs rotating ASD
fig, axs = plt.subplots(3, 3, figsize=(15, 10), sharex=True)
for i, ch in enumerate(['LES_PIT', 'LES_YAW', 'LES_SUM']):
    for j, run in enumerate(['1116', '1203', '1204']):
        f, t, P, R, rot, rest = res[run, ch]
        if rest.sum() >= 5: axs[i, j].loglog(f, np.sqrt(np.median(P[rest], 0)), label='rest (%d min)' % rest.sum(), lw=.8)
        axs[i, j].loglog(f, np.sqrt(np.median(P[rot], 0)), label='rotating (%d min)' % rot.sum(), lw=.8)
        axs[i, j].set_title(ch + ' ' + run); axs[i, j].legend(fontsize=7); axs[i, j].grid(alpha=.3)
for j in range(3): axs[2, j].set_xlabel('Hz')
axs[1, 0].set_ylabel('median ASD (counts/rtHz)')
plt.tight_layout(); plt.savefig('fig2_asd_rest_vs_rot.png', dpi=110)
