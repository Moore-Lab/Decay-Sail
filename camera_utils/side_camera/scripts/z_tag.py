#!/usr/bin/env python3
"""Tag each z-loop clip with the coast it belongs to and join the screw reference. Read-only on the run folder.
usage: z_tag.py LOOPDIR RUNDIR   -> rewrites LOOPDIR/z_tags.csv from z_loop_log.csv, z_screw.csv, RUNDIR/series.csv, laser.csv

phase: spinup (clip inside spin_start..field_off), coast (inside field_off..coast_end), mixed (straddles a boundary),
'' (no series.csv row covers it yet: coast_series writes a row only when the coast ends; rerun later).
laser: state of the last 'set' event in laser.csv before the clip start; laser_change=1 if a set event falls inside the clip.
dir is from series.csv; rotor_hz (tracker) is carried as a cross-check."""
import csv, os, sys
d, run = sys.argv[1:3]
rd = lambda p: list(csv.DictReader(open(p))) if os.path.exists(p) else []
log = rd(os.path.join(d, 'z_loop_log.csv')); scr = {r['n']: r for r in rd(os.path.join(d, 'z_screw.csv'))}
ser = rd(os.path.join(run, 'series.csv')); las = [r for r in rd(os.path.join(run, 'laser.csv')) if r['event'] == 'set']
COLS = ['n', 'host_start', 'coast', 'dir', 'phase', 's_since_field_off', 'laser', 'laser_change', 'rotor_hz', 'missed_cam_frames',
        'screw_y_px', 'screw_x_px', 'w0_y_mean_px', 'w1_y_mean_px', 'w0_y_minus_screw_px', 'w1_y_minus_screw_px',
        'w0_y_sd_um', 'w1_y_sd_um', 'flag_within', 'flag_between']
with open(os.path.join(d, 'z_tags.csv.tmp'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=COLS); w.writeheader()
    for r in log:
        t0, t1 = float(r['host_start']), float(r['host_end']); o = dict(n=r['n'], host_start=r['host_start'], coast='', dir='', phase='', s_since_field_off='')
        for s in ser:
            a, b, c = float(s['spin_start_host']), float(s['field_off_host']), float(s['coast_end_host'])
            if t1 < a or t0 > c: continue
            o.update(coast=s['name'], dir=s['dir'], s_since_field_off=f'{t0 - b:.0f}',
                     phase='spinup' if t1 <= b and t0 >= a else 'coast' if t0 >= b and t1 <= c else 'mixed')
            if o['phase'] != 'mixed': break
        before = [l for l in las if float(l['host']) <= t0]
        o['laser'] = before[-1]['state'] if before else ''
        o['laser_change'] = int(any(t0 < float(l['host']) < t1 for l in las))
        for k in ('rotor_hz', 'missed_cam_frames', 'w0_y_mean_px', 'w1_y_mean_px', 'w0_y_sd_um', 'w1_y_sd_um'): o[k] = r[k]
        x = scr.get(r['n'], {})
        for k in ('screw_y_px', 'screw_x_px', 'w0_y_minus_screw_px', 'w1_y_minus_screw_px', 'flag_within', 'flag_between'): o[k] = x.get(k, '')
        w.writerow(o)
os.replace(os.path.join(d, 'z_tags.csv.tmp'), os.path.join(d, 'z_tags.csv'))
