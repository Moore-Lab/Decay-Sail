"""Plot a rate-of-rise (leak) test from a gas_gui.py CSV log: pressure and leak rate vs time.

The closure time is found automatically as the last point before the pressure leaves the
pre-closure baseline (5 sigma), searching after --after. The leak rate is the slope of a
linear fit in a sliding window (--window s), shown in ubar/s and, with --volume, as a gas
load in mbar L/s.

    python plot_leak.py data/2026-12-08/overnight_pumpout_gui_log.csv \
        --after "2026-12-08 13:20" --out data/2026-12-08/leak_rate.png
"""
import argparse
import datetime as dt

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

TORR_TO_MBAR = 1.33322


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("csv")
    p.add_argument("--after", required=True, help='UTC time before the valve closed, "YYYY-MM-DD HH:MM"')
    p.add_argument("--until", help="UTC end of the test (default: end of log)")
    p.add_argument("--window", type=float, default=60.0, help="sliding-fit window for the rate, s")
    p.add_argument("--volume", type=float, help="chamber + line volume, L (adds gas-load axis)")
    p.add_argument("--title", default="Rate of rise")
    p.add_argument("--out", required=True)
    args = p.parse_args()

    utc = lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp()
    d = np.genfromtxt(args.csv, delimiter=",", names=True)
    t, P = d["unix_time"], d["pressure_Torr"] * TORR_TO_MBAR
    t_a = utc(args.after)
    t_b = utc(args.until) if args.until else t[-1]

    pre = (t > t_a - 300) & (t < t_a)
    if pre.sum() < 20:
        pre = (t >= t_a) & (t < t_a + 120)
    base, sd = P[pre].mean(), P[pre].std()
    above = np.where((t > t_a) & (t <= t_b) & (P > base + 5 * sd))[0]
    t0 = t[above[0] - 1]
    m = (t >= t0) & (t <= t_b)
    x, y = t[m] - t0, P[m]

    # sliding linear fit
    half = args.window / 2
    centres = np.arange(half, x.max() - half, 10.0)
    rate = np.array([np.polyfit(x[(x >= c - half) & (x < c + half)],
                                y[(x >= c - half) & (x < c + half)], 1)[0] for c in centres])
    slope, icpt = np.polyfit(x, y, 1)

    t0s = dt.datetime.fromtimestamp(t0, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    fig, ax = plt.subplots(2, 1, figsize=(8, 6.5), sharex=True)
    ax[0].plot(x / 60, y, ".", ms=2, label="Baratron, 2 Hz")
    ax[0].plot(x / 60, slope * x + icpt, lw=1, label=f"linear fit, {slope * 1e3:.3f} µbar/s")
    ax[0].set_ylabel("Pressure (mbar)")
    ax[0].legend(fontsize=8)
    ax[0].set_title(f"{args.title}: valve closed {t0s} UTC", fontsize=10)
    ax[0].grid(alpha=0.3)

    ax[1].plot(centres / 60, rate * 1e3, "o-", ms=3, color="C1")
    ax[1].axhline(slope * 1e3, color="gray", ls="--", lw=1, label="whole-run linear fit")
    ax[1].set_ylabel(f"Rise rate (µbar/s)\n{args.window:.0f} s sliding fit")
    ax[1].set_xlabel("Time since valve closed (min)")
    ax[1].set_ylim(0, None)
    ax[1].grid(alpha=0.3)
    ax[1].legend(fontsize=8)
    if args.volume:
        sec = ax[1].secondary_yaxis("right", functions=(lambda r: r * 1e-3 * args.volume,
                                                        lambda q: q / args.volume * 1e3))
        sec.set_ylabel(f"Gas load (mbar·L/s), V = {args.volume:g} L")
    fig.tight_layout()
    fig.savefig(args.out, dpi=130)

    print(f"closed {t0s} UTC; run {x.max():.0f} s; base {base:.4f} mbar (sd {sd * 1e3:.2f} µbar)")
    print(f"P {y[0]:.4f} -> {y[-20:].mean():.4f} mbar; linear rate {slope * 1e3:.3f} µbar/s")
    print(f"sliding rate first {rate[:3].mean() * 1e3:.3f}, last {rate[-3:].mean() * 1e3:.3f} µbar/s")
    print(f"saved {args.out}")


if __name__ == "__main__":
    main()
