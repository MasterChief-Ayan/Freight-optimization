"""P7 step B (coal) diagnostic, run AFTER the frozen coal run stopped in P5 (docs/P7_PREREGISTRATION.md section 10).

Why P5 found no line count that keeps MTPS stable at its busiest month. Uses part2/p5_goods_shed.py as it is; the
only change is a local wrapper that sets rtsim's shunting_locos (default 1) to 2 for the last rows. Not a result
layer: it explains a stop.

Output: results/part2_coal_mtps14/P7_diag_p5_capacity.csv
Run:    PART2_CASE=coal_mtps14 python3 experiments/p7_coal_diagnostics.py
"""
import os
import sys
from dataclasses import replace

os.environ.setdefault("PART2_CASE", "coal_mtps14")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import json  # noqa: E402

import pandas as pd  # noqa: E402

import part2.p4_reassignment as P4  # noqa: E402
import part2.p5_goods_shed as P5  # noqa: E402
from part2.case import out, rows  # noqa: E402
from tools.od_table import clean_register  # noqa: E402


def rates():
    """Average and busiest-month rake-equivalents per day per plant, exactly as P5's main() computes them."""
    S1 = json.load(open(out("P1_summary.json")))
    od = P4.load(S1)[5]
    c = rows(clean_register())
    c = c[c.to.isin(od.to.unique())].copy()
    c["re"] = c.wagons / float(P5.WAGONS)
    c["month"] = c.rr_date.dt.to_period("M")
    return pd.DataFrame({"avg": c.groupby("to").re.sum() / P5.DAYS,
                         "peak": c.groupby(["to", "month"]).re.sum().groupby(level=0).max() / 30.4})


def main():
    r = rates()
    orig = P5.profile

    def two_locos(L, lam, rate, pkg):
        c, s = orig(L, lam, rate, pkg)
        return replace(c, resources=replace(c.resources, shunting_locos=2)), s

    rate = P5.RATE_GRID[0]                     # coal: 900 t/h, the only grid value (inputs/coal_mtps14.json)
    pts = [(12, 12.0, "today", 1), (24, 13.5, "today", 1), (12, 11.5, "A", 1), (12, 12.5, "A", 1),
           (12, 13.5, "A", 1), (12, 14.0, "A", 1), (12, 13.5, "today", 2), (12, 14.0, "today", 2),
           (6, 13.5, "today", 2)]
    res = []
    for L, lam, pkg, locos in pts:
        P5.profile = two_locos if locos == 2 else orig
        s = P5.summarise((L, lam, rate, pkg), P5.evaluate((L, lam, rate, pkg)))
        res.append(dict(lines=L, shunting_locos=locos, package=pkg, lam=lam, stable=s["stable"],
                        wait_h=round(s["wait_h"], 2), throughput=round(s["throughput"], 2),
                        detention_h=round(s["detention_h"], 2)))
        print(res[-1], flush=True)
    P5.profile = orig
    d = pd.DataFrame(res)
    d["mtps_avg"] = round(float(r.loc["MTPS", "avg"]), 2)
    d["mtps_busiest_month"] = round(float(r.loc["MTPS", "peak"]), 2)
    d.to_csv(out("P7_diag_p5_capacity.csv"), index=False)
    print(r.sort_values("peak", ascending=False).round(2).to_string())


if __name__ == "__main__":
    main()
