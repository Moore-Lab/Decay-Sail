# Charge sources in the chamber: UV LED and filament wiring

Established 2026-12-22 (Molly, in the lab, with Claude). Labels: M measured, D derived, A assumed.
LED part data and the physics: `analysis/charge_state_20261203/HANDOFF.md`, "Sources and drivers".

## UV LED (Epigap EOLD-255-012, 255 nm)

- **Polarity: the BNC centre is the anode.** Driven 0 → +7 V (4 Hz square), the LED flashed visibly (M, Molly by eye,
  2026-12-22 ~14:20 EST). Not checked with a meter: the BNC to feedthrough-pin continuity test was not done (cable could not be disconnected).
- **Chamber feedthrough (circular connector):** pin **C = anode**, pin **P = cathode** (Molly's "Connections to chamber"
  diagram, Notion). Filament on **N, L**; electrodes on **J, T, S, E**.
- **Board ("Discharging_board", Fusion):** the LED (LED_1) and the filament (U\$1, Pella 1403) sit on one small PCB, on
  separate pads. The LED nets A and C run to the two left-edge wire pads (A upper, C lower). Neither net connects to the
  copper pour, so the LED circuit floats: no continuity from the BNC shield to the chamber (M, 12-22).
- **Series resistor 120 Ω** in the line (Molly, 12-22); not on the PCB.
- **Drive (AFG-2225, Load = High Z):** square, Low **0 V**, High **+7 V** (7 Vpp, offset +3.5 V), so I ≈ (7 − 5.8)/170 Ω
  ≈ 7 mA (D). Max High +9 V (~19 mA; 20 mA DC rating). Never set a negative level (reverse bias). No 4 Hz trace of the LED in the
  LES (12-22, < ~0.05 % of SUM; M), as expected: the LES has a notch filter for the blue imaging beam and the LED does not
  face the LES (Molly, 12-22). So LED on/off times cannot be taken from the LES; log them by hand.
- **Wrong setting to avoid:** 7 Vpp with 0 V offset swings −3.5 to +3.5 V. The LED never turns on and is
  reverse-biased by 3.5 V each half cycle.

## Filament (Pella 1403)

- On feedthrough pins N and L, on the same board as the LED.
- Supply: **R&S NGE102** (2-channel; Molly, 2026-12-22), USB-TMC on worker2 at /dev/usbtmc2. The UV LED's AFG-2225 is on worker2
  /dev/ttyACM1; a GW Instek PPX-1005 is also connected (/dev/ttyACM0), not used for the filament.
- 2026-12-22: run at 2.1 V with a 2.5 A limit; supply showed "current too large"; Molly: **needs replacing**. The
  12-03 plan's limit was 0.41 A (from a photo of the old setup); start a new filament at 0.5 V / 0.2 A after measuring
  its cold resistance.
