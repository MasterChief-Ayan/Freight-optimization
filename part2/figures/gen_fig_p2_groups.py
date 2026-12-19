"""
part2/figures/gen_fig_p2_groups.py  -  Fig P2: door-to-door verdict per cement OD, by reporting group (layer P2).

(a) rail minus road (Rs/t) against charged rail lead for every one of the 427 cement ODs. Marker area is
    proportional to tonnes. Below 0, rail is cheaper door-to-door.
(b) the C1 test: ends (waiting + goods-shed transfer + demurrage + 20 km city leg) over the rail line haul, against
    lead. Above 1, the ends cost at least as much as the line haul.
Groups (claim ledger v9): Kolkata and non-metro >= 300 km are findings; non-metro < 300 km is drawn hollow because it
is "direction only" (its V1 fails in P1 v9).
Data: results/part2/P2_od_costs.csv, P2_summary.json.
"""
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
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
STYLE = {   # group: (colour, marker, filled)
    "Kolkata": ("#D55E00", "s", True),
    "non-metro >= 300 km": ("#0072B2", "o", True),
    "non-metro < 300 km": ("#E69F00", "^", False),
}


def main():
    od = pd.read_csv(os.path.join(OUT, "P2_od_costs.csv"))
    S = json.load(open(os.path.join(OUT, "P2_summary.json")))
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.8, 3.3))
    for g, (col, mk, filled) in STYLE.items():
        q = od[od.group == g]
        size = 4 + q.tonnes / 2.0e4
        lab = f"{g} ({q.tonnes.sum() / 1e6:.1f} Mt; {S['groups'][g]['status']})"
        for ax, y in ((a, q.rail_minus_road), (b, q.ends_over_line_haul)):
            ax.scatter(q.km_median, y, s=size, marker=mk, facecolors=col if filled else "none", edgecolors=col,
                       linewidths=0.6, alpha=0.75, label=lab)
    a.axhline(0, color="#9E9E9E", lw=0.8)
    a.axvline(300, color="#9E9E9E", lw=0.6, ls=":")
    a.set_xlabel("charged rail lead (km)")
    a.set_ylabel("rail minus road (Rs/t)")
    a.set_title("(a) Door-to-door verdict per OD", loc="left")
    a.text(1650, a.get_ylim()[0] * 0.92, "below 0: rail cheaper", ha="right", fontsize=7, color="#444444")
    b.axhline(1.0, color="#9E9E9E", lw=0.8)
    b.axvline(300, color="#9E9E9E", lw=0.6, ls=":")
    b.set_xlabel("charged rail lead (km)")
    b.set_ylabel("ends / rail line haul")
    b.set_title("(b) C1 test: ends vs line haul", loc="left")
    b.text(1650, 3.3, f"ends >= line haul for\n{S['c1']['share_all']:.0%} of the tonnes", ha="right", fontsize=7,
           color="#444444")
    b.text(1650, 1.04, "above 1: ends >= line haul", ha="right", va="bottom", fontsize=7, color="#444444")
    h, lab = a.get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=3, fontsize=7, markerscale=0.8)
    fig.tight_layout(w_pad=1.5)
    save(fig, OUT, "fig_p2_groups")
    print("wrote results/part2/fig_p2_groups.pdf/.png")


if __name__ == "__main__":
    main()
