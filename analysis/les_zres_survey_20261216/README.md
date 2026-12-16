# LES survey for z-resonance candidates, 1-250 Hz (2026-12-16)

Question: which narrow lines in existing LES data could be the rotor's vertical resonance, and how does each behave (rest vs
rotating, channel, time, nights, drive)? Labels: M measured, D derived, A assumed. **Not reviewed. No line is claimed to be the
z resonance; that needs the swept drive or a ringdown.**

## Data used (M)
The brief said 126 h5 files; only **3 runs have LES** (9 LES files, plus V1-V4 OUT_DQ and PD). The other ~110 files are OUT_DQ/SWSTAT/PD
for other runs. All LES files are 1024 Hz (Nyquist 512), one segment each, no gaps. Units are raw ADC counts (no calibration).

| night (run) | LES span (FE GPS) | length | content |
|---|---|---|---|
| 11-16 `night_nd4_il2` | 1478928526-964876 | 10.1 h | laser ND4 interleaved coast series (48 coasts); rotating ~0.49 Hz; only 6 min before first spin-up |
| 12-03 `nd2_alt_420_beam_on_pre` | 1480374451-381950 | 2.1 h | 10 coasts; V1 offset steps (this run's V1_OUT reaches 100 counts) |
| 12-04 `nd2_alt_420_L3200_cbm` | 1480468629-521890 | 14.8 h | 104 coasts; first 82 min before first spin-up |

State per minute: **from `series.csv`** (spin_start to coast_end of each spin/coast cycle = "rotating", +-30 s margin; before the first spin_start
and after the last coast_end = "rest"). Host-to-GPS offset from the series.csv field-off pairs. Rotor speed in coasts was 0.48-0.50 Hz
(`last_turns_hz`); I did not use per-frame tracker angle. **Rest is only as good as that timeline** (see check below).

## Method (one paragraph)
Per channel and per minute, Welch PSD (3 x 30 s Hann, 50 % overlap, 0.033 Hz bins), 1-250 Hz (`minute_psd.py`). A line is a bin with
PSD > 5 x the running median (121 bins, 4 Hz) in that minute; per state I count the fraction of minutes with such a bin in a
frequency window ("occupancy"), the median/5-95 % of the peak frequency, and a line rms (sqrt of integrated PSD above the window median, counts). `survey.py`
makes the table (`survey_out.txt`) and figures; `lines.py` is the occupancy search; `drive_check.py`, `extra.py` the drive and harmonic checks.
Peak frequency is quantised to 0.033 Hz.

## Candidate table (M unless marked)
| freq (Hz) | channels | at rest? | scales with speed? | in drive (V1-V4 OUT_DQ)? | amplitude (rms above floor, counts) | wander | nights |
|---|---|---|---|---|---|---|---|
| **33.57-33.60** | PIT, YAW, SUM (all three) | **yes**: 12-04 rest 82 min, occupancy 1.00, PSD ratio ~600 (PIT); 11-16 rest only 6 min (PIT occ 0.5, marginal); 12-03 "rest" was swinging, see below | **no**: median 33.567 at rest vs 33.60 rotating (12-04), within 0.03 Hz bin, for 0 -> 0.49 Hz | **no** narrow line: V2-V4 max ratio in 33-34.2 Hz median 3.5-4.8, the expected noise-only maximum (checked in the ~150 minutes per night when the drive was on); V1_OUT is 0 on 11-16, 12-04, steps only on 12-03; V1 no line | 12-04: PIT 2.2 (rest) / 4.6 (rot, whole night, ~5 early, ~1.5 late); YAW 1.9 / 3.5; SUM 0.049 / 0.087. 12-03: PIT 6.0, YAW 4.4, SUM 0.11. **11-16: PIT 0.26, YAW 0.11, SUM 0.005** (about 20x weaker, YAW not detected) | per-minute peak: 11-16 33.50-33.67 (5-95 %: 33.53-33.63); 12-03 33.47-33.80; 12-04 33.40-34.03 (5-95 %: 33.50-33.80), drifts up and weakens late in the night (fig1). Minute-to-minute change sd 0.045-0.10 Hz | 11-16, 12-03, 12-04 |
| 32.7 and 34.5-34.57 | PIT, YAW, SUM | no (rotating only) | **yes**: +-0.9 Hz = about 2 f_rot (2 x 0.49 = 0.98; resolution limited, D) sidebands of the 33.6 line | no | below main line | follows main line | 12-03, 12-04 |
| ~67.13 | PIT (YAW, SUM weaker) | yes, 12-04 rest PIT | no | not checked in drive separately | weak: occupancy 0.15-0.36, ratio 3-4 (D: 2 x 33.57 = 67.14, consistent with a second harmonic of the 33.6 line; T0 saw the same in the side camera) | not tracked | 12-03, 12-04 |
| 1.2-1.5 | YAW, SUM (12-04 rest; 12-03 rest YAW 1.23) | yes | not tested; weak at rest | no | rms 1.5 (YAW, rest) | n/a | 12-03, 12-04 |
| 1.4, 1.87, 2.33, 2.77, 3.23, 3.70, 4.17 ... (comb) | all three, strong (PIT/YAW 25-50 counts rms in 1-6 Hz) | **no**: absent at 12-04 rest, present when rotating | **yes** (D): comb spacing about 0.465 Hz, close to f_rot = 0.49 Hz (not exact) | no | large | n/a | 12-04 (also 12-03) |
| 1.2-4.4 comb, spacing ~0.25 Hz, to ~15 Hz | all three | in the 12-03 "rest" minutes | n/a (swinging: see check) | no | PIT up to 250 ASD counts/rtHz at 1.2 Hz | n/a | 12-03 |
| 16.000 | SUM, PD (also PIT/YAW rot 12-04, occ 0.8) | yes (11-16, 12-03 rest) | no | not in V1-V4 | SUM 0.005; PD 0.0025-0.003 | exactly 16.00 | all |
| 24.90 | PD only | yes | no | not checked | 0.003 | exactly 24.90 | all |
| 142.6 | PD (12-03), PIT (weak) | yes | no | not checked | 0.003-0.06 | 142.57-142.63 | 12-03 |
| 59.93, 119.87, 179.8, 239.7 | SUM, PD | yes | no | not checked | PD 0.17-0.5 | mains 59.9-59.97 | all |

Tags: 33.6 line = candidate, **meets**: present at rest, no speed scaling, PIT+YAW+SUM, not in drive, not mains (60 Hz harmonics at 59.93 n x; 33.6 is
not a mains multiple). 16.00, 24.90, 142.6 Hz and mains harmonics = electrical/not rotor-motion tones (A: tagged by exact frequency and presence in PD, the photodiode; cause not
established). Comb lines = rotation lines. Nothing else in 35-250 Hz in PIT/YAW above 5 x median in more than 5 % of minutes apart from the 67 Hz line.

**Which channel sees it most:** PIT (counts) > YAW (0.73-0.86 of PIT rms) > SUM. SUM is in different units/scale; ratio of line to floor in SUM is
smaller (PSD ratio at rest 360 vs PIT 617). So z is **not** seen mostly in SUM here (M).

## Checks done / skipped
Done: rest vs rotating per line; three channels; frequency per minute across three nights; V1-V4 OUT_DQ narrow-line check in minutes with drive active;
PD as a light/electrical comparison; harmonics and sidebands; mains.
Checks that qualify the result:
- **12-03 "rest" minutes (17 min, before first spin-up) show a swing comb (spacing ~0.25 Hz), so that rotor was swinging, not still** (M, fig2 middle column). Use the 12-04 rest (82 min, smooth spectrum, no comb) as the real rest. 11-16 rest (6 min) smooth but short. I did not check the swing state from video/tracker angle.
- The 33.6 line is also the only strong line in the swinging state (12-03), as T0 found.
- Drive check is blind during coasts: the drive is off then (V2-V4 zero), so "not in the drive" applies only to the minutes the drive was on (~150 per night), and OUT_DQ/LES timestamps may differ by seconds.
Skipped: Q (width is set by wander, not measured); a speed sweep (only 0 and ~0.49 Hz available, spin-up transients not isolated); tracker angle; non-LES channels other than PD and V1-V4; any data not on Dropbox (NDS fetches not allowed); other nights (only these three have LES h5).

## Conclusion
Only one narrow line in 1-250 Hz meets all the criteria: **33.57-33.60 Hz**, in PIT, YAW and SUM, present at rest, not shifting with rotation (within 0.03 Hz), not in the
V1-V4 drive records, on all three nights. It is 2-5x weaker at rest than rotating in 12-04 (D, cause unknown), 20x weaker on 11-16, wanders 33.4-34.0 Hz (up to 33.9 late on 12-04),
and has 2 f_rot sidebands plus a possible 2nd harmonic at 67.13 Hz. No second candidate exists. The ~29 Hz of the old setup is not seen (no line at 25-31 Hz in LES). Whether this is the free z resonance or something else is **not established**.
The 16, 24.9 and 60 Hz-family lines look electrical. Low-frequency (<16 Hz) lines are rotation combs or swing.

Sweep window 32.5-34.5 Hz: it contains the line (range 33.40-34.03 Hz) with 0.9 Hz of margin below and 0.5 Hz above. If rotating, the 2 f_rot sidebands at ~32.7 and ~34.55 sit at the window edges.
Figures: `fig1_line_vs_time.png`, `fig2_asd_rest_vs_rot.png`. Intermediates: scratchpad `les_survey/psd_*.npz`.
