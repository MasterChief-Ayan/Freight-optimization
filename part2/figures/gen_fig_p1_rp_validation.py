"""
gen_fig_p1_rp_validation.py  -  Figure P1-V: revealed-preference check of the P1 cost model over all ER cement ODs.

    python part2/figures/gen_fig_p1_rp_validation.py      (after part2/p1_jbct_ced.py)
    -> results/part2/fig_p1_rp_validation.pdf / .png

Every tonne here moved by rail. Bars: cement tonnes by charged rail lead (REGISTER). Markers: share of those tonnes
for which the model calls rail cheaper, with the average road truck: direct road (R1) for the three survey anchors of
the 40 km truck leg, and road via a city depot (R2, base anchor). A model that is right should sit near 1.
Data: results/part2/P1_rp_by_lead.csv, P1_summary.json.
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
})
BLUE, VERMILLION, BLACK, GRAY, ORANGE = "#0072B2", "#D55E00", "#000000", "#D9D9D9", "#E69F00"


def main():
    lead = pd.read_csv(os.path.join(OUT, "P1_rp_by_lead.csv"))
    S = json.load(open(os.path.join(OUT, "P1_summary.json")))
    fig, a = plt.subplots(figsize=(6.3, 3.3))
    x = np.arange(len(lead))
    a.bar(x, lead.tonnes_mt, color=GRAY, width=0.6, label="cement tonnes moved by rail (left axis)")
    a.set_ylabel("cement tonnes (Mt)")
    a.set_xticks(x)
    a.set_xticklabels([f"{b} km\n{t:.1f} Mt" for b, t in zip(lead.lead_band_km, lead.tonnes_mt)])
    a.set_xlabel("charged rail lead")
    a.set_ylim(0, lead.tonnes_mt.max() * 1.25)
    a.grid(False)
    b = a.twinx()
    b.spines["right"].set_visible(True)
    series = [("rail_cheaper_share_R1_Nuvoco_F02", "direct road, 40 km leg = Rs 536 (Nuvoco, base)", BLACK, "s", "-"),
              ("rail_cheaper_share_R1_grade-A_median", "direct road, 40 km leg = Rs 408 (grade-A median)", ORANGE,
               "D", "-"),
              ("rail_cheaper_share_R1_per-km_rows_median", "direct road, 40 km leg = Rs 240 (per-km rows)", BLUE,
               "o", "-"),
              ("rail_cheaper_share_R2", "road via a city depot (base)", VERMILLION, "^", "--")]
    for col, lab, colr, mk, ls in series:
        b.plot(x, lead[col], marker=mk, color=colr, ls=ls, lw=1.2, ms=5, label=lab)
    b.set_ylim(-0.03, 1.08)
    b.set_ylabel("share the model calls rail-cheaper")
    b.axhline(1.0, color=BLACK, lw=0.5, ls=":")
    rp = S["rp_validation"]
    b.text(0.02, 0.62, f"all leads, base: direct {rp['base_R1']:.0%}, via depot {rp['base_R2']:.0%}",
           transform=a.transAxes, fontsize=7.5)
    h1, l1 = a.get_legend_handles_labels()
    h2, l2 = b.get_legend_handles_labels()
    a.legend(h1 + h2, l1 + l2, loc="upper center", bbox_to_anchor=(0.5, -0.27), ncol=2, fontsize=7)
    a.set_title("Revealed preference: does the model choose rail where shippers did?", loc="left", fontsize=9.5)
    save(fig, OUT, "fig_p1_rp_validation")
    print("wrote results/part2/fig_p1_rp_validation.pdf/.png")


if __name__ == "__main__":
    main()
