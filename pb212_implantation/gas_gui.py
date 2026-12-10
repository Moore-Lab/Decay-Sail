"""Live monitor (and optional setpoint control) for the Baratron and MKS 1179C MFC.

Opens the same FPGA bitfile as crio_gas.py and polls it: big numeric readouts plus
strip charts of pressure and flow (with the setpoint). Hardware and scaling: crio_gas.py.

Pressure is shown in mbar (and Torr), with the target band shaded. Flow and setpoint are in
true sccm of --gas (default Ar), converted from the Ne-calibrated MFC by the MKS gas
correction factors in crio_gas.py; the CSV flow_sccm column uses the same units.

Setpoint: type sccm and press Apply; "Close valve" writes 0 V. The setpoint is clamped to
0..full scale (100 sccm Ne = about 95 sccm Ar). On start the GUI only reads (it shows the AO0 value already on the FPGA and
does not write it). On window close it writes AO0 = 0 V, which also stops any flow that a
crio_gas.py run in another window commanded.

    python gas_gui.py                        # 2 Hz, 10 min of history
    python gas_gui.py --csv gas_log.csv      # also log every reading
"""
import argparse
import csv
import time
import tkinter as tk
from collections import deque
from tkinter import ttk

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from nifpga import Session

from crio_gas import (BARATRON_FS_TORR, BARATRON_FS_V, DEFAULT_BITFILE, DEFAULT_RESOURCE,
                      GCF, MFC_FS_SCCM, MFC_FS_V, TORR_TO_MBAR, gas_factor)


