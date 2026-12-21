"""
part2/figures/gen_fig_p3_uncertainty.py  -  Fig P3: what survives the input ranges (layer P3, docs/P3_DESIGN.md).

Each box summarises 2,000 Latin-hypercube draws of the seven varied inputs (box: P25-P75; whiskers: P5-P95; diamond:
the P2 base). Hatched boxes are the inner range (middle half of each input range), solid boxes the full range.
(a) C1: share of each group's tonnes whose ends cost at least the rail line haul.
(b) C2: non-metro break-even lead (rail cheaper beyond it; diamond: P2 base), against the declared bands: < 200 km drops C2,
    250-700 km supports it.
(c) per OD: share of full-range draws in which rail is cheaper door-to-door, against the charged rail lead;
    marker area is proportional to tonnes; between the dotted lines (0.2-0.8) the verdict is not robust.
(d) Kendall tau of each non-metro group's market ranking against the P2 ranking (Kolkata has 2 markets: no tau).
Groups as in P2: Kolkata and non-metro >= 300 km are findings; non-metro < 300 km is "direction only" (hollow).
Data: results/part2/P3_draws.csv, P3_od_robustness.csv, P3_groups.csv, P3_summary.json.
"""
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from part2.figures.common import save  # noqa: E402

OUT = os.path.join(ROOT, "results", "part2")
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 9, "axes.titlesize": 9, "axes.titleweight": "normal", "axes.labelsize": 9,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 8, "legend.frameon": False,
    "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.2, "grid.linestyle": "--", "grid.linewidth": 0.5,
})
STYLE = {   # group: (colour, marker, filled, short label)
    "Kolkata": ("#D55E00", "s", True, "Kolkata"),
    "non-metro >= 300 km": ("#0072B2", "o", True, "non-metro\n>= 300 km"),
    "non-metro < 300 km": ("#E69F00", "^", False, "non-metro\n< 300 km"),
}
GREY = "#6B6B6B"


def boxes(ax, data, pos, colour, hatch):
    """One box per position: P25-P75 box, P5-P95 whiskers, median line; no fliers."""
    b = ax.boxplot(data, positions=pos, widths=0.32, whis=(5, 95), showfliers=False, patch_artist=True,
                   medianprops=dict(color="black", lw=1.0), whiskerprops=dict(color=colour, lw=0.8),
                   capprops=dict(color=colour, lw=0.8))
    for p in b["boxes"]:
        p.set(facecolor="white" if hatch else colour, edgecolor=colour, hatch="////" if hatch else None,
              alpha=1.0 if hatch else 0.55, lw=0.8)


