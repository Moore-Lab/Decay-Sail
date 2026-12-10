# Front-end data fetch for the laser series runs (2026-12-09)

Fetched on worker2 (drive session, Molly's typed go) from cymac1 NDS, read-only, no EPICS writes. Written to Dropbox
`spinup/<run>/fe/` for the 13 ND-filter laser runs 11-16 to 12-06 (list in `fe_fetch_windows_final.json`).

- Channels: `Y1:RDS-OUTS_V{1..4}_OUT_DQ` (1024 Hz), `Y1:RDS-OUTS_V{1..4}_SWSTAT` (16 Hz), `Y1:RDS-PD_IN1_DQ` (1024 Hz) on
  every run; `Y1:RDS-LES_{PIT,YAW,SUM}_IN1_DQ` (1024 Hz) on the three imaging-beam-on runs (11-16 ND4, 12-03 pre, 12-04/05).
- Windows: each run's own start −120 s to its final-brake end +120 s, in FE GPS, converted with that run's own logged
  host/FE pairs (FE − host drifts ~+106 s/day). Offsets used are in each `fe/fetch_log.txt`.
- Format: one h5 per channel, `lab_utils/fetch_data_to_h5.py` layout (attrs channel/gps_start/gps_end/sample_rate,
  `data` float32 gzip-4, `segments`). Result (M): 126 files, 3.77 GB, every file samples = expected, 0 NaN, 1 segment;
  upload rclone-checked and byte-compared, local copies deleted.
- Files: `fe_fetch_runs.py WINDOWS_JSON [--plan] [--only RUN]` (run on worker2), `fe_fetch_windows_final.json`,
  `fe_fetch_plan.txt` (full plan and window derivation).
