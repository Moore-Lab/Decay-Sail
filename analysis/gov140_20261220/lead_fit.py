"""Fit a timing error for dir -1: push(-) / push(+) = cos(360 * 8 * f * dt) at matched speed (D: assumes dir +1 is right)."""
import os, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); R = np.load(f'{HERE}/accel.npz')
P = np.vstack([R['+_2Hz'], R['+_1.4']]); M = np.vstack([R['-_1.4_a'], R['-_1.4_b']]); B = R['+_brake']
P = P[P[:, 2] > 0.9]; M = M[M[:, 2] > 0.9]; B = B[B[:, 2] > 0.9]
P = P[P[:, 0] < 1.3]                                # + run-ups below the governor's band (full level)
edges = np.arange(0.6, 1.25, 0.1); rows = []
for lo in edges:
    kp = (P[:, 0] >= lo) & (P[:, 0] < lo + 0.1); km = (M[:, 0] >= lo) & (M[:, 0] < lo + 0.1)
    if kp.sum() and km.sum(): rows.append((lo + 0.05, np.median(P[kp, 1]), np.median(M[km, 1]), kp.sum(), km.sum()))
rows = np.array(rows); r = np.clip(rows[:, 2] / rows[:, 1], -1, 1)
dts = np.linspace(0, 0.06, 601); chi = [np.sum((r - np.cos(np.radians(2880 * rows[:, 0] * d))) ** 2) for d in dts]
dbest = dts[int(np.argmin(chi))]
print('f     push(+)  push(-)  ratio   (mHz/s)'); [print(f'{a:.2f}  {b*1e3:6.1f}  {c*1e3:6.1f}  {c/b:5.2f}') for a, b, c, *_ in rows]
print(f'best |dt| = {dbest*1e3:.1f} ms (cos model); NEG lead 0.03 - {dbest:.3f} = {0.03-dbest:+.3f} s or 0.03 + {dbest:.3f} = {0.03+dbest:+.3f} s')
fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
ax[0].plot(P[:, 0], 1e3 * P[:, 1], '.', color='C3', label='dir +1 run-ups (lead 0.03)'); ax[0].plot(M[:, 0], 1e3 * M[:, 1], '.', color='C0', label='dir −1 run-ups (lead 0.03)')
ax[0].plot(B[:, 0], -1e3 * B[:, 1], '.', color='C1', alpha=0.6, label='dir +1 governor brake (−df/dt)')
ax[0].plot(rows[:, 0], 1e3 * rows[:, 1], 'k-', lw=1, label='dir +1 median')
ax[0].set_xlabel('rotor rate (Hz)'); ax[0].set_ylabel('df/dt (mHz/s), full level'); ax[0].legend(fontsize=8); ax[0].axhline(0, color='k', lw=0.5)
ax[0].set_title('Governor push vs speed, 2026-12-20')
ff = np.linspace(0.6, 1.25, 100)
ax[1].plot(rows[:, 0], r, 'o', label='push(−) / push(+)'); ax[1].plot(ff, np.cos(np.radians(2880 * ff * dbest)), 'k--', label=f'cos(8·360°·f·Δt), Δt = {dbest*1e3:.0f} ms')
ax[1].set_xlabel('rotor rate (Hz)'); ax[1].set_ylabel('ratio'); ax[1].legend(fontsize=8); ax[1].axhline(0, color='k', lw=0.5)
ax[1].set_title('dir −1 relative to dir +1')
fig.tight_layout(); fig.savefig(f'{HERE}/lead_fit.png', dpi=110)
