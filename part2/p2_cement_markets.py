"""
part2/p2_cement_markets.py  -  Part II layer P2: door-to-door cost over all 27 ER cement goods-shed markets.

Model: the P1 v9 model at its base setting (part2/cost.py; part2/p1_jbct_ced.Model). This is the final P1 round,
claim ledger v9, docs/P1B_V9_PREREGISTRATION.md.
    rail = W_a + F + transfer + W_b + city leg      (first mile T1 = 0: cement loads at plant sidings, ASSUMED)
    road = long haul (non-metro, direct)  |  long haul + depot transfer + city leg (Kolkata, via depot)
Inputs:
  - city leg: 20 km by an 80/20 small/medium truck mix;
  - transfer: CWC Dankuni, 182 Rs/t;
  - long haul: East band rates (NCAER classes below 200 km);
  - road km as in P1 (OSRM where measured, else the v6 rule);
  - rail freight per OD from the register (definition D1).
Population: the 427 rate-valid cement ODs of P0/P1 (26.9 Mt, Jan 2022 - Aug 2026).

Reporting rule (Ayan, 19-Dec-2026; claim ledger v9). Three groups are reported separately:
  - Kolkata (CED, NACC);
  - non-metro, rail lead >= 300 km;
  - non-metro, rail lead < 300 km.
A group whose V1 fails in P1 v9 (results/part2/P1_summary.json, frozen_rule_v9.groups) is reported as
"direction only"; the others are "finding" (shares and rankings, never exact rupees, because inputs are partly
ASSUMED).
V1 vs V2 is reported as a finding, not a defect (Ayan, 19-Dec-2026 16:40):
  - V1 rests on real ER flows; V2 rests on general all-India statements that are not ER-specific.
  - Below ~300 km in non-metro markets the model puts rail and road near cost parity (+/- 15 % of the road cost,
    the lower end of the rail discount shippers asked for at equal quality in E13), where non-cost factors (sidings,
    dealer networks, rake contracts; H8) likely decide the mode.

Claims tested here, first pass (P3 adds the input ranges):
  C1  share of tonnes whose ends (W_a + transfer + W_b + city leg) >= the rail line haul F;
  C2  rail minus road per OD, and the break-even lead of each group (from P1_breakeven.csv).

    python part2/p2_cement_markets.py        (needs the P1 outputs; ~2 s)

Outputs (results/part2/): P2_od_costs.csv, P2_markets.csv (one row per market and group, ranked within the
  group by rail advantage), P2_groups.csv, P2_summary.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import part2.p1_jbct_ced as P1  # noqa: E402
from part2.case import CASE, TAG, path, out  # noqa: E402

P2C = CASE["p2"]
FINDING, DIRECTION = "finding", "direction only"
PARITY_BAND = P2C["parity_band"]   # |rail - road| <= band x road cost: "near parity" (cement: CITED E13, 15 %: rail
                     # needed a 15-30 % discount at road-equal quality, Delhi-Bombay 1998; a reading aid, not a rule)
MTYPES = list(dict.fromkeys(g[1] for g in P1.GROUP_RULES))     # market types of the reporting groups, in order


def wavg(x, w):
    return float(np.average(x, weights=w))


def rail_cheaper_intervals(cx, rail_cheaper_at_start):
    """P7R R3: lead intervals [from, to] (km) where rail is cheaper than road, from the ordered crossings
    [(km, "rail cheaper beyond" | "road cheaper beyond"), ...]. from None = from the start of the lead grid;
    to None = rail still cheaper at the end of the grid. Used where the curves cross more than once (coal)."""
    iv, lo, cheaper = [], None, rail_cheaper_at_start
    for km, kind in cx:
        if kind == "rail cheaper beyond":
            lo, cheaper = km, True
        else:
            iv.append([lo, km])
            lo, cheaper = None, False
    if cheaper:
        iv.append([lo, None])
    return iv


def fmt_intervals(iv):
    """Readable form of rail_cheaper_intervals(): '285-721 km', 'beyond 165 km', 'up to 96 km'."""
    if not iv:
        return "no lead"
    part = []
    for a, b in iv:
        part.append("every lead" if a is None and b is None else f"up to {b:.0f} km" if a is None
                    else f"beyond {a:.0f} km" if b is None else f"{a:.0f}-{b:.0f} km")
    return " and ".join(part)


def main():
    S1 = json.load(open(out("P1_summary.json")))
    g9 = S1["frozen_rule_v9"]["groups"]
    od = pd.read_csv(out("P1_v1_road_km.csv"))
    p0 = pd.read_csv(out("P0_{tag}_ods.csv"))[["frm", "to", "consignor", "firm", "rrs"]]
    od = od.merge(p0, on=["frm", "to"], how="left", validate="one_to_one")
    mt = pd.read_csv(path(CASE["files"]["market_type"]))
    be = pd.read_csv(out("P1_breakeven.csv"))

    W_a, W_b = S1["W_a"], S1["W_b_levels"]["mid"]
    H = S1["handling_levels"]["base"]
    m = P1.Model(W_a + W_b, H)                                   # v9 base: East, fleet average, 20 km, 80/20 mix
    rail, road = m.costs(od.rs_per_t.values, od.road_km.values, od.market_type.values)
    city = m.city(True)
    od["W_a"], od["transfer"], od["W_b"], od["city_leg"] = W_a, H, W_b, city
    od["ends"] = W_a + H + W_b + city
    od["ends_over_line_haul"] = od.ends / od.rs_per_t
    od["c1_ends_ge_line_haul"] = od.ends >= od.rs_per_t
    od["C_rail"], od["C_road"] = rail, road
    od["rail_minus_road"] = rail - road
    od["road_alternative"] = np.where(od.market_type == "metro", "via depot", "direct")
    od["rail_cheaper_p2"] = rail < road
    od["near_parity"] = np.abs(rail - road) <= PARITY_BAND * road
    od["group"] = P1.assign_groups(od.market_type, od.km_median)
    od["status"] = [FINDING if g9[g]["passes_v1"] else DIRECTION for g in od.group]
    od = od.merge(mt[["code", "name"]].rename(columns={"code": "to", "name": "market"}), on="to", how="left")
    T = od.tonnes.sum()

    # ---------------------------------------------------------------- groups
    stable, ivs = {}, {}
    for typ in MTYPES:
        r = be[(be.schedule == P1.SCHEDULE_BASE) & (be.truck == P1.CLASS_BASE) & (be.d_km == P1.D_BASE)
               & (be.market_type == typ)].iloc[0]
        cx = [(float(t.split(" ")[0]), t[t.index("(") + 1:t.rindex(")")]) for t in str(r.crossings_km).split(";")
              if "cheaper beyond" in t]
        # P7R R3: a single break-even only where the LAST crossing is to rail (rail stays cheaper beyond it);
        # where road becomes cheaper again (coal), there is none and the rail-cheaper intervals are reported
        stable[typ] = cx[-1][0] if cx and cx[-1][1] == "rail cheaper beyond" else None
        start = cx[0][1] == "road cheaper beyond" if cx else bool(r.first_rail_cheaper_km == 0)
        ivs[typ] = rail_cheaper_intervals(cx, start)
    grows = []
    gtype = {g[0]: g[1] for g in P1.GROUP_RULES}
    for gname in P1.GROUPS + ("all",):
        g = od if gname == "all" else od[od.group == gname]
        if not len(g):                                          # a group with no OD in this case
            continue
        w = g.tonnes
        grows.append(dict(
            group=gname, ods=len(g), markets=g.to.nunique(), tonnes_mt=w.sum() / 1e6, tonnes_share=w.sum() / T,
            status="mixed" if gname == "all" else g.status.iloc[0],
            v1_in_sample=g9[gname]["v1_in_sample"], v1_out_of_sample=g9[gname]["v1_out_of_sample"],
            lead_km_tw=wavg(g.km_median, w), F_tw=wavg(g.rs_per_t, w), ends=float(g.ends.iloc[0]),
            ends_over_line_haul_tw=wavg(g.ends_over_line_haul, w),
            c1_share_ends_ge_line_haul=float(w[g.c1_ends_ge_line_haul].sum() / w.sum()),
            rail_cheaper_share=float(w[g.rail_cheaper_p2].sum() / w.sum()),
            near_parity_share=float(w[g.near_parity].sum() / w.sum()),
            rail_minus_road_tw=wavg(g.rail_minus_road, w),
            rail_minus_road_p25=float(np.percentile(g.rail_minus_road, 25)),
            rail_minus_road_p75=float(np.percentile(g.rail_minus_road, 75)),
            break_even_lead_km=stable[gtype[gname]] if gname != "all" else None))
    groups = pd.DataFrame(grows)

    # ---------------------------------------------------------------- markets, one row per market and group
    mrows = []
    for (to, gname), g in od.groupby(["to", "group"]):
        w = g.tonnes
        mrows.append(dict(
            group=gname, status=g.status.iloc[0], to=to, market=g.market.iloc[0], market_type=g.market_type.iloc[0],
            ods=len(g), origins=g.frm.nunique(), consignors=g.consignor.nunique(), tonnes_mt=w.sum() / 1e6,
            share_of_market_tonnes=float(w.sum() / od.tonnes[od.to == to].sum()),
            lead_km_tw=wavg(g.km_median, w), F_tw=wavg(g.rs_per_t, w), C_rail_tw=wavg(g.C_rail, w),
            C_road_tw=wavg(g.C_road, w), rail_minus_road_tw=wavg(g.rail_minus_road, w),
            rail_cheaper_share=float(w[g.rail_cheaper_p2].sum() / w.sum()),
            near_parity_share=float(w[g.near_parity].sum() / w.sum()),
            c1_share_ends_ge_line_haul=float(w[g.c1_ends_ge_line_haul].sum() / w.sum())))
    markets = pd.DataFrame(mrows)
    markets["group"] = pd.Categorical(markets.group, P1.GROUPS, ordered=True)
    markets = markets.sort_values(["group", "rail_minus_road_tw"]).reset_index(drop=True)
    markets.insert(1, "rank_in_group", markets.groupby("group", observed=True).cumcount() + 1)
    markets["group"] = markets.group.astype(str)

    # ---------------------------------------------------------------- summary
    NT = P2C["notes"]
    S = dict(
        layer="P2", model=NT["model"],
        p1_verdict=S1["frozen_rule_v9"]["verdict"],
        v1_v2_finding=dict(
            **(NT["v1_v2_finding"] or {}),
            near_parity_share={r.group: round(r.near_parity_share, 3) for r in groups.itertuples()},
            parity_band=NT["parity_band"]),
        p1_note=NT["p1_note"].format(be=stable, iv={t: fmt_intervals(v) for t, v in ivs.items()}),
        setting=dict(d_km=S1["base"]["d_km"], city_rate=S1["base"]["city_rate"], transfer=H, W_a=round(W_a, 3),
                     W_b=round(W_b, 3), schedule=P1.SCHEDULE_BASE, truck=P1.CLASS_BASE, T1=NT["T1"]),
        population=dict(ods=len(od), markets=od.to.nunique(), tonnes_mt=round(T / 1e6, 3),
                        period="register Jan 2022 - Aug 2026"),
        ends_rs_t=round(float(od.ends.iloc[0]), 2),
        c1=dict(share_all=round(float(od.tonnes[od.c1_ends_ge_line_haul].sum() / T), 3),
                by_group={r.group: round(r.c1_share_ends_ge_line_haul, 3) for r in groups.itertuples()},
                threshold_lead_km=round(float((od.ends.iloc[0] - S1["fit"]["a"]) / S1["fit"]["b"]), 0),
                note="ends are the same for every OD in the base setting, so C1 holds where F <= ends, i.e. below the "
                     "lead given by the register freight fit"),
        c2=dict(break_even_lead_km={P2C["break_even_labels"][t]: stable[t] for t in MTYPES},
                rail_cheaper_share={r.group: round(r.rail_cheaper_share, 3) for r in groups.itertuples()},
                rail_cheaper_intervals_km={P2C["break_even_labels"][t]: ivs[t] for t in MTYPES}),
        groups={r.group: dict(status=r.status, ods=r.ods, markets=r.markets, tonnes_mt=round(r.tonnes_mt, 3),
                              rail_minus_road_tw=round(r.rail_minus_road_tw, 1),
                              ends_over_line_haul_tw=round(r.ends_over_line_haul_tw, 3))
                for r in groups.itertuples()},
        freight_outliers=dict(rule=f"register freight > 3 x the {TAG} freight fit at the OD's lead (kept as charged, D1)",
                              ods=od[od.rs_per_t > 3 * (S1["fit"]["a"] + S1["fit"]["b"] * od.km_median)][
                                  ["frm", "to", "km_median", "rrs", "tonnes", "rs_per_t"]].round(1).values.tolist()),
        market_group_rows={k: int(v) for k, v in markets.group.value_counts().items()},
        top5_rail_advantage_by_group={gn: markets[markets.group == gn].head(5)[["to", "rail_minus_road_tw",
                                                                                 "tonnes_mt"]].round(2).values.tolist()
                                      for gn in P1.GROUPS if gn in set(markets.group)},
    )
    cols = ["frm", "to", "market", "consignor", "firm", "group", "status", "market_type", "road_alternative",
            "km_median", "road_km", "road_basis", "rrs", "tonnes", "rs_per_t", "W_a", "transfer", "W_b", "city_leg",
            "ends", "ends_over_line_haul", "c1_ends_ge_line_haul", "C_rail", "C_road", "rail_minus_road",
            "rail_cheaper_p2", "near_parity"]
    od[cols].sort_values(["to", "frm"]).round(6).to_csv(out("P2_od_costs.csv"), index=False)
    markets.round(6).to_csv(out("P2_markets.csv"), index=False)
    groups.round(6).to_csv(out("P2_groups.csv"), index=False)
    json.dump(S, open(out("P2_summary.json"), "w"), indent=1, default=float)

    print(f"P2: {len(od)} ODs, {od.to.nunique()} markets, {T / 1e6:.2f} Mt; ends {S['ends_rs_t']} Rs/t")
    print(groups.round(3).to_string(index=False))
    print(markets[["group", "rank_in_group", "to", "status", "tonnes_mt", "lead_km_tw", "rail_minus_road_tw",
                   "rail_cheaper_share", "c1_share_ends_ge_line_haul"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