def build():
    dr = pd.read_csv(os.path.join(OUT, "P3_draws.csv"))
    odr = pd.read_csv(os.path.join(OUT, "P3_od_robustness.csv"))
    gr = pd.read_csv(os.path.join(OUT, "P3_groups.csv"))
    S = json.load(open(os.path.join(OUT, "P3_summary.json")))
    fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(6.2, 5.9))

    # (a) C1 share by group and range
    for i, (g, (col, _, _, short)) in enumerate(STYLE.items()):
        for off, rng in ((-0.19, "inner"), (0.19, "full")):
            boxes(a, [dr[(dr.range == rng) & (dr.group == g)].c1_share], [i + off], col, rng == "inner")
        a.plot(i, gr[(gr.range == "full") & (gr.group == g)].c1_share_base.iloc[0], "D", ms=3.5, color="black",
               zorder=5)
    a.axhline(0.5, color=GREY, lw=0.7, ls=":")
    a.set_xticks(range(3), [v[3] for v in STYLE.values()])
    a.set_ylim(-0.04, 1.0)
    a.set_ylabel("share of tonnes with ends >= line haul")
    c1 = S["c1"]
    a.set_title(f"(a) C1 {c1['decision'].lower()}: robust for {c1['robust_c1_share']['inner']:.0%} / "
                f"{c1['robust_c1_share']['full']:.0%}\nof all tonnes (inner / full range)", loc="left")

    # (b) non-metro break-even lead
    edges = np.arange(100, 760, 20)
    b.set_xlim(60, 760)
    for rng, hatch in (("inner", True), ("full", False)):
        be = dr[(dr.range == rng) & (dr.group == "all")].be_nonmetro_km.dropna()
        b.hist(be, bins=edges, histtype="step" if hatch else "stepfilled", color="#0072B2",
               alpha=1.0 if hatch else 0.35, lw=1.0, ls="--" if hatch else "-", label=f"{rng} range")
    b.axvspan(250, 700, color="#009E73", alpha=0.08, lw=0)
    b.axvline(200, color=GREY, lw=0.7, ls=":")
    be0 = S["base_reproduces_p2"]["break_even_base"]["be_nonmetro_km"]
    b.plot([be0], [0], marker="D", ms=4.5, color="black", ls="none", clip_on=False, zorder=6,
           label=f"P2 base ({be0:.0f} km)")
    top = b.get_ylim()[1]
    b.text(475, top * 0.97, "supports C2", ha="center", va="top", fontsize=7, color="#00684A")
    b.text(196, top * 0.97, "drops C2", ha="right", va="top", fontsize=7, color=GREY)
    befull = dr[(dr.range == "full") & (dr.group == "all")].be_nonmetro_km
    off = int((befull > edges[-1]).sum() + befull.isna().sum())
    b.text(745, top * 0.12, f"{off} full draws beyond\n{edges[-1]} km not shown", ha="right", fontsize=7, color=GREY)
    sh = S["c2"]["nonmetro_break_even_full"]
    b.set_xlabel("non-metro break-even lead (km)")
    b.set_ylabel("draws")
    ci = S["c2"]["by_seed"][str(S["sampling"]["seeds"]["full"])]["in_250_700"]["ci95"]
    b.set_title(f"(b) C2 {S['c2']['decision'].split('/')[0].lower()}: {sh['in_250_700']:.0%} of full draws in\n"
                f"250-700 km (95 % MC interval {ci[0]:.0%}-{ci[1]:.0%})", loc="left")
    b.legend(loc="center right", fontsize=7, bbox_to_anchor=(1.0, 0.45))

    # (c) per-OD robustness of the verdict
    for g, (col, mk, filled, _) in STYLE.items():
        q = odr[odr.group == g]
        c.scatter(q.km_median, q.rail_cheaper_share_full, s=4 + q.tonnes / 2.0e4, marker=mk,
                  facecolors=col if filled else "none", edgecolors=col, linewidths=0.6, alpha=0.75,
                  label=g + (" (direction only)" if not filled else ""))
    for y in (0.2, 0.8):
        c.axhline(y, color=GREY, lw=0.7, ls=":")
    c.axvline(300, color=GREY, lw=0.6, ls=":")
    c.set_ylim(-0.05, 1.08)
    c.set_xlabel("charged rail lead (km)")
    c.set_ylabel("share of full draws rail cheaper")
    nr = gr[(gr.range == "full") & (gr.group == "non-metro < 300 km")].verdict_robust_share.iloc[0]
    c.set_title(f"(c) Verdict per OD: robust for {nr:.0%} of the\n< 300 km tonnes (full range)", loc="left")

    # (d) Kendall tau of the market ranking
    for i, g in enumerate(list(STYLE)[1:]):
        col = STYLE[g][0]
        for off, rng in ((-0.19, "inner"), (0.19, "full")):
            boxes(d, [dr[(dr.range == rng) & (dr.group == g)].kendall_tau.dropna()], [i + off], col, rng == "inner")
    d.axhline(0.7, color=GREY, lw=0.7, ls=":")
    d.axhline(0.5, color=GREY, lw=0.7, ls=":")
    d.text(1.68, 0.71, "stable", fontsize=7, color=GREY, va="bottom", ha="right")
    d.text(1.68, 0.51, "moderate", fontsize=7, color=GREY, va="bottom", ha="right")
    d.set_xticks(range(2), [STYLE[g][3] for g in list(STYLE)[1:]])
    d.set_xlim(-0.6, 1.75)
    d.set_ylim(0.15, 1.04)
    d.set_ylabel("Kendall tau")
    kol = gr[(gr.range == "full") & (gr.group == "Kolkata")].base_order_kept_share.iloc[0]
    d.set_title("(d) Market ranking within each group\n(Kendall tau against the P2 ranking)", loc="left")
    d.text(-0.55, 0.19, f"Kolkata: 2 markets (no tau); base order\nkept in {kol:.0%} of full draws", fontsize=7,
           color=GREY)

    h = [Line2D([], [], marker=mk, ls="none", ms=5, markerfacecolor=col if filled else "none", markeredgecolor=col,
                markeredgewidth=0.8) for col, mk, filled, _ in STYLE.values()]
    lab = [g + ("" if STYLE[g][2] else " (direction only)") for g in STYLE]
    h += [Patch(facecolor="white", edgecolor="black", hatch="////", lw=0.6),
          Patch(facecolor="#9E9E9E", alpha=0.55, edgecolor="black", lw=0.6),
          Line2D([], [], marker="D", ls="none", ms=4, color="black")]
    lab += ["inner range (middle half)", "full range (min-max)", "P2 base value"]
    fig.legend(h, lab, loc="upper center", bbox_to_anchor=(0.5, 0.015), ncol=3, fontsize=7)
    fig.tight_layout(h_pad=1.6, w_pad=1.4)
    return fig


def main():
    fig = build()
    save(fig, OUT, "fig_p3_uncertainty")
    plt.close(fig)
    print("wrote results/part2/fig_p3_uncertainty.pdf/.png")


if __name__ == "__main__":
    main()
