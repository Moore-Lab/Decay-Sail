# Per-turn rate minus a smooth fit of the whole coast: rms and dominant period per 120 s window (does the rate itself wobble near 0.72 Hz?)
import os, sys, numpy as np
sys.path.insert(0, os.path.expanduser('~/Desktop/VSCode/decay_sail/analysis/tilt_tuning_20261123'))
from tilt_readout import read_window, turns, FPS
f = sys.argv[1]; t1 = float(open(f).read().splitlines()[-1].split(',')[1])
R = read_window(f, 1797564000, t1); k, h, ang, rr, n = R.T; t = k / FPS; t = t + np.median(h - t) - 1797564000
tr, _ = turns(t, np.degrees(np.unwrap(np.radians(ang))), 1, n >= 0.5); T, F = tr[:, 0], tr[:, 1]
res = F - np.polyval(np.polyfit(T, F, 7), T)
print('  t(s)   f      resid rms (mHz)   strongest resid period (s)')
for a in np.arange(0, T.max() - 120, 120):
    m = (T >= a) & (T < a + 120); x = res[m] - res[m].mean()
    tt = T[m]; fr = np.linspace(0.005, 0.2, 400)
    P = [abs(np.sum(x * np.exp(-2j * np.pi * q * tt))) for q in fr]
    print(f'{a:6.0f}  {F[m].mean():.3f}   {x.std() * 1e3:6.2f}            {1 / fr[np.argmax(P)]:6.1f}')
