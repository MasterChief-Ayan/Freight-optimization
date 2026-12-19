"""
gen_fig_p1_validation.py  -  Figure P1-V: validation of the P1 cost model (V1 and V2).

    python part2/figures/gen_fig_p1_validation.py      (after part2/p1_jbct_ced.py)
    -> results/part2/fig_p1_validation.pdf / .png

(a) V1, revealed preference: every tonne moved by rail (bars, REGISTER). Markers: share of those tonnes the model calls
    rail-cheaper, with the road alternative by market type (base), all direct, and all via depot. A model that is right
    sits near 1; V1 needs >= 0.80 overall.
(b) V2, two-sided: the model's rail share against lead for non-metro flows (spread of rail freight and last mile
    30-50 km), with the published cement evidence: road preferred below 250-300 km, rail cost-efficient above 700 km
    (data/part2/published_modal_evidence.csv, M1 and M3). V2 needs the 50 % crossing inside 250-700 km.
Data: results/part2/P1_v1_by_lead.csv, P1_v2_curve.csv, P1_v2_bands.csv, P1_summary.json.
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
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 7, "legend.frameon": False,
    "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
})
BLUE, VERMILLION, BLACK, GRAY, ORANGE, GREEN = "#0072B2", "#D55E00", "#000000", "#D9D9D9", "#E69F00", "#009E73"


def main():
    lead = pd.read_csv(os.path.join(OUT, "P1_v1_by_lead.csv"))
    cv = pd.read_csv(os.path.join(OUT, "P1_v2_curve.csv"))
    bd = pd.read_csv(os.path.join(OUT, "P1_v2_bands.csv"))
    S = json.load(open(os.path.join(OUT, "P1_summary.json")))
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.8, 3.6))

    # (a) V1 by lead band
    x = np.arange(len(lead))
    a.bar(x, lead.tonnes_mt, color=GRAY, width=0.6, label="cement tonnes by rail (left axis)")
    a.set_ylabel("cement tonnes (Mt)")
    a.set_xticks(x)
    a.set_xticklabels([f"{r.lead_band_km}\n{r.tonnes_mt:.1f} Mt" for r in lead.itertuples()], fontsize=7)
    a.set_xlabel("charged rail lead (km)")
    a.set_ylim(0, lead.tonnes_mt.max() * 1.25)
    a2 = a.twinx()
    a2.spines["right"].set_visible(True)
    for col, lab, c, mk, ls in (("rail_cheaper_share", "road by market type (base)", BLACK, "s", "-"),
                                ("rail_cheaper_share_all_direct", "road all direct", BLUE, "o", "--"),
                                ("rail_cheaper_share_all_via_depot", "road all via depot", VERMILLION, "^", ":")):
        a2.plot(x, lead[col], marker=mk, color=c, ls=ls, lw=1.1, ms=4, label=lab)
    a2.axhline(0.8, color=GREEN, lw=0.8, ls="-.")
    a2.text(4.35, 0.75, "V1 needs 0.80", fontsize=7, color=GREEN, ha="right")
    a2.set_ylim(-0.03, 1.08)
    a2.set_ylabel("share the model calls rail-cheaper")
    v1 = S["v1"]
    a.set_title(f"(a) V1: overall {v1['base']:.2f} (base)", loc="left")
    h1, l1 = a.get_legend_handles_labels()
    h2, l2 = a2.get_legend_handles_labels()
    a.legend(h1 + h2, l1 + l2, loc="upper center", bbox_to_anchor=(0.5, -0.3), ncol=2, fontsize=7)

    # (b) V2 curve, non-metro
    b.axvspan(50, 250, color=BLUE, alpha=0.08, lw=0, label="published: road preferred (< 250-300 km)")
    b.axvspan(700, 1500, color=VERMILLION, alpha=0.08, lw=0, label="published: rail cost-efficient (> 700 km)")
    for sched, truck, col, ls, lab in (("East (TERI 2020)", "fleet average", BLACK, "-", "East rates (base)"),
                                       ("National (NCAER 2025)", "fleet average", BLUE, "--", "National rates"),
                                       ("East (TERI 2020)", "55-t trailer", ORANGE, ":", "55-t trailer, East"),
                                       ("East (TERI 2020)", "6-t light truck", GREEN, "-.", "6-t truck, East")):
        g = cv[(cv.schedule == sched) & (cv.truck == truck) & (cv.handling == "base")
               & (cv.market_type == "non-metro")]
        bb = bd[(bd.schedule == sched) & (bd.truck == truck) & (bd.handling == "base")
                & (bd.market_type == "non-metro")].iloc[0]
        tag = "passes" if bb.v2_passes else "fails"
        b.plot(g.lead_km, g.model_rail_share, color=col, ls=ls, lw=1.2, label=f"{lab}: V2 {tag}")
    b.axhline(0.5, color=GRAY, lw=0.8)
    b.set_ylim(-0.03, 1.05)

    b.set_xlim(50, 1500)
    b.set_xlabel("rail lead (km)")
    b.set_ylabel("model rail share, non-metro")
    b.set_title(f"(b) V2: 50 % at {S['v2']['base_l50_km']:.0f} km (base)", loc="left")
    b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.21), ncol=1, fontsize=7)
    fig.tight_layout(w_pad=2.2)
    save(fig, OUT, "fig_p1_validation")
    print("wrote results/part2/fig_p1_validation.pdf/.png")


if __name__ == "__main__":
    main()
