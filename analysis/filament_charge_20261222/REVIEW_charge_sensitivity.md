# Review: is the V1 null (rho) sensitive to rotor charge? 2026-12-22

Independent re-derivation by the reviewer agent. Labels: M measured, D derived, A assumed.
**Not approved by Molly; interpretation only.** No hardware, ssh or git used. Scripts (in this folder, run from it):
`review_scripts/capfem.py`, `review_scripts/run_fem.py`, `review_scripts/extra.py`, `review_scripts/reana.py`.

## Result in brief

- **The null is sensitive to charge.** For the real rotor geometry, V* moves by **0.7 V per volt of rotor potential
  from charge** (range 0.5 to 1.0 for gaps 0.25 to 0.50 mm) (D, field solve). The simple model assumed 1.0.
- So insensitivity does **not** explain tonight's null result. A rotor charged to −10 V would have moved rho by about
  **−1.1** (range −0.9 to −1.3), close to the −1.2 quoted (D).
- The claim "V* ≈ (q/C)(C_s/C)" is **correct under conditions** as algebra, but its conclusion (weak sensitivity) is
  wrong here. It assumed a ~1 cm rotor; the rotor is **Ø3.50 mm × 0.75 mm** (drawing, `docs/STATUS.md`), so about
  half of its capacitance is not gap-like.
- A V2–V4 DC step moves the null directly (0.66 V per volt, D) whatever the charge. It tests the readout, not the
  charge sensitivity.
- The most charge-sensitive observable is the same measurement with the **AC (and DC) on all four electrodes
  together**: about 9× the charge force per volt of drive, and a null that moves 4 V per volt of rotor potential (D).

## 1. Force at ω (lumped model)

Rotor: floating conductor, charge q. C_1, C_p: rotor to CTR and to the phases (V_p on all three). C_s: rotor to
everything grounded. C_Σ = C_1 + C_p + C_s. α_i = C_i/C_Σ. K: direct electrode-to-electrode and electrode-to-ground
capacitances (they depend on z because the rotor screens them). Primes are d/dz.

Rotor potential: φ = (q + C_1 V_1 + C_p V_p)/C_Σ = φ_q + α_1 V_1 + α_p V_p, with φ_q = q/C_Σ.

