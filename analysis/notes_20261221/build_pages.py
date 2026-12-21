"""Three notes pages (2 Hz coast, z resonance, 1 Hz laser night). Text here; figures from
  ../spin2hz_20261220/notes_figs.py FIGDIR, ../zres_notes_20261221/zres_figs.py FIGDIR SIDECAM_PSD,
  ../night_gov1hz_20261217/speeds_fig.py FIGDIR/h1_speeds.png, and h1_pairs.png / h1_wander.png taken from
  ../night_gov1hz_20261217/notes_20261218.html (its 3rd and 4th images).
usage: python3 build_pages.py FIGDIR      writes FIGDIR/page_{2hz,z,1hz}/ (index.html + figures)"""
import os, sys, shutil
N = sys.argv[1]
CSS = """<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Libre+Caslon+Text:wght@400;700&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0d1416);--ink:light-dark(#14161a,#e8ecec);--mute:light-dark(#5a6066,#9aa5a6);--rule:light-dark(#d9dcde,#2a3436);--teal:light-dark(#0b5d63,#5fb6bb);--band:light-dark(#eef5f5,#132124)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.6 Inter,system-ui,sans-serif;overflow-x:clip}
main{max-width:1180px;margin:0 auto;padding:28px 20px 60px}
h1{font:400 clamp(30px,4.4vw,46px)/1.08 'Libre Caslon Text',Georgia,serif;margin:6px 0 14px;max-width:24ch}
h2{font:700 22px/1.25 'Libre Caslon Text',Georgia,serif;margin:44px 0 10px;padding-top:14px;border-top:1px solid var(--rule)}
p,li{max-width:72ch}.lede{font-size:18px}
.meta{color:var(--mute);font-size:14px}
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:2px;background:var(--rule);border:1px solid var(--rule);margin:22px 0}
.figs div{background:var(--bg);padding:12px 14px}.figs b{display:block;font:400 30px/1.1 'Libre Caslon Text',Georgia,serif;color:var(--teal)}.figs span{font-size:13.5px;color:var(--mute)}
figure{margin:18px 0 8px}figure img{width:100%;height:auto;display:block;background:#fff;border-radius:4px}
figcaption{font-size:14px;color:var(--mute);margin-top:6px;max-width:100ch}
.lab{display:inline-block;font-size:12px;font-weight:600;color:var(--teal);border:1px solid var(--teal);border-radius:3px;padding:0 5px;margin-right:6px;vertical-align:1px}
.note{background:var(--band);border-left:3px solid var(--teal);padding:10px 16px;margin:16px 0}
table{border-collapse:collapse;font-size:14.5px;margin:10px 0}td,th{padding:5px 10px;border-bottom:1px solid var(--rule);text-align:right;white-space:nowrap}th{font-weight:600;color:var(--mute)}td:first-child,th:first-child{text-align:left}
.scroll{overflow-x:auto}code{font-size:13.5px;overflow-wrap:anywhere}
.nav{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14px;margin:6px 0 0}.nav a{color:var(--teal)}
ol.ev>li{margin:0 0 14px}
</style>"""

