"""Live monitor (and optional setpoint control) for the Baratron and MKS 1179C MFC.

Opens the same FPGA bitfile as crio_gas.py and polls it: big numeric readouts plus
strip charts of pressure and flow (with the setpoint). Hardware and scaling: crio_gas.py.

Setpoint: type sccm and press Apply; "Close valve" writes 0 V. The setpoint is clamped to
0..100 sccm. On start the GUI only reads (it shows the AO0 value already on the FPGA and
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
                      MFC_FS_SCCM, MFC_FS_V)


class GasGui:
    def __init__(self, root, session, args):
        self.root, self.args = root, args
        self.ai_p = session.registers[args.ai_p]
        self.ai_f = session.registers[args.ai_flow]
        self.ao = session.registers[args.ao_set]
        self.set_v = float(self.ao.read())
        self.t0 = time.time()
        n = int(args.history / args.interval) + 1
        self.t, self.p, self.f, self.s = (deque(maxlen=n) for _ in range(4))
        self.writer = self.csvfile = None
        if args.csv:
            self.csvfile = open(args.csv, "a", newline="")
            self.writer = csv.writer(self.csvfile)
            if self.csvfile.tell() == 0:
                self.writer.writerow(["unix_time", "baratron_V", "pressure_Torr",
                                      "flow_V", "flow_sccm", "setpoint_V"])
        self._build()
        self._poll()

    def _build(self):
        root = self.root
        root.title("pb212 gas: Baratron + MFC")
        top = ttk.Frame(root, padding=8)
        top.pack(fill="x")
        big = ("Segoe UI", 22, "bold")
        self.p_lbl = ttk.Label(top, text="P  --", font=big, width=22)
        self.p_lbl.grid(row=0, column=0, sticky="w")
        self.f_lbl = ttk.Label(top, text="flow  --", font=big, width=22)
        self.f_lbl.grid(row=0, column=1, sticky="w")
        self.s_lbl = ttk.Label(top, text="", font=("Segoe UI", 12))
        self.s_lbl.grid(row=1, column=1, sticky="w")
        self.status = ttk.Label(top, text="", font=("Segoe UI", 10), foreground="gray")
        self.status.grid(row=1, column=0, sticky="w")

        ctl = ttk.Frame(root, padding=(8, 0))
        ctl.pack(fill="x")
        ttk.Label(ctl, text="Setpoint (sccm Ne):").pack(side="left")
        self.entry = ttk.Entry(ctl, width=8)
        self.entry.insert(0, "0")
        self.entry.pack(side="left", padx=4)
        self.entry.bind("<Return>", lambda e: self.apply())
        ttk.Button(ctl, text="Apply", command=self.apply).pack(side="left", padx=4)
        ttk.Button(ctl, text="Close valve (0)", command=self.zero).pack(side="left", padx=12)

        fig = Figure(figsize=(9, 6), tight_layout=True)
        self.ax_p = fig.add_subplot(211)
        self.ax_f = fig.add_subplot(212, sharex=self.ax_p)
        self.ax_p.set_ylabel("Baratron (Torr)")
        self.ax_f.set_ylabel("Flow (sccm Ne)")
        self.ax_f.set_xlabel("time (s)")
        (self.lp,) = self.ax_p.plot([], [], color="C0")
        self.ax_p.axhline(BARATRON_FS_TORR, color="gray", ls=":", lw=1)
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
        clamped = min(max(sccm, 0.0), MFC_FS_SCCM)
        self._write(clamped / MFC_FS_SCCM * MFC_FS_V)
        msg = f"setpoint {clamped:g} sccm applied"
        if clamped != sccm:
            msg += f" (clamped from {sccm:g})"
        self.status.config(text=msg, foreground="black")

    def zero(self):
        self._write(0.0)
        self.entry.delete(0, "end")
        self.entry.insert(0, "0")
        self.status.config(text="valve closed (setpoint 0 V)", foreground="black")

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
        torr = vp / BARATRON_FS_V * BARATRON_FS_TORR
        sccm = vf / MFC_FS_V * MFC_FS_SCCM
        set_sccm = self.set_v / MFC_FS_V * MFC_FS_SCCM
        over = vp >= BARATRON_FS_V
        self.p_lbl.config(text=f"P  {torr:7.3f} Torr" + ("  OVER" if over else ""),
                          foreground="red" if over else "black")
        self.f_lbl.config(text=f"flow  {sccm:7.2f} sccm")
        self.s_lbl.config(text=f"setpoint on FPGA: {set_sccm:.2f} sccm ({self.set_v:.3f} V)")
        if self.writer:
            self.writer.writerow([f"{t:.3f}", f"{vp:.5f}", f"{torr:.6g}",
                                  f"{vf:.5f}", f"{sccm:.5g}", f"{self.set_v:.4f}"])
            self.csvfile.flush()

        self.t.append(t - self.t0)
        self.p.append(torr)
        self.f.append(sccm)
        self.s.append(set_sccm)
        self.lp.set_data(self.t, self.p)
        self.lf.set_data(self.t, self.f)
        self.ls.set_data(self.t, self.s)
        for ax in (self.ax_p, self.ax_f):
            ax.relim()
            ax.autoscale_view()
        self.canvas.draw_idle()
        self.root.after(max(1, int((self.args.interval - (time.time() - t)) * 1000)), self._poll)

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
