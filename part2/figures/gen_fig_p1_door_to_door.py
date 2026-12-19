"""
gen_fig_p1_door_to_door.py  -  Figure P1: door-to-door cost of Nuvoco cement JBCT -> CED, rail chain vs road only.

    python part2/figures/gen_fig_p1_door_to_door.py      (after part2/p1_jbct_ced.py)
    -> results/part2/fig_p1_door_to_door.pdf / .png

(a) cost per tonne by item, base calibration: rail chain at last mile 30/40/50 km against direct road for three
    truck classes. Every truck leg uses one function C(x) = f + r x, drawn as its fixed part f and distance part r x;
    common items such as packing are left out of both;
(b) rail minus direct road (Rs/t) against rail lead, using the cement freight fit F = a + b x km (REGISTER), this
    pair's ends and its road/rail km ratio; below zero rail is cheaper. Band = last mile 30-50 km.
Data: results/part2/P1_summary.json, P1_scenarios.csv, P1_breakeven.csv.
"""
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from part2.figures.common import save  # noqa: E402

OUT = os.path.join(ROOT, "results", "part2")

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.labelsize": 9,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 7.5, "legend.frameon": False,
    "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.2, "grid.linestyle": "--", "grid.linewidth": 0.5,
})
# Okabe-Ito
BLUE, ORANGE, VERMILLION, SKY, GREEN, GRAY, BLACK = ("#0072B2", "#E69F00", "#D55E00", "#56B4E9", "#009E73",
                                                     "#9E9E9E", "#000000")
CLASSES = [("55-t trailer", "-", "o", BLUE), ("all-truck average", "--", "s", BLACK),
           ("East 250-750 km", "-.", "^", VERMILLION)]


def main():
    S = json.load(open(os.path.join(OUT, "P1_summary.json")))
    sc = pd.read_csv(os.path.join(OUT, "P1_scenarios.csv"))
    be = pd.read_csv(os.path.join(OUT, "P1_breakeven.csv"))
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.6, 3.7), gridspec_kw={"width_ratios": [1.15, 1]})

    # (a) stacked bars, base calibration
    base = sc[sc.base_calibration & (sc.variant == "R1") & (sc.delta_km == 0)]
    f, r = S["truck"]["f"], S["truck"]["r"]
    rows = []
    for d in (30, 40, 50):
        q = base[(base.d_km == d) & (base.road_class == "all-truck average")].iloc[0]
        rows.append((f"Rail, last mile {d} km",
                     [(q.F, BLUE, None), (q.H_b, ORANGE, None), (f, VERMILLION, None), (r * d, SKY, "///"),
                      (q.W_a + q.W_b, GRAY, None)]))
    for cls, *_ in CLASSES:
        q = base[(base.d_km == 40) & (base.road_class == cls)].iloc[0]
        s = q.class_scale
        rows.append((f"Road direct, {cls}", [(f * s, VERMILLION, None), (r * s * q.road_km, SKY, "///")]))
    y = np.arange(len(rows))[::-1]
    names = {BLUE: "rail freight F", ORANGE: "handling at goods shed H_b", VERMILLION: "truck fixed part f",
             SKY: "truck distance part r x km", GRAY: "waiting/demurrage W_a+W_b"}
    seen = set()
    for yi, (lab, parts) in zip(y, rows):
        left = 0.0
        for v, col, hatch in parts:
            a.barh(yi, v, left=left, color=col, edgecolor="white" if hatch is None else BLACK, lw=0.4,
                   hatch=hatch, height=0.62, label=names[col] if col not in seen else None)
            seen.add(col)
            left += v
        a.text(left + 15, yi, f"{left:,.0f}", va="center", fontsize=7)
    a.set_yticks(y)
    a.set_yticklabels([r_[0] for r_ in rows], fontsize=7.5)
    a.set_xlabel("Rs per tonne (excl. GST and common items)")
    a.set_xlim(0, 1550)
    a.set_title("(a) Cost per tonne by item", loc="left")
    a.legend(loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=2, fontsize=7)
    c6 = base[(base.d_km == 40) & (base.road_class == "6-t light truck")].C_road.iloc[0]
    y55 = y[[r_[0] for r_ in rows].index("Road direct, 55-t trailer")]
    a.text(780, y55, f"6-t light truck: {c6:,.0f}\n(off scale)", va="center", fontsize=7, color="#444444")
    a.grid(axis="y", visible=False)

    # (b) rail minus road against lead (base calibration)
    fit, k = S["fit"], S["road_over_rail"]
    L = np.linspace(100, 1000, 181)
    beb = be[be.base_calibration]
    for cls, ls, mk, col in CLASSES:
        sc_k = base[(base.road_class == cls)].class_scale.iloc[0]
        diff = {d: beb[(beb.d_km == d) & (beb.road_class == cls)].C_rail.iloc[0] - S["register"]["F"]
                + fit["a"] + fit["b"] * L - sc_k * (f + r * k * L) for d in (30, 40, 50)}
        b.plot(L, diff[40], ls=ls, color=col, lw=1.4, label=f"{cls} (x{sc_k:.2f})")
        b.fill_between(L, diff[30], diff[50], color=col, alpha=0.12, lw=0)
        Ls = beb[(beb.d_km == 40) & (beb.road_class == cls)].lead_star_R1_km.iloc[0]
        if pd.notna(Ls) and 100 <= Ls <= 1000:
            b.plot([Ls], [0], marker=mk, color=col, ms=5, zorder=5)
            off = (6, 8) if cls == "all-truck average" else (-40, -14)
            b.annotate(f"{Ls:.0f} km", (Ls, 0), xytext=off, textcoords="offset points", fontsize=7, color=col)
    b.axhline(0, color=GRAY, lw=0.8)
    b.axvline(S["register"]["rail_km"], color=GREEN, lw=1.0, ls=":")
    b.text(S["register"]["rail_km"] + 10, b.get_ylim()[0] * 0.72, f"JBCT-CED\n{S['register']['rail_km']:.0f} km",
           fontsize=7, color=GREEN, ha="left", va="center")
    b.text(990, b.get_ylim()[0] * 0.92, "below 0: rail cheaper", ha="right", fontsize=7, color="#444444")
    b.set_xlabel("rail lead (km)")
    b.set_ylabel("rail minus direct road (Rs/t)")
    b.set_title("(b) Break-even lead", loc="left")
    b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=1, fontsize=7,
             title="road truck (cost x reference truck)", title_fontsize=7)
    fig.tight_layout(w_pad=1.5)
    save(fig, OUT, "fig_p1_door_to_door")
    print("wrote results/part2/fig_p1_door_to_door.pdf/.png")


if __name__ == "__main__":
    main()