class GasGui:
    def __init__(self, root, session, args):
        self.root, self.args = root, args
        self.ai_p = session.registers[args.ai_p]
        self.ai_f = session.registers[args.ai_flow]
        self.ao = session.registers[args.ao_set]
        self.set_v = float(self.ao.read())
        self.k = gas_factor(args.gas)               # true sccm per indicated sccm
        self.fs_true = MFC_FS_SCCM * self.k         # full scale in true sccm of args.gas
        self.flow_zero_v = 0.0                      # MFC output offset, set by "Zero flow"
        self.last_nonzero_t = 0.0 if self.set_v == 0.0 else time.time()
        self.recent_vf = deque(maxlen=max(1, int(5.0 / args.interval)))  # last ~5 s raw flow V
        self.t0 = time.time()
        n = int(args.history / args.interval) + 1
        self.t, self.p, self.f, self.s = (deque(maxlen=n) for _ in range(4))
        self.writer = self.csvfile = None
        if args.csv:
            self.csvfile = open(args.csv, "a", newline="")
            self.writer = csv.writer(self.csvfile)
            if self.csvfile.tell() == 0:
                self.writer.writerow(["unix_time", "baratron_V", "pressure_Torr",
                                      "flow_V", "flow_sccm", "setpoint_V", "flow_zero_V"])
        # flow_V is raw; flow_sccm is true sccm of --gas after subtracting flow_zero_V
        self._build()
        self._poll()

    def _build(self):
        root = self.root
        g = self.args.gas
        root.title(f"pb212 gas: Baratron + MFC   (flow shown as true sccm {g}, "
                   f"Ne-calibrated MFC x {self.k:.3f})")
        top = ttk.Frame(root, padding=8)
        top.pack(fill="x")
        big = ("Segoe UI", 22, "bold")
        self.p_lbl = ttk.Label(top, text="P  --", font=big, width=30)
        self.p_lbl.grid(row=0, column=0, sticky="w")
        self.f_lbl = ttk.Label(top, text="flow  --", font=big, width=22)
        self.f_lbl.grid(row=0, column=1, sticky="w")
        self.pt_lbl = ttk.Label(top, text="", font=("Segoe UI", 14))
        self.pt_lbl.grid(row=2, column=0, sticky="w")
        self.s_lbl = ttk.Label(top, text="", font=("Segoe UI", 12))
        self.s_lbl.grid(row=1, column=1, sticky="w")
        self.status = ttk.Label(top, text="", font=("Segoe UI", 10), foreground="gray")
        self.status.grid(row=1, column=0, sticky="w")

        ctl = ttk.Frame(root, padding=(8, 0))
        ctl.pack(fill="x")
        ttk.Label(ctl, text=f"Setpoint (true sccm {g}, max {self.fs_true:.1f}):").pack(side="left")
        self.entry = ttk.Entry(ctl, width=8)
        self.entry.insert(0, "0")
        self.entry.pack(side="left", padx=4)
        self.entry.bind("<Return>", lambda e: self.apply())
        ttk.Button(ctl, text="Apply", command=self.apply).pack(side="left", padx=4)
        ttk.Button(ctl, text="Close valve (0)", command=self.zero).pack(side="left", padx=12)
        ttk.Button(ctl, text="Zero flow", command=self.zero_flow).pack(side="left", padx=4)
        self.logp = tk.BooleanVar(value=False)
        ttk.Checkbutton(ctl, text="log pressure axis", variable=self.logp).pack(side="left", padx=12)

        fig = Figure(figsize=(9, 6), tight_layout=True)
        self.ax_p = fig.add_subplot(211)
        self.ax_f = fig.add_subplot(212, sharex=self.ax_p)
        self.ax_p.set_ylabel("Baratron (mbar)")
        self.ax_f.set_ylabel(f"Flow (true sccm {g})")
        self.ax_f.set_xlabel("time (s)")
        (self.lp,) = self.ax_p.plot([], [], color="C0")
        self.ax_p.axhline(BARATRON_FS_TORR * TORR_TO_MBAR, color="gray", ls=":", lw=1)
        lo, hi = self.args.target_mbar
        self.ax_p.axhspan(lo, hi, color="C2", alpha=0.15, label=f"target {lo:g}-{hi:g} mbar")
        self.ax_p.legend(loc="upper right", fontsize=8)
        (self.lf,) = self.ax_f.plot([], [], color="C1", label="measured")
        (self.ls,) = self.ax_f.plot([], [], color="k", ls="--", lw=1, label="setpoint")
        self.ax_f.legend(loc="upper left", fontsize=8)
        for ax in (self.ax_p, self.ax_f):
            ax.grid(alpha=0.3)
        self.canvas = FigureCanvasTkAgg(fig, master=root)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def _write(self, volts):
        self.ao.write(volts)
        self.set_v = volts

    def apply(self):
        try:
            sccm = float(self.entry.get())
        except ValueError:
            self.status.config(text="setpoint: not a number", foreground="red")
            return
        clamped = min(max(sccm, 0.0), self.fs_true)
        self._write(clamped / self.fs_true * MFC_FS_V)
        msg = f"setpoint {clamped:g} sccm applied"
        if clamped != sccm:
            msg += f" (clamped from {sccm:g})"
        self.status.config(text=msg, foreground="black")

    def zero(self):
        self._write(0.0)
        self.entry.delete(0, "end")
        self.entry.insert(0, "0")
        self.status.config(text="valve closed (setpoint 0 V)", foreground="black")

    def zero_flow(self):
        """Take the mean raw flow voltage of the last ~5 s as the MFC zero offset.
        Only allowed with the setpoint at 0 V and a full 5 s of readings since then."""
        if self.set_v != 0.0:
            self.status.config(text="Zero flow: close the valve (setpoint 0) first", foreground="red")
            return
        if len(self.recent_vf) < self.recent_vf.maxlen:
            self.status.config(text="Zero flow: wait ~20 s after closing the valve, then retry",
                               foreground="red")
            return
        vals = list(self.recent_vf)
        self.flow_zero_v = sum(vals) / len(vals)
        spread = max(vals) - min(vals)
        self.status.config(text=f"flow zero = {self.flow_zero_v * 1000:.1f} mV "
                                f"({self.flow_zero_v / MFC_FS_V * self.fs_true:.2f} sccm; "
                                f"p-p {spread * 1000:.1f} mV over {len(vals)} readings)",
                           foreground="black")

    def _poll(self):
        t = time.time()
        try:
            vp = vf = 0.0
            for _ in range(self.args.navg):
                vp += float(self.ai_p.read())
                vf += float(self.ai_f.read())
            vp /= self.args.navg
            vf /= self.args.navg
            self.set_v = float(self.ao.read())   # show what the FPGA actually holds
        except Exception as e:  # keep the window alive; show the error
            self.status.config(text=f"read error: {e}", foreground="red")
            self.root.after(int(self.args.interval * 1000), self._poll)
            return
        # recent_vf only holds readings taken at setpoint 0, starting 15 s after the last
        # nonzero setpoint (the flow output undershoots for ~10 s after the valve closes)
        if self.set_v != 0.0:
            self.last_nonzero_t = t
            self.recent_vf.clear()
        elif t - self.last_nonzero_t > 15.0:
            self.recent_vf.append(vf)
        torr = vp / BARATRON_FS_V * BARATRON_FS_TORR
        mbar = torr * TORR_TO_MBAR
        sccm = (vf - self.flow_zero_v) / MFC_FS_V * self.fs_true
        set_sccm = self.set_v / MFC_FS_V * self.fs_true
        over = vp >= BARATRON_FS_V
        lo, hi = self.args.target_mbar
        color = "red" if over else ("green" if lo <= mbar <= hi else "black")
        self.p_lbl.config(text=f"P  {mbar:8.3f} mbar" + ("  OVER" if over else ""), foreground=color)
        self.pt_lbl.config(text=f"= {torr:.3f} Torr   (Baratron {vp:.4f} V)")
        self.f_lbl.config(text=f"flow  {sccm:7.2f} sccm")
        self.s_lbl.config(text=f"setpoint on FPGA: {set_sccm:.2f} sccm {self.args.gas} ({self.set_v:.3f} V)"
                               + ("" if self.flow_zero_v else "   flow not zeroed"))
        if self.writer:
            self.writer.writerow([f"{t:.3f}", f"{vp:.5f}", f"{torr:.6g}",
                                  f"{vf:.5f}", f"{sccm:.5g}", f"{self.set_v:.4f}",
                                  f"{self.flow_zero_v:.5f}"])
            self.csvfile.flush()

        self.t.append(t - self.t0)
        self.p.append(max(mbar, 1e-3) if self.logp.get() else mbar)
        self.f.append(sccm)
        self.s.append(set_sccm)
        self.lp.set_data(self.t, self.p)
        self.lf.set_data(self.t, self.f)
        self.ls.set_data(self.t, self.s)
        want = "log" if self.logp.get() else "linear"
        if self.ax_p.get_yscale() != want:
            self.ax_p.set_yscale(want)
        # y limits from the data only (relim would also take in the target band and the
        # full-scale line); a minimum span keeps a flat trace from zooming into the noise
        self.ax_p.set_xlim(self.t[0], max(self.t[-1], self.t[0] + 1))
        self._fit_y(self.ax_p, self.p, min_span=0.005, log=want == "log")
        self._fit_y(self.ax_f, list(self.f) + list(self.s), min_span=0.5)
        self.canvas.draw_idle()
        self.root.after(max(1, int((self.args.interval - (time.time() - t)) * 1000)), self._poll)

    @staticmethod
    def _fit_y(ax, vals, min_span, log=False):
        lo, hi = min(vals), max(vals)
        if log:
            ax.set_ylim(lo / 1.2, hi * 1.2)
            return
        mid, span = (lo + hi) / 2, max(hi - lo, min_span)
        ax.set_ylim(mid - 0.55 * span, mid + 0.55 * span)

    def close(self):
        try:
            self.ao.write(0.0)
        finally:
            if self.csvfile:
                self.csvfile.close()
            self.root.destroy()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bitfile", default=str(DEFAULT_BITFILE))
    p.add_argument("--resource", default=DEFAULT_RESOURCE)
    p.add_argument("--interval", type=float, default=0.5, help="seconds between readings")
    p.add_argument("--history", type=float, default=600, help="seconds shown on the plots")
    p.add_argument("--navg", type=int, default=10, help="register reads averaged per reading")
    p.add_argument("--csv", help="append every reading to this CSV file")
    p.add_argument("--gas", choices=sorted(GCF), default="Ar",
                   help="gas actually flowing; flow and setpoint shown in true sccm of it")
    p.add_argument("--target-mbar", type=float, nargs=2, default=(10.0, 20.0),
                   help="pressure band shaded on the plot (Wang sec. 3.6: 10-20 mbar)")
    p.add_argument("--ai-p", default="Mod1/AI0")
    p.add_argument("--ai-flow", default="Mod1/AI1")
    p.add_argument("--ao-set", default="Mod3/AO0")
    args = p.parse_args()

    with Session(bitfile=args.bitfile, resource=args.resource) as s:
        root = tk.Tk()
        gui = GasGui(root, s, args)
        root.protocol("WM_DELETE_WINDOW", gui.close)
        try:
            root.mainloop()
        finally:
            s.registers[args.ao_set].write(0.0)


if __name__ == "__main__":
    main()