def page(slug, title, desc, body):
    d = f'{N}/page_{slug}'; os.makedirs(d, exist_ok=True)
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="claude:search" content="{desc}">{CSS}</head><body><main>{body}</main></body></html>"""
    open(f'{d}/index.html', 'w').write(html); return d

def fig(src, cap, alt):
    return f'<figure><img src="{src}" alt="{alt}"><figcaption>{cap}</figcaption></figure>'

# ---------------------------------------------------------------- 2 Hz coast
b2 = f"""
<p class="meta">Decay sail · free coast 2026-12-20, 14:21–16:08 EST · field off, laser off · labels: <span class="lab">M</span>measured <span class="lab">D</span>derived · not reviewed; interpretations not approved</p>
<h1>From 1.88 Hz the damping flattens at ~210 µHz, and the drag peaks follow 12.77 Hz / n up to n = 7</h1>
<p class="lede">One free coast from 1.883 Hz down to 0.397 Hz (6262 turns, none dropped). The rotor was spun up with the governor
until its speed cap tripped at 1.88 Hz, then left to coast. It is the fastest coast so far.</p>
<div class="figs">
<div><b>298 → 210</b><span>µHz: damping between peaks, 0.42 Hz → flat from 1.1 to 1.8 Hz <span class="lab">M</span></span></div>
<div><b>n = 7–18</b><span>drag peaks at n·f = 12.72–12.85 Hz, n = 10 and 12 new <span class="lab">M</span></span></div>
<div><b>2</b><span>strong peaks off the series: 1.49 and 1.70 Hz, unexplained <span class="lab">M</span></span></div>
<div><b>1–10</b><span>µHz scatter of the damping in 30-s blocks, 0.6–1.8 Hz: no rise with speed <span class="lab">M</span></span></div>
</div>
{fig('spin2hz_gamma.png', 'Local damping γ = −d ln f/dt from the tracker turn times, 15-turn smoothing, against the rotation rate (the coast runs right to left). Blue: this coast. Orange: the 12-17 free coast from 1.0 Hz, which lies on top of it. Circles: median in each band, between the peaks. Dotted lines: f = 12.77 Hz / n, n labelled on top.', 'Local damping against rotation rate with drag peaks')}

<h2>Between the peaks the damping falls with speed, then stops falling at ~1.1 Hz</h2>
<p><span class="lab">M</span>Linear fit of ln f in each band, error from 60-s blocks:</p>
<div class="scroll"><table><tr><th>f (Hz)</th><th>0.40–0.45</th><th>0.45–0.50</th><th>0.50–0.55</th><th>0.55–0.60</th><th>0.60–0.70</th><th>0.9–1.0</th><th>1.1–1.2</th><th>1.3–1.4</th><th>1.5–1.6</th><th>1.7–1.8</th></tr>
<tr><td>γ (µHz)</td><td>298 ± 4</td><td>269 ± 3</td><td>251 ± 2</td><td>243 ± 1</td><td>237 ± 3</td><td>233 ± 9</td><td>212 ± 2</td><td>210 ± 1</td><td>211 ± 17</td><td>213 ± 19</td></tr></table></div>
<p>Over 0.43–0.97 Hz the 12-17 coast gives the same baseline and the same peaks, three days apart <span class="lab">M</span>. Above 1.1 Hz the
baseline is flat to within the errors; the large errors above 1.5 Hz come from the noise below, not from a change in level.</p>

<h2>Resonances: one series at 12.77 Hz / n, plus two peaks that don't fit it</h2>
<ul>
<li><span class="lab">M</span>Strong peaks (15-turn local γ more than 1.6× the median within ±0.05 Hz) at n·f = 12.78–12.81 Hz for n = 10, 12, 13, 14, 15, 17, 18,
and at 12.72 (n = 8) and 12.85 Hz (n = 7), where the noise is larger. Heights 1.7–3.6× the local median. n = 10 and 12 are above the 12-17 coast's range, so they are new.</li>
<li><span class="lab">M</span>Doublets: a second peak at 1.078 Hz (12 × f = 12.93) and 1.619 Hz (8 × f = 12.95), as on 12-17 (12.91–12.93).</li>
<li><span class="lab">M</span>Not seen or weak: n = 9 (1.419 Hz), n = 11 (1.161 Hz), n = 16 (0.798 Hz, 1.4–1.9× in the 5-turn test). Below 0.64 Hz (n ≥ 20) nothing stands above the
controls (peak/median 1.11 at 12.77/n vs 1.08 halfway between), as on 12-17.</li>
<li><span class="lab">M</span><b>Two strong peaks off the series: 1.704 Hz (3.0×) and 1.491 Hz (3.5×).</b> <span class="lab">D</span>1.704 = 2 × 12.78 / 15,
a half-integer member; 1.491 × 8.5 = 12.67, which does not fit cleanly. Not explained; the video at those speeds has not been checked.</li>
</ul>
<p class="note">What the 12.77 Hz series is has not been identified. It is not seen as a line in the LES (12-18 search). It is tied to rotation speed, not time: on the
1 Hz night the n = 13 and 14 peaks recur at the same speed to 0.4–0.6 mHz while start speeds vary by 4.8 mHz.</p>

