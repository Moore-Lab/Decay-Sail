import glob, os
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
D = os.path.expanduser('~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/')
S = '/private/tmp/claude-501/s/949455760216/scratchpad/les_survey/'
RUNS = {'1116': '2026-11-16/laser/night_nd4_il2',
        '1203': '2026-12-03/laser/nd2_alt_420_beam_on_pre',
        '1204': '2026-12-04/laser/nd2_alt_420_L3200_cbm'}
CH = ['LES_PIT', 'LES_YAW', 'LES_SUM', 'OUTS_V1_OUT', 'PD']
def path(run, ch):
    pat = 'Y1_RDS-%s_IN1_DQ_*.h5' % ch if not ch.startswith('OUTS') else 'Y1_RDS-%s_DQ_*.h5' % ch
    if ch == 'PD': pat = 'Y1_RDS-PD_IN1_DQ_*.h5'
    return glob.glob(D + RUNS[run] + '/fe/' + pat)[0]
def series(run):
    import csv
    rows = list(csv.DictReader(open(D + RUNS[run] + '/series.csv')))
    off = np.median([float(r['field_off_host']) - float(r['fe_gps_field_off']) for r in rows])
    return rows, off
