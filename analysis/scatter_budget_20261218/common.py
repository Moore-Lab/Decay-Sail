import os, re, numpy as np, pandas as pd
R = os.path.expanduser("~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup")
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = HERE + "/cache"
L17 = f"{R}/2026-12-17/laser"
TRK17 = f"{L17}/night_gov1hz/tracker/blob_live_gps1481603720.csv"
# key: night, dir, tracker csv, fe suffix (gps_start_gps_end), pair offset, target Hz, 1 Hz flag
RUNS = {
 '1127': dict(night='1127', d=f"{R}/2026-11-27/laser/nd2_tuned_420_reaimed", trk="tracker/blob_live_gps1479842442.csv", fe="1479860359_1479910865", off=0, target=0.5, les=True, hz1=False),
 '1128': dict(night='1128', d=f"{R}/2026-11-28/laser/nd2_alt_420", trk="tracker/blob_live_gps1479913156.csv", fe="1479930815_1479980309", off=0, target=0.5, les=True, hz1=False),
 '1204': dict(night='1204', d=f"{R}/2026-12-04/laser/nd2_alt_420_L3200_cbm", trk="tracker/blob_live_gps1480449967.csv", fe="1480468629_1480521890", off=0, target=0.5, les=True, hz1=False),
 '1206': dict(night='1206', d=f"{R}/2026-12-06/laser/nd2_alt_420_L3200_cbm_beamoff", trk="tracker/blob_live_gps1480641161.csv", fe="1480660060_1480708731", off=0, target=0.5, les=False, hz1=False),
 '1217b': dict(night='1217', d=f"{L17}/night_gov1hz_b", trk=TRK17, fe="1481623500_1481640200", off=0, target=1.0, les=True, hz1=True),
 '1217c': dict(night='1217', d=f"{L17}/night_gov1hz_c", trk=TRK17, fe="1481650000_1481667000", off=14, target=1.0, les=True, hz1=True),
}
NIGHTS = ['1127', '1128', '1204', '1206', '1217']
def trkpath(r): return r['trk'] if r['trk'].startswith('/') else f"{r['d']}/{r['trk']}"
def fepath(r, ch): return f"{r['d']}/fe/Y1_RDS-{ch}_{r['fe']}.h5"
def series(r):
    s = pd.read_csv(r['d'] + "/series.csv"); l = pd.read_csv(r['d'] + "/laser.csv")
    cur = None; cs = None; m = {}; pr = {}
    for _, x in l.iterrows():
        if x.event == 'set': cur = int(x.pair); cs = x.state
        elif str(x.event).startswith('coast_start'): m[x.event.split()[1]] = (cur, cs)
    s['laser'] = [m[n][1] for n in s.name]
    if 'pair' not in s.columns: s['pair'] = [m[n][0] for n in s.name]
    if 'pos' not in s.columns: s['pos'] = (np.arange(len(s)) % 2) + 1
    s['pair'] = s['pair'].astype(int) + r['off']
    s = s[s.coast_end_host.notna()].reset_index(drop=True)
    return s