<h2>Noise: in fixed time windows the damping is as steady at 1.8 Hz as at 0.8 Hz</h2>
{fig('spin2hz_noise.png', 'Left: γ from a straight-line fit of ln f over consecutive 30-s blocks; grey blocks lie within 0.012 Hz of a known peak. Middle: robust scatter of the turn period about a 31-turn running mean, in 0.1 Hz bands. Right: within-turn modulation of the tracked angle, 1× and 2× per turn, as rate amplitudes in 30-s windows.', 'Damping in 30-second blocks, turn-time jitter and within-turn modulation against rotation rate')}
<ul>
<li><span class="lab">M</span>Between the peaks, the scatter of γ over 30-s blocks is 1–10 µHz in every 0.1 Hz band from 0.6 to 1.8 Hz, with no trend with speed. The last band (1.8–1.9 Hz, 4 blocks) is 28 µHz, next to the n = 7 peak.
A few blue outliers (1.30, 1.72, 1.84 Hz) sit in the tails of the n = 10, 1.70 Hz and n = 7 peaks.</li>
<li><span class="lab">M</span>Turn-time jitter: 0.10–0.15 ms from 0.55 to 1.35 Hz, 0.16–0.18 ms from 1.4 to 1.8 Hz, 0.21 ms in the last band.</li>
<li><span class="lab">D</span>The local γ in the first figure uses a fixed 15 turns, which is 37 s at 0.4 Hz but 8 s at 1.88 Hz. That is why it looks much noisier at high speed: a slope over a shorter time scatters more even with a constant timing jitter.</li>
<li><span class="lab">M</span>Within-turn modulation: the 1× term falls from 51 deg/s at 0.40 Hz to ~17 deg/s at 1.1–1.2 Hz, then rises to 29 deg/s at 1.88 Hz; the 2× term rises from 8.5 to 27 deg/s.
<span class="lab">D</span>As an angle the 2× term stays at 1.1–1.4°, which looks like a fixed angle error of the readout, not a speed change. The single 791 deg/s sample that tripped the speed cap at a
677 deg/s mean comes from this modulation.</li>
</ul>
<h2>Open</h2>
<ul><li>Identify the 1.49 and 1.70 Hz peaks; look at the video at those speeds.</li>
<li>Why the turn-time jitter rises ~1.5× above 1.4 Hz (fewer frames per turn: 125 at 0.4 Hz, 27 at 1.88 Hz, at 50 fps).</li>
<li>For a 2 Hz hold: more speed-cap headroom (~900–950 deg/s) or a cap on a smoothed rate; not decided.</li></ul>
<p class="meta">Data: Dropbox <code>spinup/2026-12-20/spin2hz/</code> (tracker <code>blob_live_gps1481829256.csv</code>). Analysis and tables:
<code>analysis/spin2hz_20261220/README.md</code>, <code>coast.py</code>; figures on this page: <code>notes_figs.py</code>.</p>
"""
d = page('2hz', 'Free coast from 1.88 Hz', 'Lab notes on a free coast of a levitated rotor from 1.88 Hz: damping against rotation rate, drag resonances at 12.77 Hz divided by an integer, and the noise of the readout against speed. Two figures with captions and short notes.', b2)
for f in ('spin2hz_gamma.png', 'spin2hz_noise.png'): shutil.copy(f'{N}/{f}', d)

# ---------------------------------------------------------------- z resonance
bz = f"""
<p class="meta">Decay sail · evidence from 12-04 (LES, side camera) and 12-17 (centre-electrode drive) · labels: <span class="lab">M</span>measured <span class="lab">D</span>derived <span class="lab">A</span>assumed · not reviewed; interpretations not approved</p>
<h1>The rotor's vertical (z) resonance is at 33.5–33.6 Hz</h1>
<p class="lede">Five pieces of evidence point to the same line. It is the only strong narrow line in the position sensor at rest. The side camera sees the
plate bounce up and down at that frequency. A vertical force from the centre electrode drives a resonance there. Its frequency falls with the
electrode voltage as V², with the sign and roughly the size of an electrostatic pull across the gap. And the size of the driven motion is about what Q·F/k gives.</p>
<div class="figs">
<div><b>33.53–33.61</b><span>Hz, resonance f0 (driven, by V_dc) <span class="lab">M</span></span></div>
<div><b>270–350</b><span>Q from the driven sweeps <span class="lab">M</span></span></div>
<div><b>~10 µm</b><span>undriven amplitude at the plate edge <span class="lab">M</span></span></div>
<div><b>0.31 N/m</b><span>vertical stiffness, with m = 7 mg <span class="lab">D</span><span class="lab">A</span></span></div>
</div>

