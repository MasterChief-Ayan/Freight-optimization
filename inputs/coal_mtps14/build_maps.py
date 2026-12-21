"""
inputs/coal_mtps14/build_maps.py  -  builds the map files of the P7 coal case from the register (inputs only).

    python inputs/coal_mtps14/build_maps.py      (needs data/raw for the register)

Writes, next to this file:
  firm_map.csv       one row per (TRFC TYPE, CNSR CODE, CNSG CODE) of the cluster's coal RRs -> firm (P7 section 8):
                       GC  "GC|<company>"            re-assignment only between origins of the same coal company
                       PC  "PC|<company>><owner>"    captive / private coal only to plants of the same owner
                                                     (owner = consignee), and only from the same company
                       GG  "GG|<consignor>"          coal moved as general goods stays with its consignor
                     company = ECL/BCCL/CCL/MCL/SECL decoded from the consignor code (ECF -> ECL, MCFL -> MCL; Part I
                     decoding, tools/rr_register.py TRAFFIC_TYPE, grade B); any other code is its own company
  group_map.csv      firm -> group: the Coal India subsidiaries' firms pooled into "Coal India" (opened source: MoC
                     Annual Report 2023-24 ch. 8, CIL's wholly owned subsidiaries); every other firm is its own group
  consignor_map.csv  consignor code -> name, grade, basis (P0 grading)
  market_type.csv    the 14 plants: road delivery direct to the plant (non-metro rule), ASSUMED
"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from tools.od_table import clean_register  # noqa: E402

PLANTS = ["MTPS", "FSTP", "DSTP", "DSEY", "DCOP", "MMMT", "SSPL", "MSSL", "BCME", "DGR", "DGTP", "TRTS", "NLCP", "DMGS"]
COMPANY = {"ECF": "ECL", "BCCL": "BCCL", "CCL": "CCL", "MCFL": "MCL", "SECL": "SECL"}
CIL = {"ECL", "BCCL", "CCL", "MCL", "SECL"}
DECODE_BASIS = ("Part I decoding of the register (tools/rr_register.py TRAFFIC_TYPE, grade B): GC consignors are "
                "the Coal India subsidiaries ECL/BCCL/CCL/MCL")
NAMES = {"ECF": ("Eastern Coalfields Ltd (ECL)", "B", DECODE_BASIS + "; ECF read as ECL"),
         "BCCL": ("Bharat Coking Coal Ltd (BCCL)", "B", DECODE_BASIS),
         "CCL": ("Central Coalfields Ltd (CCL)", "B", DECODE_BASIS),
         "MCFL": ("Mahanadi Coalfields Ltd (MCL)", "B", DECODE_BASIS + "; MCFL read as MCL"),
         "SECL": ("South Eastern Coalfields Ltd (SECL)", "B", "code equals the company's abbreviation"),
         "DVC": ("Damodar Valley Corporation (DVC)", "B", "consignee DVC on every MTPS RR (MTPS = DVC Mejia); "
                 "consignor DVC = DVC's own mines and loading points (PC: consignor = consignee family, Part I)"),
         "SAIL": ("Steel Authority of India Ltd (SAIL)", "B", "consignor = consignee SAIL on PC coal to DSEY and BCME "
                  "(Part I PC decoding: SAIL among the captive consignors)"),
         "NTPC": ("NTPC Ltd", "B", "consignor = consignee NTPC on PC coal to FSTP (Part I PC decoding)")}


def main():
    d = clean_register()
    c = d[(d.group == "COAL") & d.to.isin(PLANTS)].copy()
    k = c[["TRFC TYPE", "CNSR CODE", "CNSG CODE"]].astype(str)
    fm = k.drop_duplicates().sort_values(["TRFC TYPE", "CNSR CODE", "CNSG CODE"]).reset_index(drop=True)
    comp = fm["CNSR CODE"].map(lambda x: COMPANY.get(x, x))
    fm["company"] = comp
    fm["owner"] = fm["CNSG CODE"]
    fm["firm"] = [f"GC|{co}" if t == "GC" else (f"PC|{co}>{ow}" if t == "PC" else f"GG|{cn}")
                  for t, co, ow, cn in zip(fm["TRFC TYPE"], comp, fm["CNSG CODE"], fm["CNSR CODE"])]
    fm["basis"] = [("GC: same coal company (user constraint 1, 21-Dec-2026)" if t == "GC" else
                    "PC: same company and same owner (user constraints 1 and 2, 21-Dec-2026)" if t == "PC" else
                    "GG: coal moved as general goods kept with its consignor (ASSUMED)") for t in fm["TRFC TYPE"]]
    fm.to_csv(os.path.join(HERE, "firm_map.csv"), index=False)

    firms = fm.drop_duplicates("firm")[["firm", "TRFC TYPE", "company", "owner"]]
    grp = [("GC|Coal India" if t == "GC" and co in CIL else f"PC|Coal India>{ow}" if t == "PC" and co in CIL else f)
           for f, t, co, ow in zip(firms.firm, firms["TRFC TYPE"], firms.company, firms.owner)]
    src = ("CITED: MoC Annual Report 2023-24 ch. 8 (coal.gov.in): ECL, BCCL, CCL, SECL and MCL are wholly owned "
           "subsidiaries of Coal India Ltd; pooled for W-group only, which goes beyond the same-company constraint")
    gm = pd.DataFrame(dict(code=firms.firm.values, group=grp, member_from="1900-01-01", member_to="2099-12-31",
                           grade=["A" if g != f else "B" for g, f in zip(grp, firms.firm)],
                           basis=[src if g != f else "own group (no common ownership sourced)" for g, f in
                                  zip(grp, firms.firm)]))
    gm.to_csv(os.path.join(HERE, "group_map.csv"), index=False)

    codes = sorted(c["CNSR CODE"].astype(str).unique())
    cm = pd.DataFrame([dict(code=x, firm=NAMES.get(x, (x, "C", ""))[0], grade=NAMES.get(x, (x, "C", ""))[1],
                            basis=NAMES.get(x, (x, "C", "code as in the register; name not sourced"))[2]
                            or "code as in the register; name not sourced", costdata_firm="") for x in codes])
    cm.to_csv(os.path.join(HERE, "consignor_map.csv"), index=False)

    cons = c.groupby("to")["CNSG CODE"].agg(lambda s: s.value_counts().index[0])
    mt = pd.DataFrame(dict(code=PLANTS, name=[f"{p} (main consignee {cons[p]})" for p in PLANTS],
                           market_type="non-metro", road_alternative="direct",
                           basis="plant or plant-serving terminal: a road delivery goes direct to it (no city-entry "
                                 "rule known); the code is the register's station code",
                           tag="ASSUMED"))
    mt.to_csv(os.path.join(HERE, "market_type.csv"), index=False)
    print(f"{len(fm)} firm keys -> {fm.firm.nunique()} firms -> {gm.group.nunique()} groups; {len(cm)} consignor codes "
          f"({(cm.grade != 'C').sum()} graded A/B); {len(mt)} plants")


if __name__ == "__main__":
    main()
