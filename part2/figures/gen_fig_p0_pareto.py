"""
gen_fig_p0_pareto.py  -  Figure P0: concentration of ER inward flows and the cement goods-shed markets.

    python part2/figures/gen_fig_p0_pareto.py      (after tools/od_table.py)
    -> results/part2/fig_p0_pareto.pdf / .png

(a) cumulative share of tonnes against the number of OD pairs (largest first), with the 50/80/90 % marks;
(b) the 27 cement destinations (tonnes), coloured by whether >= 2 origins supply >= 5 % each (a real choice
    of origin exists), with the P1 market CED highlighted. Data: results/part2/P0_concentration.csv,
    P0_cement_markets.csv (REGISTER).
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "results", "part2")

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.labelsize": 9,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8, "legend.frameon": False,
    "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.2, "grid.linestyle": "--", "grid.linewidth": 0.5,
})
BLUE, VERMILLION, GRAY = "#0072B2", "#D55E00", "#9E9E9E"   # Okabe-Ito + neutral


def main():
    con = pd.read_csv(os.path.join(OUT, "P0_concentration.csv"))
    cm = pd.read_csv(os.path.join(OUT, "P0_cement_markets.csv"))
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.3, 3.9), gridspec_kw={"width_ratios": [1.05, 1]})

    # (a) Pareto of all OD pairs
    a.plot(con["rank"], con.cum_share * 100, color=BLUE, lw=1.6)
    for q, ls in ((0.5, ":"), (0.8, "--"), (0.9, "-.")):
        k = int((con.cum_share < q).sum() + 1)
        a.plot([k, k], [0, q * 100], color="#555555", lw=0.7, ls=ls)
        a.plot([1, k], [q * 100, q * 100], color="#555555", lw=0.7, ls=ls)
        a.plot(k, q * 100, "o", color=BLUE, ms=3.5)
        a.annotate(f"{k} pairs \u2192 {int(q * 100)} %", (k, q * 100), xytext=(-5, 4), ha="right",
                   textcoords="offset points", fontsize=7.5, color="#333333")
    a.set_xscale("log")
    a.set_xlim(1, len(con))
    a.set_ylim(0, 101)
    a.set_xlabel(f"OD pairs, largest first (log scale; {len(con):,} in total)")
    a.set_ylabel("Cumulative share of tonnes (%)")
    a.set_title("(a) A few OD pairs carry most tonnes", loc="left")

    # (b) cement goods-shed markets
    m = cm.sort_values("tonnes").reset_index(drop=True)
    colors = [VERMILLION if t == "CED" else (BLUE if mo else GRAY) for t, mo in zip(m.to, m.multi_origin)]
    hatch = ["" if mo else "////" for mo in m.multi_origin]
    bars = b.barh(m.to, m.tonnes / 1e6, color=colors, edgecolor="white", linewidth=0.4)
    for bar, h in zip(bars, hatch):
        bar.set_hatch(h)
    for y, (t, n) in enumerate(zip(m.tonnes / 1e6, m.n_origins_5pct)):
        b.text(t + 0.05, y, f"{int(n)}", va="center", fontsize=7, color="#444444")
    b.set_xlabel("Cement received, Jan 2022-Aug 2026 (Mt)")
    b.tick_params(axis="y", labelsize=7)
    b.set_ylim(-0.7, len(m) - 0.3)
    b.grid(axis="y", visible=False)
    b.set_title("(b) Cement goods-shed markets", loc="left")
    from matplotlib.patches import Patch
    b.legend(handles=[Patch(color=BLUE, label="\u2265 2 origins with \u2265 5 % share"),
                      Patch(facecolor=GRAY, hatch="////", edgecolor="white", label="one dominant origin"),
                      Patch(color=VERMILLION, label="CED (P1 market)")],
             loc="lower right", fontsize=7)
    b.text(0.99, 0.27, "number = origins with \u2265 5 % share", transform=b.transAxes, ha="right",
           fontsize=7, color="#444444")
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, f"fig_p0_pareto.{ext}"), metadata={"CreationDate": None} if ext == "pdf" else None)
    print("-> results/part2/fig_p0_pareto.pdf/.png")


if __name__ == "__main__":
    main()
