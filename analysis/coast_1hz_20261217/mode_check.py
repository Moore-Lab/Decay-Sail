# Is the noisy gamma at 0.66-0.81 Hz the 0.72 Hz mode? Per 30 s window of the 1 Hz coast: rotation rate, and the
# amplitude of r_px (dot distance from the pinned centre) in a band around 0.72 Hz vs elsewhere (sideways rotor motion).
import sys, numpy as np, pandas as pd
d = pd.read_csv(sys.argv[1], comment='#'); d = d[d.ncc >= 0.6]
t = d.host_time.values; t = t - t[0]; th = np.unwrap(np.radians(d.angle_deg.values)); r = d.r_px.values
fs = 50.0; W = 30.0
print('  t(s)   f_rot   r_px amp @0.70-0.76 Hz   @0.50-0.60   @0.85-1.0 (excl. f_rot)   peak f in 0.6-0.85')
for a in np.arange(0, t[-1] - W, W):
    m = (t >= a) & (t < a + W)
    if m.sum() < 1000: continue
    f_rot = np.polyfit(t[m], th[m], 1)[0] / (2 * np.pi)
    x = r[m] - r[m].mean(); x = x * np.hanning(len(x))
    F = np.abs(np.fft.rfft(x, 8 * len(x))) * 2 / np.hanning(len(x)).sum(); fr = np.fft.rfftfreq(8 * len(x), 1 / fs)
    def band(lo, hi):
        b = (fr > lo) & (fr < hi) & (np.abs(fr - f_rot) > 0.03); return F[b].max() if b.any() else np.nan
    b = (fr > 0.6) & (fr < 0.85) & (np.abs(fr - f_rot) > 0.03)
    print(f'{a:6.0f}  {f_rot:6.3f}   {band(0.70, 0.76):8.3f}           {band(0.50, 0.60):8.3f}     {band(0.85, 1.0):8.3f}            {fr[b][np.argmax(F[b])]:.3f}')
