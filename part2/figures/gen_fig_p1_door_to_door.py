"""
gen_fig_p1_door_to_door.py  -  Figure P1: door-to-door cost of Nuvoco cement JBCT -> CED, rail chain vs road only.

    python part2/figures/gen_fig_p1_door_to_door.py      (after part2/p1_jbct_ced.py)
    -> results/part2/fig_p1_door_to_door.pdf / .png

(a) cost per tonne by item (base: last mile 40 km, fleet-average trucks, CWC transfer at Dankuni): rail chain at last
    mile 30/40/50 km; road via a depot (CED is a Kolkata market: heavy trucks may not ply 06:00-22:00); road direct
    with the East (TERI) and National (NCAER) band rates. Common items such as packing are left out of both.
(b) rail minus road (Rs/t) against rail lead with the cement freight fit (REGISTER): non-metro markets (road direct)
    for both band schedules, and metro markets (road via depot). Below zero rail is cheaper; band = last mile 30-50 km.
    Steps come from the band rates (East: 250 and 750 km; National: 500, 1,000 and 1,500 km).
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
from part2.cost import long_haul_array, CITY_TRUCK_RATE, EAST, NATIONAL as NATL  # noqa: E402

OUT = os.path.join(ROOT, "results", "part2")

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.labelsize": 9,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 7.5, "legend.frameon": False,
    "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.2, "grid.linestyle": "--", "grid.linewidth": 0.5,
})
BLUE, ORANGE, VERMILLION, SKY, GREEN, GRAY, BLACK = ("#0072B2", "#E69F00", "#D55E00", "#56B4E9", "#009E73",
                                                     "#9E9E9E", "#000000")
D_LO, D_MID, D_HI = 10, 20, 30                 # last mile, km (v9, E29)


def main():
    S = json.load(open(os.path.join(OUT, "P1_summary.json")))
    sc = pd.read_csv(os.path.join(OUT, "P1_scenarios.csv"))
    be = pd.read_csv(os.path.join(OUT, "P1_breakeven.csv"))
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.8, 3.8), gridspec_kw={"width_ratios": [1.2, 1]})

    # (a) stacked bars
    q = sc[(sc.truck == "fleet average") & (sc.handling == "base") & (sc.delta_km == 0)]
    rows = []
    for d in (D_LO, D_MID, D_HI):
        r = q[(q.d_km == d) & (q.schedule == EAST) & (q.variant == "via depot")].iloc[0]
        rows.append((f"Rail, last mile {d} km", [(r.F, BLUE, None), (r.H, ORANGE, None),
                                                  (r.C_city, SKY, "///"), (r.W_a + r.W_b, GRAY, None)]))
    r = q[(q.d_km == D_MID) & (q.schedule == EAST) & (q.variant == "via depot")].iloc[0]
    rows.append(("Road via depot (base)", [(r.long_haul, VERMILLION, None), (r.H, ORANGE, None),
                                           (r.C_city, SKY, "///")]))
    for sched, lab in ((EAST, "East"), (NATL, "National")):
        r = q[(q.d_km == D_MID) & (q.schedule == sched) & (q.variant == "direct")].iloc[0]
        rows.append((f"Road direct, {lab} rates", [(r.long_haul, VERMILLION, None)]))
    names = {BLUE: "rail freight", ORANGE: "transfer: unload, stack, reload", SKY: "city truck (small/medium mix)",
             GRAY: "waiting / demurrage", VERMILLION: "long-haul truck"}
    y = np.arange(len(rows))[::-1]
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
    a.set_xlabel("Rs per tonne (ex-GST; common items excluded)")
    a.set_xlim(0, 2150)
    a.set_title("(a) JBCT -> CED, cost per tonne", loc="left")
    a.legend(loc="upper center", bbox_to_anchor=(0.42, -0.17), ncol=2, fontsize=7)
    a.grid(axis="y", visible=False)

    # (b) rail minus road against lead
    fit, k = S["fit"], S["road_over_rail"]
    W = S["W_a"] + S["W_b_levels"]["mid"]
    H = S["handling_levels"]["base"]
    L = np.arange(60, 1501, 2.0)
    for sched, col, ls, lab in ((EAST, BLACK, "-", "non-metro, road direct, East rates"),
                                (NATL, BLUE, "--", "non-metro, road direct, National rates")):
        diff = {d: W + fit["a"] + fit["b"] * L + H + CITY_TRUCK_RATE.value * d - long_haul_array(L * k, sched)
                for d in (D_LO, D_MID, D_HI)}
        b.plot(L, diff[D_MID], color=col, ls=ls, lw=1.3, label=lab)
        b.fill_between(L, diff[D_LO], diff[D_HI], color=col, alpha=0.12, lw=0)
        cx = be[(be.schedule == sched) & (be.truck == "fleet average") & (be.d_km == D_MID)
                & (be.market_type == "non-metro")].crossings_km.iloc[0]
        stable = [float(t.split(" ")[0]) for t in str(cx).split(";") if "rail cheaper beyond" in t]
        if stable:                                    # last crossing: rail stays cheaper beyond it
            x0 = stable[-1]
            b.plot([x0], [0], marker="o", color=col, ms=4, zorder=5)
            b.annotate(f"{x0:.0f} km", (x0, 0), xytext=(4, -14) if sched == EAST else (6, 10),
                       textcoords="offset points", fontsize=7, color=col)
    dm = W + fit["a"] + fit["b"] * L - long_haul_array(L * k, EAST)
    b.plot(L, dm, color=VERMILLION, ls="-.", lw=1.3, label="metro (Kolkata), road via depot, East rates")
    b.axhline(0, color=GRAY, lw=0.8)
    b.axvline(S["register"]["rail_km"], color=GREEN, lw=1.0, ls=":")
    b.text(S["register"]["rail_km"] - 12, b.get_ylim()[0] * 0.62, f"JBCT-CED\n{S['register']['rail_km']:.0f} km",
           fontsize=7, color=GREEN, va="top", ha="right")
    b.text(1490, b.get_ylim()[0] * 0.9, "below 0: rail cheaper", ha="right", fontsize=7, color="#444444")
    b.set_xlabel("rail lead (km)")
    b.set_ylabel("rail minus road (Rs/t)")
    b.set_title("(b) Break-even lead", loc="left")
    b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=1, fontsize=7)
    fig.tight_layout(w_pad=1.5)
    save(fig, OUT, "fig_p1_door_to_door")
    print("wrote results/part2/fig_p1_door_to_door.pdf/.png")


if __name__ == "__main__":
    main()
