# Pb-212 gas line log

Dated record of what was run on the gas line (Baratron, MKS 1179C MFC, cRIO-9066).
New entries at the top, newest first. Dates UTC unless noted. Label claims as measured (M),
derived (D) or assumed (A).

## Entries

### 2026-12-07 (UTC) — Pb-212 gas line: first cRIO readout and MKS 1179C flow test at 100 sccm Ne; live GUI (lab PC, operator's go)

- Ran (lab Windows PC, branch `pb212-gas-control`, `pb212_implantation/crio_gas.py`): first attempt by hostname failed (RpcConnectionError; `NI-cRIO-9066-01c7bdc7` now resolves to stale campus IP 10.66.189.247, no reply); cRIO is on the PC's direct Ethernet at 169.254.0.1 (NI MAC 00-80-2F-17-2A-0F), now the default resource. Baseline `crio_gas.py --resource rio://169.254.0.1/RIO0 -n 3` 20:09:07-20:09:11 (GPS 1480709365-369). Run 1 `--setpoint-sccm 100 -n 30` 20:10:26-20:10:57 (GPS 1480709444-475); read-only check 20:11:04 (GPS 1480709482). Regulator turned up, run 2 same command 20:14:34-20:15:10 (GPS 1480709692-728). Setpoint returned to 0 V after each. GPS from the PC clock (cymac1 not involved).
- Saw (M, MFC flow-out scaled 0-5 V = 0-100 sccm Ne): at setpoint 0, flow 0.90-0.96 sccm (within the < 1 % FS closed-valve spec or an output offset). Run 1: 95.0 sccm peak at 2 s, then decayed to 10.7 sccm at 29 s, halving times 11, 8, 7 s. Run 2: 99.9 sccm within 1 s, then 99.34-100.14 sccm for 29 s. Regulator delivery gauge needle on zero for both runs, so delivery pressure is below gauge resolution and not measured; the run-1 decay is consistent with a supply limit (A, not tested otherwise). Low delivery pressure kept on purpose so the downstream source cannot be over-pressurised (operator's choice). Baratron (AI0) 10.40 V throughout = over range (> 100 Torr FS), chamber not pumped (pump off), as expected.
- Added `pb212_implantation/gas_gui.py` (live readouts + strip charts + clamped setpoint, writes 0 V on close); starts and polls at 2 Hz, Apply/close not yet exercised on hardware. Commit 99373bb.
- Data: lab PC scratch CSVs `mfc_max_test.csv`, `mfc_max_test2.csv` (not archived).
