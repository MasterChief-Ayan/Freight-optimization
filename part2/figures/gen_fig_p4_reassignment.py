"""
part2/figures/gen_fig_p4_reassignment.py  -  Fig P4: origin re-assignment for ER cement (claim C3).

(a) saving as % of today's cement rail freight bill, within-firm (W, main claim) and system-wide (S, benchmark),
    headroom 0: rail only (R) on observed arcs (OBS), with estimated arcs (EST, k_r p10-p90 as a bar, p50 as the
    point), and rail or road per arc (M) under the East and National truck schedules (observed arcs).
(b) saving by market, W, R, OBS, headroom 0 (Rs cr/yr); a negative bar is a market whose supply costs more after
    the swaps.
(c) W, OBS, headroom 0: the saving split into re-assignment (= R) and the extra from moving tonnes to road, under
    each schedule; road tonnes by group in the labels (non-metro < 300 km = direction only).
(d) saving against origin headroom (ASSUMED spare capacity), R, OBS.
Data: results/part2/P4_runs.csv, P4_markets.csv, P4_flows.csv, P4_summary.json.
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
    "font.size": 9, "axes.titlesize": 9, "axes.titleweight": "normal", "axes.labelsize": 9,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7, "legend.frameon": False,
    "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.2, "grid.linestyle": "--", "grid.linewidth": 0.5,
})
W_COL, S_COL, GREY, NEG = "#0072B2", "#9E9E9E", "#6B6B6B", "#D55E00"
SCHED = {"East": "#E69F00", "National": "#009E73"}


def build():
    runs = pd.read_csv(os.path.join(OUT, "P4_runs.csv"))
    mk = pd.read_csv(os.path.join(OUT, "P4_markets.csv"))
    fl = pd.read_csv(os.path.join(OUT, "P4_flows.csv"))
    S = json.load(open(os.path.join(OUT, "P4_summary.json")))

    def r(scope, cost, arcs, h=0.0, col="saving_pct_of_bill"):
        q = runs[(runs.scope == scope) & (runs.cost == cost) & (runs.arcs == arcs) & (runs.headroom == h)]
        return float(q[col].iloc[0])

    fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(6.2, 5.9))

    # (a) saving % of bill, h = 0
    cats = [("rail only\nobserved", "R", "OBS"), ("rail only\n+ estimated", "R", "EST"),
            ("rail or road\nEast", "M-East", "OBS"), ("rail or road\nNational", "M-National", "OBS")]
    for j, (scope, col, mk_, off) in enumerate((("W", W_COL, "o", -0.14), ("S", S_COL, "s", 0.14))):
        for i, (_, cost, arcs) in enumerate(cats):
            if arcs == "EST":
                lo, mid, hi = (r(scope, cost, f"EST-{q}") for q in ("p10", "p50", "p90"))
                lo, hi = min(lo, hi), max(lo, hi)
                a.plot([i + off] * 2, [lo, hi], color=col, lw=1.2)
                y = mid
            else:
                y = r(scope, cost, arcs)
            a.plot(i + off, y, mk_, color=col, ms=5, label=("within-firm (W)" if scope == "W" else
                                                             "system-wide (S)") if i == 0 else None)
    a.axhline(1.0, color=GREY, lw=0.7, ls=":")
    a.text(3.45, 1.15, "C3 needs >= 1 %", ha="right", va="bottom", fontsize=7, color=GREY)
    a.set_xticks(range(4), [x[0] for x in cats])
    a.set_xlim(-0.5, 3.5)
    a.set_ylim(0, None)
    a.set_ylabel("saving, % of today's rail freight bill")
    a.legend(loc="upper left", fontsize=7)
    a.set_title(f"(a) Within firms Rs {S['main']['saving_rs_per_t']:.0f}/t ({S['main']['saving_pct_of_bill']:.1f} %"
                f" of the bill);\nacross firms Rs {S['benchmark']['saving_rs_per_t']:.0f}/t "
                f"({S['benchmark']['saving_pct_of_bill']:.1f} %), rail only", loc="left")

    # (b) saving by market, W R OBS h = 0
    m_all = mk[(mk.scope == "W") & (mk.cost == "R") & (mk.arcs == "OBS")].copy()
    neg = int((m_all.saving_cr_per_yr < -0.005).sum())
    m = m_all[m_all.saving_cr_per_yr.abs() >= 0.5].sort_values("saving_cr_per_yr")
    b.barh(range(len(m)), m.saving_cr_per_yr, color=np.where(m.saving_cr_per_yr > 0, W_COL, NEG), height=0.7)
    b.set_yticks(range(len(m)), m.market)
    b.axvline(0, color="black", lw=0.6)
    b.set_xlabel("saving by market, Rs cr/yr (W, rail only)")
    b.text(0.98, 0.02, f"{len(m_all) - len(m)} markets within +/- 0.5\nnot shown", transform=b.transAxes,
           ha="right", va="bottom", fontsize=7, color=GREY)
    b.set_title(f"(b) {m.market.iloc[-1]} carries most of the saving;\n{neg} markets pay more after the swaps",
                loc="left")
    b.tick_params(axis="y", labelsize=7)
    b.grid(axis="y", visible=False)

    # (c) W, OBS, h = 0: saving split and road tonnes by group
    base = S["main"]["saving_cr_per_yr"]
    for i, s_ in enumerate(("East", "National")):
        tot = r("W", f"M-{s_}", "OBS", col="saving_cr_per_yr")
        c.bar(i, base, color=W_COL, width=0.55, label="re-assignment (rail only)" if i == 0 else None)
        c.bar(i, tot - base, bottom=base, color=SCHED[s_], width=0.55, hatch="////", edgecolor="white",
              label=None)
        road = fl[(fl.run == f"W M-{s_} OBS h=0") & (fl["mode"] == "road")].groupby("group").tonnes_opt.sum() / 1e6
        lt = road.get("non-metro < 300 km", 0.0)
        c.text(i, tot + 0.8, f"road {road.sum():.1f} Mt\n({lt:.1f} Mt < 300 km)", ha="center", va="bottom", fontsize=7)
    c.bar(0, 0, color="white", edgecolor=GREY, hatch="////", label="extra from road (mostly < 300 km:\ndirection only)")
    c.set_xticks([0, 1], ["East schedule", "National schedule"])
    c.set_ylim(0, r("W", "M-National", "OBS", col="saving_cr_per_yr") * 1.8)
    c.set_ylabel("within-firm saving, Rs cr/yr")
    c.legend(loc="upper left", fontsize=7)
    rng = S["mode_choice"]["headline_saving_range_cr_per_yr"]
    c.set_title(f"(c) Rail or road: Rs {rng[0]:.0f}-{rng[1]:.0f} cr/yr; "
                f"{S['mode_choice']['robust_moves_all_optima_mt']:.1f} Mt\nmoved in every optimum, both schedules",
                loc="left")

    # (d) headroom sensitivity, R, OBS
    hs = np.array([0.0, 0.10, 0.25])
    for scope, col, mk_ in (("W", W_COL, "o"), ("S", S_COL, "s")):
        d.plot(100 * hs, [r(scope, "R", "OBS", h) for h in hs], marker=mk_, color=col, lw=1.2,
               label="within-firm (W)" if scope == "W" else "system-wide (S)")
    d.set_xticks([0, 10, 25])
    d.set_xlabel("origin headroom over today's tonnes (%)")
    d.set_ylabel("saving, % of the bill")
    d.set_ylim(0, None)
    d.legend(loc="upper left", fontsize=7)
    d.set_title("(d) Spare origin capacity (assumed) drives\nthe larger savings (rail only)", loc="left")
    fig.tight_layout(h_pad=1.6, w_pad=1.4)
    return fig


def main():
    fig = build()
    save(fig, OUT, "fig_p4_reassignment")
    plt.close(fig)
    print("wrote results/part2/fig_p4_reassignment.pdf/.png")


if __name__ == "__main__":
    main()
