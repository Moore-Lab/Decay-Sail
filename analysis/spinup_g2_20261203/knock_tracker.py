#!/usr/bin/env python3
"""Overhead tracker at the 12-01 17:33:51 EST knock (nd2_alt_900, free coast O40, drive off since 17:20:39). Read-only. M/D, not reviewed.
Prints rotation rate in 2 s bins (-40..+40 s) and 0.2 s bins (-4..+6 s), blob radius and NCC.
usage: python3 knock_tracker.py"""
import datetime as dt, zoneinfo
import numpy as np, pandas as pd
R = ('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-01/laser/nd2_alt_900/tracker/blob_live_gps1480161682.csv')
T = pd.read_csv(R.replace('~', __import__('os').path.expanduser('~')), comment='#')
t0 = dt.datetime(2026, 12, 1, 17, 33, 51, tzinfo=zoneinfo.ZoneInfo('America/New_York')).timestamp()
for lo, hi, step in ((-40, 40, 2.0), (-4, 6, 0.2)):
    d = T[(T.host_time > t0 + lo) & (T.host_time < t0 + hi)].copy(); d['t'] = d.host_time - t0
    d['th'] = np.degrees(np.unwrap(np.radians(d.angle_deg.values))); d['b'] = np.floor(d.t / step) * step
    g = d.groupby('b').agg(th0=('th', 'first'), th1=('th', 'last'), ta=('t', 'first'), tb=('t', 'last'),
                           r=('r_px', 'median'), rsd=('r_px', 'std'), ncc=('ncc', 'median'))
    g['f_Hz'] = (g.th1 - g.th0) / (g.tb - g.ta) / 360
    print(f'--- bins {step} s'); print(g[['f_Hz', 'r', 'rsd', 'ncc']].round(3).to_string())