Energy at fixed q and fixed electrode potentials: Ũ = (q + C_1V_1 + C_pV_p)²/(2C_Σ) − ½ Σ c_ij V_i V_j, F = −∂Ũ/∂z.
With V_1 = V_dc + v cos ωt:

    F_ω / v = a_1 · V_dc + a_p · V_p − q · α_1'
    a_1 = d/dz [ C_1(1 − α_1) + K_1 ]        (CTR's total capacitance to everything else, through and around the rotor)
    a_p = −d/dz [ C_1 C_p / C_Σ + K_1p ]      (CTR-to-phase capacitance through and around the rotor)
    F_2ω = ¼ a_1 v²                           (no q in it)
    q also gives a static force q² C_Σ'/(2C_Σ²), no ω part.

Null: **V* = (q α_1' − a_p V_p) / a_1 = κ φ_q + η_p V_p**, with κ = C_Σ α_1'/a_1 and η_p = −a_p/a_1.

The charge term is −q v α_1', and α_1' = −(α_1/z)(n_1 − n_Σ), where n = −d ln C / d ln z (1 for a parallel plate, ~0
for capacitance that does not depend on the gap). **The charge force exists only to the extent that C_1 and C_Σ scale
differently with the gap.**

Validity (A): quasi-static (graphite relaxes instantly at 33 Hz); small pure-z motion (predicted amplitude ~9 µm of
370 µm at V_dc 4000); axisymmetric continuous electrodes (the 0.1 mm sector gaps are narrower than the gap h; the
Snowflake cut-outs are ignored, which if anything raises κ); bare-metal surfaces, no patch potentials; amplifier
output at 0 counts taken as 0 V. Constant offsets from the last two add a fixed term to V* and do not change κ.

## 2. The claim, and numbers

**Uniform-gap limit** (C_1, C_p ∝ 1/z, C_s constant, K = 0), s = C_s/C_Σ:

    V* = φ_q · s / (1 − α_1(1 + s))

This is the claim, times 1/(1 − α_1(1+s)) ≈ 1.1. **Correct under those conditions.** Two things break them here:

1. What matters is not "capacitance to ground" but all capacitance that depends weakly on the gap: the rim, the top,
   and the fringe, wherever it lands. Phases held at 0 V count as ground. Extending the phase electrode from r = 1.95
   to 3.2 mm halves C_s/C_Σ (0.43 → 0.21) and leaves κ unchanged at 0.73 (D).
2. The direct term K_1 (the rotor screens CTR's own fringe field as it approaches) cuts a_1 to 0.55 of C_1/z, which
   raises κ.

**Field solve** (D): axisymmetric finite-volume Laplace solver, rotor disk R 1.75 mm, CTR to r 0.635 (midline of the
bare ring), phases to r 1.95, ground beyond, walls at 25 mm. Checks: isolated thin disk gives 1.03 × 8ε₀R; CTR
capacitance at 0.05 mm gap gives 1.01 × ε₀A/h; halving the grid changes κ by 3 %.

| Case | C_Σ pF | C_1 pF | C_p pF | C_s pF | C_s/C_Σ | 1 − n_Σ | κ = dV*/dφ_q | η_p = dV*/dV_p |
|---|---|---|---|---|---|---|---|---|
| **h 0.37, t 0.75 (nominal)** | 0.458 | 0.0303 | 0.232 | 0.195 | 0.43 | 0.40 | **0.73** | **0.66** |
| h 0.25 | 0.586 | 0.0449 | 0.344 | 0.198 | 0.34 | 0.33 | 0.51 | 0.82 |
| h 0.50 | 0.385 | 0.0224 | 0.170 | 0.192 | 0.50 | 0.45 | 1.02 | 0.44 |
| h 0.70 | 0.324 | 0.0160 | 0.119 | 0.189 | 0.58 | 0.52 | 1.67 | 0.00 |
| t 0.50 | 0.437 | 0.0303 | 0.231 | 0.176 | 0.40 | 0.38 | 0.70 | 0.70 |
| R 1.88 | 0.509 | 0.0303 | 0.244 | 0.235 | 0.46 | 0.38 | 0.69 | 0.58 |
| bare ring grounded | 0.458 | 0.0257 | 0.227 | 0.205 | 0.45 | 0.40 | 0.75 | 0.82 |
| grounded lid 3 mm above | 0.481 | 0.0303 | 0.232 | 0.219 | 0.46 | 0.44 | 0.79 | 0.62 |

Parallel-plate CTR capacitance at 0.37 mm: ε₀π(0.58 mm)²/h = 0.0253 pF (0.0303 with the ring midline) (D).
Nominal: a_1 = −4.5 × 10⁻¹¹ N/V², α_1' = −72 m⁻¹ (D).

**Control that should fail** (D): thin disk (t 0.02) at h 0.05 mm, where nearly all capacitance is gap-like: κ = 0.10,
1 − n_Σ = 0.05. The cancellation is real; it just needs h ≪ R and a thin rotor, which this is not.

**Sensitivity** (D; 0.0125 V/count A; V_dc levels 1000 and 4000 counts): dρ/dV* = 3000/(1000 − V*)² per count.

| Baseline | dρ/dV* | dρ/dφ_q | dρ/dq | For Δρ = 0.1 |
|---|---|---|---|---|
| Evening runs, ρ ≈ 4.0, V* ≈ 0 | 0.24 /V | 0.175 /V | 6 × 10⁻⁸ per e | **0.57 V** of rotor potential (0.42–0.83 for κ 1.0–0.5), **0.26 pC = 1.6 × 10⁶ e** |
| Morning runs, ρ ≈ 3.0, V* ≈ −500 counts | 0.107 /V | 0.078 /V | 2.7 × 10⁻⁸ per e | 1.3 V, 0.59 pC = 3.7 × 10⁶ e |

## 3. A DC level on V2–V4

V* = κ φ_q + η_p V_p. The V_p term has no q in it.

- A step ΔV_p moves the null by η_p ΔV_p = **0.66 ΔV_p** (0.44–0.82 for h 0.50–0.25) (D), whatever the rotor charge.
  It does **not** test sensitivity to q.
- What it does test: that the readout responds to a known null shift (an end-to-end check of ρ), and the model itself,
  since η_p depends steeply on the gap. Example: V_p = +200 counts should take ρ from 4.0 to about 4.45.
- It does not change κ. It moves the working point, which changes dρ/dV*, but the noise on ρ grows by the same factor
  (the noise on the amplitudes is additive, see §5), so nothing is gained in resolvable charge.

## 4. Which observable is sensitive to q

Scale (D from M): YAW reads 16 counts for a predicted 1.13 × 10⁻⁸ N at ω, so ~1.4 × 10⁹ counts/N on resonance.
Amplitude noise per 12 s window is ~0.3–0.6 counts (M, §5), not the 0.06 that 0.2 counts/√Hz would give.

| Rank | Observable | Charge signal, counts per volt of φ_q at AC 400 counts | Null shift per volt of φ_q | Comment |
|---|---|---|---|---|
| 1 | **AC + DC on all four electrodes together** | **2.1** (9.0× today) | **4.0** (3.1–5.0) | Rotor sees the whole board against its surroundings. Background per volt 1.6× today. |
| 2 | AC + DC on V2–V4 only, CTR at 0 | 1.8 (8.0×) | 3.0 | Nearly as good; leaves V1 free |
| 3 | Today: AC + DC on V1 only | 0.23 | 0.73 | Works; ~1 V of φ_q per run |
| 4 | AC on V1, DC stepped on all four | 0.23 (same force) | 2.1 | Same signal as today, 3× less background; no gain against additive noise |
| 5 | Phase split between the two V_dc levels (f0 shift linear in q) | ~0.3° per V (A, rough) | — | Free by-product of the present data; resolves ~3 V |
| 6 | f0 shift ∝ q² | −3.7 mHz at φ_q = 10 V | — | Quadratic, sign-blind, steep in h; weak |
| 7 | Lateral mode | 0 by symmetry for a centred rotor | — | Only through off-centring; mode not identified |
| — | 2ω (drive at f0/2) | **none** | — | F_2ω = ¼ a_1 v² has no q. Useful only as a charge-free monitor of gain, Q and f0 (0.4 counts at AC 400). Amplifier 2nd-harmonic distortion of ~1 % would drive ω directly at a comparable level. |

Differential drive between V1 and V2–V4 is the **insensitive** direction: with no surroundings, only differences
between board electrodes matter and q drops out. Common-mode drive is the sensitive one.
Constraint for rank 1–2: the amplifier is unipolar (dc ≥ amp), so the background amplitude is at least ∝ v²; at AC
1600 counts on all four it is ~40 counts (D), which sets the usable AC.

## 5. Checks on the measurement (reviewer's own, from the raw FE data)

- **Reversible ON step, robust fit, Hann lock-in:** no bias YAW +0.02 ± 0.13 (author −0.03 ± 0.10); bias YAW
  −0.00 ± 0.14 (author +0.15 ± 0.14); PIT +0.17 ± 0.17 and −0.14 ± 0.22. Agree within errors (ratio of error bars
  1.0–1.3).
- **Baseline:** ρ = 4.0 (YAW) and 4.5 (PIT) in both evening runs, so V* ≈ 0 to +1.8 V (D, A V/count). Before the vent
  it was −300 to −770 counts. So the −1.2 prediction (which starts from V* = 0) is self-consistent for these runs.
  YAW and PIT ratios differ by 0.5 (~4σ): unexplained.
- **Check the author did not claim, f0 against V_dc:** the model predicts f0(4000) − f0(1000) = **−19.9 mHz** at
  h 0.37 (−70 at 0.25, −7 at 0.50), i.e. a 16.6° phase split at Q 250. Measured: sweep shift −20 ± 13 mHz (M, log),
  phase split −21.6° and −18.5° in the two runs (M, this review). Ratio measured/predicted ≈ 1.0–1.3. This supports
  a_1, a gap near 0.37 mm, and the mode being vertical.
- **Noise is additive:** amplitude scatter is the same in counts at both levels (YAW 0.6 at 1000, 0.6–0.9 at 4000),
  5–10× the white-noise expectation (M). Likely leakage of the free 33.7 Hz line and kicks (A).
- **V2–V4 were at 0 counts** throughout both runs (M, OUT_DQ).
- **V/count:** 0.0125 is assumed for V1. V2–V4 measured 0.0124–0.0128 on the DC path (2026-11-11, log); V1 on the DC
  path is not measured. No superseded value used.

## Must-fix

1. **Rotor size.** The brief's "~1 cm scale" is wrong: Ø3.50 × 0.75 mm (drawing). With the real size, κ = 0.7, not ≪ 1.
   Do not record "the null is insensitive to charge".
2. **The ON-step fit tests the wrong hypothesis.** Charge on an isolated rotor in vacuum stays after the filament goes
   off, so the signature is a persistent step at the first ON, not a step that follows ON/OFF. For a persistent step
   the data give, depending on drift term and outlier handling: bias run YAW −0.08 ± 0.22 (with drift), −0.48 ± 0.17
   (no drift, robust), −0.07 ± 0.30 (no drift, all pairs); PIT −0.05 ± 0.36 to −0.62 ± 0.25. The quoted ±0.10–0.14
   does not apply. Full charging to −10 V (−1.1) is still disfavoured at ≥ 2.5σ in every variant; a change of 1.5–3 V
   (Δρ −0.3 to −0.5) is **not** excluded.
3. **A V2–V4 DC step is not a charge-sensitivity test** (§3). If run, describe it as a readout and model check.

## Suggestions

- Before concluding anything about the rotor, establish that the filament emits: measure the emission current in the
  bias lead (1 MΩ in series reads 1 mV per nA). "Glows" at 0.65 V does not establish emission (A).
- Electrons of 10 eV in the magnet's field (~0.3 T, A) have a ~40 µm gyroradius (D), so they follow field lines; they
  reach the rotor only along lines that connect it to the filament. A plausible reason for no delivery (A, untested).
- For tomorrow: analyse as before/after (persistent), with a sham interval of equal length; a source must move ≳ 3 ×
  10⁶ e net (≈ 1 V, Δρ ≈ 0.2) to show at ~1σ per 20 min run in the present V1-only scheme, ~10× less with drive on
  all four electrodes.
- The vent moved V* from about −6 V to about 0 (M/D). If that was the rotor discharging, it is direct evidence that
  the indicator follows charge; it is confounded with the beam change and not established.
- Use a Hann or longer window (as the author's lock-in does) and record the phase split as a second indicator.

## Verdict: DISAGREE

With the insensitivity explanation. The cancellation is real in the limit h ≪ R, but for a Ø3.5 mm, 0.5–0.75 mm thick
rotor at 0.37 mm the field solve gives dV*/dφ_q = 0.7 (0.5–1.0), confirmed in kind by the f0-versus-V_dc check; the
indicator would have shown a −10 V rotor. The claim's formula itself: correct under conditions (uniform gap, thin
rotor, V_p = 0), which do not hold here.
