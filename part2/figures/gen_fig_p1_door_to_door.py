"""
gen_fig_p1_door_to_door.py  -  Figure P1: door-to-door cost of Nuvoco cement JBCT -> CED, rail chain vs road only.

    python part2/figures/gen_fig_p1_door_to_door.py      (after part2/p1_jbct_ced.py)
    -> results/part2/fig_p1_door_to_door.pdf / .png

(a) cost per tonne by item: rail chain at last mile 30/40/50 km against direct road for three truck classes
    (base inputs; common items such as packing are left out of both);
(b) rail minus direct road (Rs/t) against rail lead, using the cement freight fit F = a + b x km (REGISTER) and
    this pair's ends and road/rail km ratio; below zero rail is cheaper. Band = last mile 30-50 km.
Data: results/part2/P1_summary.json, P1_scenarios.csv, P1_breakeven.csv.
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
CLASSES = [("55-t trailer", "-", "o"), ("all-truck average", "--", "s"), ("East 250-750 km", "-.", "^")]


def main():
    S = json.load(open(os.path.join(OUT, "P1_summary.json")))
    sc = pd.read_csv(os.path.join(OUT, "P1_scenarios.csv"))
    be = pd.read_csv(os.path.join(OUT, "P1_breakeven.csv"))
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.6, 3.6), gridspec_kw={"width_ratios": [1.15, 1]})

    # (a) stacked bars
    base = sc[(sc.lm_slope == "CostData median") & (sc.variant == "R1") & (sc.delta_km == 0)]
    rows = []
    for d in (30, 40, 50):
        r = base[(base.d_km == d) & (base.road_class == "all-truck average")].iloc[0]
        rows.append((f"Rail, last mile {d} km", [r.F, r.H_b, r.T2, r.W_a + r.W_b], None))
    for cls, _, _ in CLASSES:
        r = base[(base.d_km == 40) & (base.road_class == cls)].iloc[0]
        rows.append((f"Road direct, {cls}", None, r.C_road))
    segs = [("rail freight F", BLUE, ""), ("handling at goods shed H_b", ORANGE, ""),
            ("last-mile truck T2", VERMILLION, ""), ("waiting/demurrage W_a+W_b", GRAY, "")]
    y = np.arange(len(rows))[::-1]
    for yi, (lab, parts, road) in zip(y, rows):
        if parts is not None:
            left = 0.0
            for (name, col, _), v in zip(segs, parts):
                a.barh(yi, v, left=left, color=col, edgecolor="white", lw=0.5, height=0.62,
                       label=name if yi == y[0] else None)
                left += v
            a.text(left + 15, yi, f"{left:,.0f}", va="center", fontsize=7)
        else:
            a.barh(yi, road, color=SKY, edgecolor=BLACK, lw=0.4, hatch="///", height=0.62,
                   label="road truck, plant to customer" if lab.endswith("trailer") else None)
            a.text(road + 15, yi, f"{road:,.0f}", va="center", fontsize=7)
    a.set_yticks(y)
    a.set_yticklabels([r[0] for r in rows], fontsize=7.5)
    a.set_xlabel("Rs per tonne (excl. GST and common items)")
    a.set_xlim(0, 1550)
    a.set_title("(a) Cost per tonne by item", loc="left")
    a.legend(loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=2, fontsize=7)
    six = S["verdict_by_class_d40"].get("6-t light truck")
    if six is not None:
        c6 = base[(base.d_km == 40) & (base.road_class == "6-t light truck")].C_road.iloc[0]
        y55 = y[[r[0] for r in rows].index("Road direct, 55-t trailer")]
        a.text(780, y55, f"6-t light truck: {c6:,.0f}\n(off scale)", va="center", fontsize=7, color="#444444")
    a.grid(axis="y", visible=False)

    # (b) rail minus road against lead
    fit, k = S["fit"], S["road_over_rail"]
    L = np.linspace(100, 1000, 181)
    ends = {d: be[(be.d_km == d) & (be.road_class == "all-truck average")].iloc[0].C_rail - S["register"]["F"]
            for d in (30, 40, 50)}
    rates = be[be.d_km == 40].set_index("road_class").road_rs_tkm
    for cls, ls, mk in CLASSES:
        r = rates[cls]
        diff = {d: ends[d] + fit["a"] + fit["b"] * L - r * k * L for d in (30, 40, 50)}
        line, = b.plot(L, diff[40], ls=ls, color=BLACK if cls == "all-truck average" else BLUE if
                       cls == "55-t trailer" else VERMILLION, lw=1.4, label=f"{cls} ({r:.2f} Rs/t-km)")
        b.fill_between(L, diff[30], diff[50], color=line.get_color(), alpha=0.12, lw=0)
        Ls = be[(be.d_km == 40) & (be.road_class == cls)].lead_star_R1_km.iloc[0]
        if pd.notna(Ls) and Ls <= 1000:
            b.plot([Ls], [0], marker=mk, color=line.get_color(), ms=5, zorder=5)
            off = (6, 8) if cls == "all-truck average" else (-36, -14)
            b.annotate(f"{Ls:.0f} km", (Ls, 0), xytext=off, textcoords="offset points", fontsize=7,
                       color=line.get_color())
    b.axhline(0, color=GRAY, lw=0.8)
    b.axvline(S["register"]["rail_km"], color=GREEN, lw=1.0, ls=":")
    b.text(S["register"]["rail_km"] + 10, b.get_ylim()[0] * 0.72, f"JBCT-CED\n{S['register']['rail_km']:.0f} km",
           fontsize=7, color=GREEN, ha="left", va="center")
    b.text(990, b.get_ylim()[0] * 0.9, "below 0: rail cheaper", ha="right", fontsize=7, color="#444444")
    b.set_xlabel("rail lead (km)")
    b.set_ylabel("rail minus direct road (Rs/t)")
    b.set_title("(b) Break-even lead", loc="left")
    b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=1, fontsize=7)
    fig.tight_layout(w_pad=1.5)
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, f"fig_p1_door_to_door.{ext}"), metadata={"CreationDate": None} if ext == "pdf" else None)
    print("wrote results/part2/fig_p1_door_to_door.pdf/.png")


if __name__ == "__main__":
    main()
