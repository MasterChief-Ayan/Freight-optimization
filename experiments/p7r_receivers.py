"""P7R reporting table (docs/P7R_PREREGISTRATION.md section 3): the coal cluster by receiver type.

Power stations = destinations whose consignee is a power utility by code reading (grade B): DVC or NTPC carrying
>= 99 % of the destination's coal tonnes. For them the road alternative and V1 are NOT APPLICABLE (receiving
infrastructure and volume, E49); for the other destinations road stays "direction only" context.
Reads the register (REGISTER) and the coal P2 OD table; no pipeline code.

Output: results/part2_coal_mtps14/P7R_receivers.csv
Run:    PART2_CASE=coal_mtps14 python3 experiments/p7r_receivers.py   (after the coal run)
"""
import os
import sys

os.environ.setdefault("PART2_CASE", "coal_mtps14")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import pandas as pd  # noqa: E402

from part2.case import out, rows  # noqa: E402
from tools.od_table import clean_register  # noqa: E402

POWER_CONSIGNEES = ("DVC", "NTPC")       # code reading (grade B): Damodar Valley Corporation, NTPC Ltd


def main():
    c = rows(clean_register())
    share = (c[c["CNSG CODE"].isin(POWER_CONSIGNEES)].groupby("to").tonnes.sum()
             / c.groupby("to").tonnes.sum()).reindex(c.to.unique()).fillna(0.0)
    power = set(share[share >= 0.99].index)
    od = pd.read_csv(out("P2_od_costs.csv"))
    od["receiver"] = ["power station (DVC, NTPC)" if t in power else "other" for t in od.to]
    T = od.tonnes.sum()
    tab = (od.assign(rail_t=od.tonnes * od.rail_cheaper_p2)
           .groupby("receiver").agg(destinations=("to", "nunique"), ods=("to", "size"), tonnes=("tonnes", "sum"),
                                    rail_t=("rail_t", "sum"))
           .reset_index())
    tab["tonnes_mt"] = (tab.tonnes / 1e6).round(3)
    tab["share_of_tonnes"] = (tab.tonnes / T).round(4)
    tab["p2_rail_cheaper_share"] = (tab.rail_t / tab.tonnes).round(4)
    tab["road_and_v1"] = ["NOT APPLICABLE" if r.startswith("power") else "direction only (context)"
                          for r in tab.receiver]
    tab["destinations_list"] = [" ".join(sorted(od.to[od.receiver == r].unique())) for r in tab.receiver]
    tab = tab.drop(columns=["tonnes", "rail_t"])
    tab.to_csv(out("P7R_receivers.csv"), index=False)
    print(tab.to_string(index=False))


if __name__ == "__main__":
    main()
