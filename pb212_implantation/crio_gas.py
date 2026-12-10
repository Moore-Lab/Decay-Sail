"""Baratron pressure readout and MKS 1179C flow control through the cRIO-9066 FPGA.

Hardware (wired 2026-12-04):
  NI 9209 (Slot 2, "Mod1"), differential, COM tied to the +/-15 V supply 0 V
    ch0 = AI0(+)/AI8(-): MKS Baratron, 0-10 V = 0-100 Torr
    ch1 = AI1(+)/AI9(-): MFC flow output (MFC pin 2 / pin 7), 0-5 V = 0-100 sccm Ne
  NI 9263 (Slot 3): AO0 -> MFC pin 6 (setpoint), COM -> MFC pin 8
  MFC: MKS 1179C00212CR1AV, 100 sccm Ne full scale, normally closed, pin 1 unconnected

FPGA bitfile (LabVIEW, "Baratron MFC (FPGA).vi"): one loop with indicators
Mod1/AI0..AI3 (calibrated volts, FXP), controls Mod3/AO0..AO3 (volts, default 0) and a
"stop" button (left False). Spares: AI2/AI3 (pairs AI2/AI10, AI3/AI11), AO1..AO3.

Safety: the setpoint is clamped to 0..--max-sccm (default 100 sccm = 5.0 V) and the MFC
setpoint is written to 0 V on every exit, including Ctrl-C and errors. Without
--setpoint-sccm the script only reads, and writes AO0 = 0.

Examples:
    python crio_gas.py -n 5                                   # read only
    python crio_gas.py --setpoint-sccm 10 -n 60 --csv run.csv
"""
import argparse
import csv
import sys
import time
from pathlib import Path

from nifpga import Session

# LabVIEW project: labview/pb212_gas.lvproj. Recompiling makes a new hashed name; update this.
DEFAULT_BITFILE = (Path(__file__).parent / "labview" / "FPGA Bitfiles"
                   / "ni9209-crio-9066_FPGATarget_BaratronMFC(FPGA_ek4KTxH+wYc.lvbitx")

# Direct Ethernet link to the PC. The hostname NI-cRIO-9066-01c7bdc7 resolved to a stale
# campus address on 2026-12-07, so address it by IP.
DEFAULT_RESOURCE = "rio://169.254.0.1/RIO0"

BARATRON_FS_TORR = 100.0   # V = 10 V at full scale
BARATRON_FS_V = 10.0
MFC_FS_SCCM = 100.0        # Ne; V = 5 V at full scale
MFC_FS_V = 5.0
TORR_TO_MBAR = 1.33322

# MKS gas correction factors relative to N2 (from memory of the MKS table; check the
# manual). The MFC is calibrated for Ne, so true flow of gas g = indicated * GCF[g] / GCF["Ne"].
GCF = {"N2": 1.00, "Ar": 1.39, "Ne": 1.46}
MFC_CAL_GAS = "Ne"


def gas_factor(gas):
    """True sccm of `gas` per indicated (Ne-calibrated) sccm."""
    return GCF[gas] / GCF[MFC_CAL_GAS]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bitfile", default=str(DEFAULT_BITFILE), help="compiled .lvbitx")
    p.add_argument("--resource", default=DEFAULT_RESOURCE)
    p.add_argument("--setpoint-sccm", type=float, default=None,
                   help="MFC setpoint in sccm Ne (omit for read-only, AO0 held at 0 V)")
    p.add_argument("--max-sccm", type=float, default=MFC_FS_SCCM, help="software ceiling on the setpoint")
    p.add_argument("--navg", type=int, default=10, help="register reads averaged per reading")
    p.add_argument("--interval", type=float, default=1.0, help="seconds between readings")
    p.add_argument("-n", type=int, default=0, help="number of readings (0 = until Ctrl-C)")
    p.add_argument("--csv", help="append readings to this CSV file")
    p.add_argument("--ai-p", default="Mod1/AI0", help="FPGA indicator for the Baratron")
    p.add_argument("--ai-flow", default="Mod1/AI1", help="FPGA indicator for the MFC flow output")
    p.add_argument("--ao-set", default="Mod3/AO0", help="FPGA control for the MFC setpoint")
    args = p.parse_args()

    set_v = 0.0
    if args.setpoint_sccm is not None:
        ceiling = min(args.max_sccm, MFC_FS_SCCM)
        sccm = min(max(args.setpoint_sccm, 0.0), ceiling)
        if sccm != args.setpoint_sccm:
            print(f"setpoint clamped from {args.setpoint_sccm} to {sccm} sccm", file=sys.stderr)
        set_v = sccm / MFC_FS_SCCM * MFC_FS_V

    writer = f = None
    if args.csv:
        f = open(args.csv, "a", newline="")
        writer = csv.writer(f)
        if f.tell() == 0:
            writer.writerow(["unix_time", "baratron_V", "pressure_Torr", "flow_V", "flow_sccm", "setpoint_V"])

    with Session(bitfile=args.bitfile, resource=args.resource) as s:
        ai_p, ai_f, ao = s.registers[args.ai_p], s.registers[args.ai_flow], s.registers[args.ao_set]
        try:
            ao.write(set_v)
            print(f"setpoint {set_v:.3f} V = {set_v / MFC_FS_V * MFC_FS_SCCM:.2f} sccm")
            count = 0
            while args.n == 0 or count < args.n:
                t = time.time()
                vp = vf = 0.0
                for _ in range(args.navg):
                    vp += float(ai_p.read())
                    vf += float(ai_f.read())
                vp /= args.navg
                vf /= args.navg
                torr = vp / BARATRON_FS_V * BARATRON_FS_TORR
                sccm = vf / MFC_FS_V * MFC_FS_SCCM
                print(f"{t:.3f}  P {vp:8.4f} V {torr:9.4g} Torr   flow {vf:7.4f} V {sccm:7.3f} sccm")
                if writer:
                    writer.writerow([f"{t:.3f}", f"{vp:.5f}", f"{torr:.6g}", f"{vf:.5f}", f"{sccm:.5g}", f"{set_v:.4f}"])
                    f.flush()
                count += 1
                time.sleep(max(0.0, args.interval - (time.time() - t)))
        except KeyboardInterrupt:
            pass
        finally:
            ao.write(0.0)
            print("setpoint returned to 0 V")
    if f:
        f.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