<h2>The evidence</h2>
<ol class="ev">
<li><b>It is the only strong narrow line in the LES at rest.</b> <span class="lab">M</span>12-04, 77 minutes before the first spin-up: one strong line in 2–250 Hz, at 33.60 Hz in this
average, 622× the running median of PIT power (YAW 488×, SUM 351×). The next strongest are far weaker: its ±0.62 Hz sidebands (14–21×), mains lines in SUM (59.9 Hz 34×, harmonics ≤ 10×), and a line at
12.85 Hz in YAW only (4.6×; not seen in PIT or SUM, not identified). The same line is in every LES night (11-16, 12-03, 12-04), at rest, swinging and rotating, and does not move
with rotation speed (0 vs 0.49 Hz, within 0.03 Hz). It is not in the drive records (V1–V4) and not a mains harmonic.
{fig('z1_les_rest.png', 'LES PIT and YAW amplitude spectra, rotor at rest, 12-04 (FE GPS 1480468629–1480473266, 60-s Welch). Right: zoom. The line wanders 33.52–33.63 Hz in 5-minute pieces, which widens it. Sidebands at ±0.62 Hz are present at rest (the 12-16 survey listed sidebands only when rotating); not explained.', 'LES spectrum at rest with one line at 33.6 Hz')}</li>
<li><b>The side camera sees the plate bounce at that frequency; the mount doesn't move.</b> <span class="lab">M</span>Rotor at rest, 12-04 00:08: the plate edge has a line at
33.5 Hz, ~10 µm; the fixed screw beside it shows nothing at the 0.2 µm/√Hz floor. Across the tabs the motion is in phase (gain 0.76–1.35 relative to the centre, phases within ±1.5°), so it is a
vertical bounce, not a rocking about the line of sight. A tilt toward or away from the camera can't be seen from this view.
{fig('z2_sidecam.png', 'Vertical position of the rotor plate edge and of a fixed screw from the side camera (425 fps, two 30-s clips with the rotor still). The broad hump at 120–180 Hz is in both, so it is the camera or lighting, not the rotor.', 'Side camera spectra of rotor plate and fixed screw')}</li>
<li><b>A vertical force at that frequency drives a resonance.</b> <span class="lab">M</span>12-17: a sine on the centre electrode (a disc under the rotor's axis, which pulls straight down) stepped through 33.40–33.80 Hz.
The LES response peaks with a phase swing of about 150°, the shape of a driven oscillator: f0 = 33.528 ± 0.007 Hz, Q = 350 ± 49 at V_dc 4000 (6σ). The
undriven line the same day was 33.545 Hz.
{fig('z3_driven.png', 'S2 (12-17): LES PIT response per count of drive on the centre electrode (amplitude 800 counts), at two DC levels, with driven-oscillator fits. YAW and SUM agree. Dotted: the undriven line that day.', 'Driven response amplitude and phase around 33.5 Hz')}</li>
<li><b>Its frequency falls as V_dc², with the sign and rough size of a vertical electrostatic pull.</b> <span class="lab">M</span>12-17 S3, five DC levels: the response grows linearly with V_dc and
extrapolates to zero near 0 V (V_r = −1 ± 3 V). So the force is the electrode's V_dc times the drive. f0 falls by −2.3 ± 0.4 mHz per (1000 counts)².
<span class="lab">D</span><span class="lab">A</span>An electrode pulling across a gap gives a negative vertical stiffness ε₀A V² / gap³. A parallel-plate estimate for the centre disc (r 0.58 mm) gives −1.8, within ~30 % of the measured −2.3.
It rests on three assumed inputs (7 mg mass, the 0.37 mm design gap, the DC calibration), and the formula is rough for a disc not much wider than the gap; the gap enters cubed (0.34 mm would give −2.3). Same sign and V² dependence; the size agreement is rough. For a sideways mode, a disc much smaller than the rotor barely changes its pull.
{fig('z4_ladder.png', 'Left: resonance frequency at each DC level (S3 points with the joint-fit Q and phase; S2 points fitted freely), joint fit, and the parallel-plate estimate (dashed). Right: peak response against V_dc with the joint fit. Calibration 0.0134 V/count assumed for the DC path.', 'Resonance frequency against V_dc squared, and amplitude against V_dc')}</li>
<li><b>The size of the driven motion is about right.</b> <span class="lab">D</span>Force C′·V_dc·v = 3.9 × 10⁻⁸ N at V_dc 4000, amplitude 800 counts. With k = 0.31 N/m and Q = 350,
QF/k = 44 µm. Measured: ~6 PIT counts at the peak, ~30 µm with the rough 5 µm/count from the side camera. The two agree within 1.5×.</li>
</ol>

<h2>Why 33.5 Hz</h2>
<p><span class="lab">D</span>In diamagnetic levitation the rotor floats where the magnetic push, which goes as the gradient of B², balances gravity. The stiffness comes from how fast that
gradient changes with height. Mass and susceptibility cancel:</p>
<p class="note">ω<sub>z</sub>² = g · (B²)″ / (−(B²)′), &nbsp; so &nbsp; f<sub>z</sub> = (1/2π) √(g / L), &nbsp; with L = −(B²)′ / (B²)″.</p>
<p>33.5 Hz needs L = g / ω² = 0.22 mm: near the float height, B² must change on a ~0.2 mm length scale. <span class="lab">D</span>We have not checked this against a field model of our magnet.
The electrostatic part is small: at V_dc 4000 it lowers f0 by 37 mHz, 0.1 %.
The other low mode, at 0.72 Hz, is the soft sideways/tilt motion: it is (33.5/0.72)² ≈ 2000× softer, and the side camera sees only 0.2–0.4 µm of it at the tab.</p>

<h2>Not established</h2>
<ul><li>What drives the undriven motion: ~10 µm is about 10⁵ × the thermal amplitude (√(kT/k) ≈ 0.1 nm).</li>
<li>The ±0.62 Hz sidebands at rest, and the weak 12.85 Hz line in YAW at rest (near the 12.77–12.93 Hz drag-peak series; one check only). The 33.6 Hz line also wanders by ±0.1 Hz minute to minute; Q from a ringdown is not measured.</li>
<li>Whether the bounce affects the damping: on 12-04 the coast with the larger bounce has the smaller γ (r = −0.63 on speed-corrected Δγ). One night only; cause and direction unknown.</li>
<li>Mass 7 mg (from the 7 × 10⁻⁵ N weight), the 0.37 mm gap (design value; levitation height not measured) and the DC calibration are assumed in the derived numbers.</li></ul>
<p class="meta">Sources: <code>analysis/les_zres_survey_20261216/</code>, <code>analysis/t0_fz_20261204/</code>, <code>analysis/ctr_s2_20261217/</code> (S1–S3), <code>analysis/bounce_vs_gamma_20261218/</code>.
Figures on this page: <code>analysis/zres_notes_20261221/zres_figs.py</code>.</p>
"""
d = page('z', 'Vertical resonance at 33.5 Hz', 'Lab notes showing that a levitated rotor has its vertical bounce resonance at 33.5 Hz: position-sensor spectrum, side-camera motion, a driven electrostatic sweep and its frequency shift with voltage, and the levitation physics that sets the frequency. Figures with captions and a numbered evidence list.', bz)
for f in ('z1_les_rest.png', 'z2_sidecam.png', 'z3_driven.png', 'z4_ladder.png'): shutil.copy(f'{N}/{f}', d)

# ---------------------------------------------------------------- 1 Hz night
b1 = f"""
<p class="meta">Decay sail · laser pairs at ~1 Hz, night of 2026-12-17/18 (series b and c) · labels: <span class="lab">M</span>measured <span class="lab">D</span>derived · not reviewed except where marked; interpretations not approved</p>
<h1>At 1 Hz the laser effect is +2.68 ± 0.88 µHz, consistent with 1/f scaling, but the pair scatter is worse</h1>
<p class="lede">This is the only laser night at 1 Hz so far. The other laser runs were at 0.45–0.49 Hz. The 2 Hz coast (12-20) and the 1.4 Hz checks (12-20, 12-21) had no laser pairs.
The headline number uses a fit rule chosen after seeing the data (below); with whole-coast fits the result is +2.0 ± 1.6 µHz.</p>
<div class="figs">
<div><b>+2.68 ± 0.88</b><span>µHz laser effect, fits between the drag peaks, 13/13 pairs <span class="lab">M</span></span></div>
<div><b>+2.81 ± 0.15</b><span>µHz expected from the 0.45–0.47 Hz runs scaled as 1/f <span class="lab">D</span></span></div>
<div><b>2.25</b><span>µHz pair scatter = 2.15 × 10⁻⁶ Hz/s <span class="lab">M</span></span></div>
<div><b>1.6–1.8×</b><span>worse scatter in torque units than at 0.47 Hz <span class="lab">D</span></span></div>
</div>
{fig('h1_pairs.png', 'Δγ = γ(−) − γ(+) per pair, with γ fitted on each coast’s last pass through 0.935–0.975 Hz, between the n = 14 and n = 13 drag peaks. Green: laser on; open: laser off. Bands: mean ± sem. Grey: the night’s stop and resume (series b ended at 04:06 on a false watchdog reading; c ran 06:57–11:17).', 'Pair differences through the night, laser on and off')}

<h2>The night</h2>
<ul>
<li><span class="lab">M</span>55 coasts (b 27, c 28), governor to 1.0 Hz, 420-s coasts, laser pattern off, on, on, off. 54 reached 1 Hz; c-O20 stopped at 0.28 Hz and is out with its partner.</li>
<li><span class="lab">M</span>Coasts sit at 0.94–0.96 Hz; γ 223.9 µHz, per-coast sd 3.0 µHz.</li>
<li><span class="lab">M</span>c-O17 (−, laser on) has a rate dip in its first ~40 s (0.996 → 0.973 Hz, then back to 0.988), with a clean tracker record. Cause not known.</li>
</ul>

<h2>The laser effect, and how it depends on the fit</h2>
<div class="scroll"><table><tr><th>fit</th><th>laser effect (µHz)</th><th>pair scatter (µHz)</th></tr>
<tr><td>between peaks, last pass (headline)</td><td>+2.68 ± 0.88</td><td>2.25</td></tr>
<tr><td>between peaks, every in-band turn</td><td>+1.86 ± 1.09</td><td>2.77</td></tr>
<tr><td>same, c-O17's pair dropped</td><td>+2.52 ± 0.89</td><td></td></tr>
<tr><td>whole coast, c-O17 out</td><td>+2.0 ± 1.6</td><td>4.0</td></tr>
<tr><td>whole coast, c-O17 kept</td><td>−0.28 ± 2.78</td><td></td></tr>
<tr><td>headline fit with a start-speed term (12-20)</td><td>+2.66 ± 0.90</td><td>2.29</td></tr>
<tr><td>independent re-derivation (reviewer, 12-18)</td><td>+2.63 ± 0.87</td><td></td></tr></table></div>
<p>The last-pass rule was chosen on 12-18 after seeing c-O17, as the lowest-scatter fit. Whole-coast fits depend on that one coast; the between-peaks fits
don't, within their errors. The start-speed term changes nothing here: the governor starts every coast at the same speed, and the fitted slope is consistent with zero.</p>

<h2>Across speeds: the effect scales as 1/f, the scatter does not</h2>
{fig('h1_speeds.png', 'Each run’s laser effect and pair scatter multiplied by its mean coast speed (torque units, 10⁻⁶ Hz/s), so an effect that goes as 1/f plots flat. 0.45–0.47 Hz ungoverned runs: start-speed term; governed runs: no term. Blue band: weighted mean ± error of the 0.45–0.47 Hz runs (χ² 6.2 / 7). Orange: the 1 Hz night.', 'Laser effect and scatter in torque units for each night')}
<ul>
<li><span class="lab">D</span>Laser effect × f: 2.56 ± 0.84 at 1 Hz against 2.69 ± 0.14 at 0.45–0.47 Hz. So a 1/f effect predicts +2.81 ± 0.15 µHz at 0.955 Hz; the night gives +2.68 ± 0.88.
A speed-independent effect, the +5.75 ± 0.31 µHz of the 0.45–0.47 Hz runs, is 3.3σ away with the headline fit, and 2.3σ away with the whole-coast fit (+2.0 ± 1.6). Consistent with 1/f; the 1 Hz night alone is not a detection.</li>
<li><span class="lab">D</span>Pair scatter × f: 2.15 at 1 Hz against 1.18–1.35 at 0.47 Hz.</li>
<li>Same laser setting in all nine runs: setpoint 1000 counts (each run's <code>laser.csv</code>), ND2 in the November–December run names; the weekend runs' filter is not in their names. Power is not checked: the PD reading logged at each switch is taken at the switching moment and the PD wanders (unexplained), so it can't confirm equal power.</li>
<li>In the figure: every ungoverned night at 0.47 Hz with 52 pairs analysed with the start-speed term (11-27, 11-28, 12-04, 12-06), and all three weekend runs. Not in it: 11-16 (ND4, a different power) and 12-03 (10 coasts). The 0.47 Hz runs come from two pipelines (earlier nights; weekend runs in <code>weekend_gov_20261219</code>).</li>
</ul>

<h2>Why the scatter is worse at 1 Hz</h2>
{fig('h1_wander.png', 'One pair at 1 Hz (left) and at 0.47 Hz (right), laser off. Bottom: rate minus an exponential fit (labelled µHz; the steps are several mHz). At 1 Hz the residual is ~10× larger, with the largest steps at the n = 13 and n = 14 drag peaks near the start and end of the coast.', 'Example coast pairs at 1 Hz and 0.47 Hz with residuals')}
<ul>
<li><span class="lab">M</span>The turn rate wanders within each coast: residual rms ~1.4 mHz at 0.95 Hz, the same wander the free coasts show above ~0.65 Hz.</li>
<li><span class="lab">M</span>The n = 14 (0.912 Hz) and n = 13 (0.983 Hz) drag peaks sit at both ends of each coast. Fitting between them cuts the scatter 2–3×.</li>
<li>The remaining 2.2 µHz is not explained.</li>
</ul>
<p class="meta">Sources: <code>analysis/night_gov1hz_20261217/README.md</code> and <code>notes_20261218.html</code> (full notes, figures above from there),
<code>analysis/review_blind_20261218/</code>, <code>analysis/weekend_gov_20261219/README.md</code>. Cross-speed figure: <code>analysis/night_gov1hz_20261217/speeds_fig.py</code>.</p>
"""
d = page('1hz', 'Laser night at 1 Hz', 'Lab notes on the one laser night at 1 Hz rotation: pair differences with laser on and off, how the result depends on the fit, a comparison of the laser effect and scatter across all nights in torque units, and why the scatter is worse at 1 Hz.', b1)
shutil.copy(f'{N}/h1_2.png', f'{d}/h1_pairs.png'); shutil.copy(f'{N}/h1_speeds.png', d); shutil.copy(f'{N}/h1_3.png', f'{d}/h1_wander.png')
print('ok')
