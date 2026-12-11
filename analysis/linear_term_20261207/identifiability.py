#!/usr/bin/env python3
"""Can one 420 s coast separate an exponential term from a constant-torque term? Synthetic test (Mac, 2026-12-07). No data read.
Model df/dt = -a f - b, so gamma(f) = -d ln f/dt = a + b/f. Truth: gamma(0.485 Hz) = 260 uHz, split by FRAC between a and b/f.
Turns: one per 1/f s from f0 = 0.50 Hz for L s, white relative noise SIG per turn (SIG chosen so a straight-line ln f fit
gives the measured per-coast jackknife error ~1.5 uHz; real noise is not white, so this is optimistic)."""
import numpy as np
from scipy.optimize import curve_fit
rng = np.random.default_rng(1)
G, FE = 260e-6, 0.485

def model(t, lf0, a, b):
    f0 = np.exp(lf0); return np.log(np.maximum((f0 + b / a) * np.exp(-a * t) - b / a, 1e-6))

def turns(f0, a, b, L):
    t, T = 0.0, []
    while t < L:
        f = (f0 + b / a) * np.exp(-a * t) - b / a; T.append(t); t += 1 / f
    T = np.array(T); return T, (f0 + b / a) * np.exp(-a * T) - b / a

for L in (420, 900):
    for frac in (0.2, 0.8):
        a = G * (1 - frac); b = G * frac * FE
        T, F = turns(0.50, a, b, L)
        sig = 1.5e-6 * np.sqrt(len(T)) * T.std()   # straight-line slope error = sig / (sqrt(N) sd(T))
        est = []
        for _ in range(300):
            y = np.log(F) + sig * rng.standard_normal(len(T))
            try:
                p, _ = curve_fit(model, T, y, p0=[np.log(0.5), G / 2, G / 2 * FE], maxfev=5000); est.append(p)
            except RuntimeError:
                pass
        est = np.array(est)
        bf = est[:, 2] / FE * 1e6; aa = est[:, 1] * 1e6
        print(f'L {L} s, f {F[0]:.3f}->{F[-1]:.3f} Hz, {len(T)} turns, sig {sig:.1e}; true b/f(0.485) {frac*260:.0f} uHz, a {(1-frac)*260:.0f}: '
              f'fit b/f {np.median(bf):.0f} sd {bf.std():.0f} uHz, a sd {aa.std():.0f} uHz, corr(a,b) {np.corrcoef(aa, bf)[0,1]:+.3f}')
