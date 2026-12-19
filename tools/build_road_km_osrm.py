"""
tools/build_road_km_osrm.py  -  road km by OSRM for the P1 frozen rerun (claim ledger v7, 19-Dec-2026).

Scope (fixed before the measurement, docs/P1_V1_PREREGISTRATION.md): every rate-valid cement OD in a non-metro market
with charged rail lead 100-500 km (100 <= km_median < 500) whose two ends are located in the P0 station master
(gc_km present, not grade X, not flagged by the P0 location check). The rest of the scope keeps the v6 rule.

Measurement: one request to the OSRM table service on the public demo server (driving profile, OpenStreetMap data),
sources = the scope's origins, destinations = its destinations, annotations=distance. The raw answer is kept outside
git (data/processed/, with the station points); only the distances per OD are committed.

    python tools/build_road_km_osrm.py data/processed/osrm_table_20261219.json

Output: data/part2/road_km_osrm.csv (from, to, road_km, source, retrieved). No coordinates.
Road distances (c) OpenStreetMap contributors, ODbL (data/part2/README.md).
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_CSV = os.path.join(ROOT, "data", "part2", "road_km_osrm.csv")
LEAD = (100.0, 500.0)


def scope_ods():
    """V1 cement ODs in the OSRM scope (non-metro, 100 <= rail km < 500, both ends located)."""
    c = pd.read_csv(os.path.join(ROOT, "results", "part2", "P0_cement_ods.csv")).dropna(subset=["rs_per_t"])
    mt = pd.read_csv(os.path.join(ROOT, "data", "part2", "market_type.csv"))
    c = c.merge(mt[["code", "market_type"]], left_on="to", right_on="code", how="left")
    s = c[(c.market_type == "non-metro") & (c.km_median >= LEAD[0]) & (c.km_median < LEAD[1])]
    located = s.gc_km.notna() & ~s.geo_violation.fillna(False).astype(bool)
    return s, located


def main(raw):
    j = json.load(open(raw))
    M = np.array(j["distances_m"], float)
    oi = {k: i for i, k in enumerate(j["origins"])}
    di = {k: i for i, k in enumerate(j["dests"])}
    s, located = scope_ods()
    rows = []
    for o in s[located].itertuples():
        d = M[oi[o.frm], di[o.to]] if o.frm in oi and o.to in di else np.nan
        if np.isfinite(d) and d > 0:
            rows.append(dict(**{"from": o.frm, "to": o.to}, road_km=round(d / 1000.0, 1),
                             source="OSRM table, router.project-osrm.org, driving, OpenStreetMap data",
                             retrieved=j["retrieved"]))
    out = pd.DataFrame(rows).sort_values(["from", "to"])
    out.to_csv(OUT_CSV, index=False)
    print(f"{len(out)} of {int(located.sum())} located scope ODs measured ({len(s)} in scope); -> {OUT_CSV}")


if __name__ == "__main__":
    main(sys.argv[1])
