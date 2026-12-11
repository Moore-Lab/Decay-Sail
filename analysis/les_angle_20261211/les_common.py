"""Shared loaders for the LES-as-angle check (2026-12-11). Data: 12-04/05 night run (beam on, level 3200)."""
import csv, os, numpy as np, h5py
D = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-04/laser/nd2_alt_420_L3200_cbm')
FE = D + '/fe/Y1_RDS-LES_{}_IN1_DQ_1480468629_1480521890.h5'
TRK = D + '/tracker/blob_live_gps1480449967.csv'
FS = 1024.0

def series():
    with open(D + '/series.csv') as f:
        return list(csv.DictReader(f))

_trk = None
def tracker():
    """host_time, angle_deg, ncc for the whole night (cached as npz in the scratch dir)."""
    global _trk
    if _trk is None:
        cache = os.environ.get('LES_CACHE', '/private/tmp/claude-501/s/528826441494/scratchpad') + '/trk_night_1204.npz'
        if os.path.exists(cache):
            z = np.load(cache); _trk = (z['t'], z['a'], z['n'])
        else:
            t, a, n = [], [], []
            with open(TRK) as f:
                for line in f:
                    if line[0] in '#f': continue
                    p = line.split(',')
                    t.append(float(p[1])); a.append(float(p[2])); n.append(float(p[4]))
            _trk = (np.array(t), np.array(a), np.array(n)); np.savez(cache, t=_trk[0], a=_trk[1], n=_trk[2])
    return _trk

def les(chan, fe0, fe1):
    with h5py.File(FE.format(chan)) as f:
        g0 = f['segments/gps_start'][0]
        i0, i1 = int((fe0 - g0) * FS), int((fe1 - g0) * FS)
        x = f['data'][i0:i1].astype(float)
    return g0 + (i0 + np.arange(len(x))) / FS, x

def coast_window(row, pad=0.0):
    """host window of the free coast (field off -> coast end)."""
    return float(row['field_off_host']) + pad, float(row['coast_end_host']) - pad
