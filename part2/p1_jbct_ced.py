"""
part2/p1_jbct_ced.py  -  Part II layer P1: door-to-door cost of Nuvoco cement, JBCT (Jojobera siding) -> CED
(Cossipore Road goods shed, Kolkata) -> customer 30/40/50 km away, rail chain vs road only.

Question: per tonne, which mode is cheaper door-to-door, which items decide it, and where are the break-evens
(rail lead, last-mile km, road cost per t-km)? Truck size is a sensitivity (Ayan, 19-Dec-2026).

    python part2/p1_jbct_ced.py          (needs data/raw for the register; ~1 min)

Inputs (tags in part2/cost.py):
  REGISTER  pair freight (D1) and its charge heads, t/wagon; cement freight-vs-lead fit from P0_cement_ods.csv
  COSTDATA  Nuvoco (F02, grade A): terminal handling 190, last mile 536, first mile 0, common items;
            grade-A ranges for the one-at-a-time table; last-mile slope from the per-km rows
  RTSIM     loading-siding demurrage per tonne, bagged cement (results/layer6_C1_commodity_baseline.csv)
  RULE      unloading free time 9 h, removal free time 12 h, graded demurrage (rtsim.accounting)
  CITED     road cost per t-km by truck class (E19, E24, E25), unloading detention (E23)
  ASSUMED   midpoint detention; wharfage 0; depot handling = goods-shed handling (variant R2);
            road km of other leads = (road / rail km of this pair) x rail lead
Outputs: results/part2/P1_cost_items.csv, P1_scenarios.csv, P1_oat.csv, P1_breakeven.csv, P1_summary.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from part2.cost import (ROAD_RATES, ROAD_BASE, TRUCK_SIZE_CLASSES, LAST_MILE_SLOPES, SLOPE_BASE,  # noqa: E402
                        UNLOAD_FREE_H, REMOVAL_FREE_H, UNLOAD_DETENTION_H, D0_KM, Input,
                        last_mile, unload_demurrage_per_t, rail_cost, road_cost, breakeven_lead)

OUT = os.path.join(ROOT, "results", "part2")
COSTDATA = os.path.join(ROOT, "results", "costdata", "CostData_Standardized.xlsx")
ORIGIN, DEST, FIRM_ID = "JBCT", "CED", "F02"
D_KM = (30.0, 40.0, 50.0)


# ------------------------------------------------------------------------------------------------ inputs
def register_pair():
    from tools.od_table import clean_register
    from tools.rr_register import CHARGE_HEADS
    d = clean_register()
    x = d[(d.frm == ORIGIN) & (d.to == DEST)]
    v = x[x.rate_ok]
    t = v.tonnes.sum()
    heads = {}
    for code, (name, cat, *_rest) in CHARGE_HEADS.items():
        col = f"OTHER CHARGE {code}"
        if col in v and v[col].sum() != 0:
            heads[f"{code} ({name})"] = (cat, v[col].sum() / t)
    basic = v["BASIC FRGT"].sum() / t
    other_total = v["OTHER CHARGE TOTAL"].sum() / t
    rebate = v["REBATE TOTAL"].sum() / t
    return dict(rrs=len(x), rrs_rate_valid=len(v), tonnes=float(x.tonnes.sum()), F=v.freight.sum() / t,
                basic=basic, other_total=other_total, rebate=rebate, heads=heads,
                other_uncategorised=other_total - sum(h[1] for h in heads.values()),
                gst=v["GST DETAILS TOTL GST"].sum() / t, t_per_wagon=v.tonnes.sum() / v.wagons.sum(),
                km=float(v.km.median()), wagons_median=float(x.wagons.median()),
                busy_season_share=float((v["OTHER CHARGE DPO"] > 0).mean()),
                identity_max_err=float((v["BASIC FRGT"] + v["OTHER CHARGE TOTAL"] - v["REBATE TOTAL"]
                                        - v["TOTAL FRGT"]).abs().max()))


def cement_freight_fit():
    """Tonne-weighted least squares F = a + b x km over the P0 cement ODs (REGISTER, definition D1)."""
    c = pd.read_csv(os.path.join(OUT, "P0_cement_ods.csv")).dropna(subset=["rs_per_t"])
    w = np.sqrt(c.tonnes.values)
    X = np.c_[np.ones(len(c)), c.km_median.values]
    a, b = np.linalg.lstsq(X * w[:, None], c.rs_per_t.values * w, rcond=None)[0]
    pred = a + b * c.km_median
    mean = np.average(c.rs_per_t, weights=c.tonnes)
    r2 = 1 - np.sum(c.tonnes * (c.rs_per_t - pred) ** 2) / np.sum(c.tonnes * (c.rs_per_t - mean) ** 2)
    return dict(a=float(a), b=float(b), r2=float(r2), n_ods=len(c), tonnes_mt=float(c.tonnes.sum() / 1e6),
                max_km=float(c.km_median.max()))


def costdata():
    f = pd.read_excel(COSTDATA, "Firms_Standardized", header=4)
    r = f[f["Firm ID"] == FIRM_ID].iloc[0]
    p = pd.read_excel(COSTDATA, "Parameter_Ranges", header=3).dropna(subset=["Basis (rows used)"])

    def rng(name):
        q = p[(p.Parameter == name) & (p["Basis (rows used)"] == "grade A firms")].iloc[0]
        return dict(min=float(q.Min), median=float(q.Median), max=float(q.Max))
    col = lambda k: float(r[k])  # noqa: E731
    return dict(
        firm=r["Firm (as received)"], grade=r["Quality grade (A/B/C)"],
        H_b=col("Handling at railway terminal (Rs/t as stated)"),
        T2=col("Last mile: destination station -> final destination (Rs/t as stated)"),
        T1=col("First mile: factory -> railway terminal (Rs/t as stated)"),
        packing=col("Packing (Rs/t as stated)"), loading=col("Loading at origin (Rs/t as stated)"),
        unloading=col("Unloading at destination (Rs/t as stated)"),
        warehousing=col("Warehousing / storage in transit (Rs/t as stated)"),
        insurance=col("Insurance (Rs/t as stated)"), other=col("Other logistics costs (Rs/t as stated)"),
        road_part_combined=col("Road part as stated (Rs/t)"), road_only_total=col("Total cost, road only (Rs/t)"),
        rail_estimate_total=col("Estimated total cost if by rail (Rs/t)"),
        rng_H=rng("Handling at railway terminal"),
        rng_T2=rng("Last mile (destination station -> final destination)"))


def rtsim_loading_demurrage():
    l6 = pd.read_csv(os.path.join(ROOT, "results", "layer6_C1_commodity_baseline.csv"))
    row = l6[l6.commodity.str.startswith("CEMENT")].iloc[0]
    return dict(per_t=float(row.demurrage_per_rake / row.t_per_rake), per_rake=float(row.demurrage_per_rake),
                t_per_rake=float(row.t_per_rake), detention_h=float(row.detention_h),
                free_time_h=float(row.free_time_h), commodity=row.commodity)


# ------------------------------------------------------------------------------------------------ model
def main():
    R = register_pair()
    fit = cement_freight_fit()
    CD = costdata()
    RT = rtsim_loading_demurrage()
    rk = pd.read_csv(os.path.join(ROOT, "data", "part2", "road_km.csv"))
    rk = rk[(rk["from"] == ORIGIN) & (rk["to"] == DEST)].iloc[0]
    D_road = float(rk.road_km)
    k_ratio = D_road / R["km"]

    W_b = {lvl: unload_demurrage_per_t(inp.value, UNLOAD_FREE_H.value, R["t_per_wagon"])
           for lvl, inp in UNLOAD_DETENTION_H.items()}

    I = {   # base inputs of the rail chain (Rs/t) and of the common items
        "T1": Input(CD["T1"], "COSTDATA", f"{FIRM_ID} first mile = 0; JBCT is the plant's own siding (REGISTER)"),
        "W_a": Input(RT["per_t"], "RTSIM", f"Part I Layer 6 {RT['commodity']}: demurrage Rs {RT['per_rake']:,.0f}"
                     f" per rake / {RT['t_per_rake']:,.0f} t (loading siding; manual 350 t/h ASSUMED in Part I)"),
        "F": Input(R["F"], "REGISTER", f"{ORIGIN}->{DEST} TOTAL FRGT / tonnes over {R['rrs_rate_valid']:,} "
                   f"rate-valid RRs (D1), excl. GST"),
        "H_b": Input(CD["H_b"], "COSTDATA", f"{FIRM_ID} handling at railway terminal (grade A)"),
        "W_b": Input(W_b["mid"], "RULE+CITED+ASSUMED",
                     "graded demurrage (rtsim.accounting, Rs 150/wagon/h base) for detention "
                     f"{UNLOAD_DETENTION_H['mid'].value:.2f} h (E23 midpoint) - free time 9 h (Board Corr. 47), "
                     f"/ {R['t_per_wagon']:.2f} t per wagon (REGISTER)"),
        "wharfage": Input(0.0, "ASSUMED", "goods cleared within the 12 h removal free time (Board Corr. 47)"),
        "T2": Input(CD["T2"], "COSTDATA", f"{FIRM_ID} last mile at {D0_KM:.0f} km (TA: last mile 30-50 km)"),
    }
    common = {
        "packing": Input(CD["packing"], "COSTDATA", f"{FIRM_ID} packing"),
        "loading at plant": Input(CD["loading"], "COSTDATA", f"{FIRM_ID} loading at origin"),
        "unloading at customer": Input(CD["unloading"], "COSTDATA", f"{FIRM_ID} unloading at destination"),
        "insurance": Input(CD["insurance"], "COSTDATA", f"{FIRM_ID} insurance"),
        "other logistics": Input(CD["other"], "COSTDATA", f"{FIRM_ID} other logistics costs (content not stated)"),
    }
    ends = lambda T2v, Wb=I["W_b"].value, H=I["H_b"].value: I["T1"].value + I["W_a"].value + H + Wb + T2v  # noqa

    # ---------------------------------------------------------------- 1. cost items (base: d 40 km, road average)
    rows = []
    for sym, name in [("T1", "first-mile truck"), ("W_a", "waiting at loading siding"), ("F", "rail freight"),
                      ("H_b", "handling at goods shed"), ("W_b", "demurrage at goods shed"),
                      ("wharfage", "wharfage at goods shed"), ("T2", "last-mile truck (40 km)")]:
        rows.append(dict(chain="rail", item=name, symbol=sym, rs_per_t=I[sym].value, tag=I[sym].tag,
                         source=I[sym].source))
    rows.append(dict(chain="rail freight detail", item="basic freight", symbol="F.basic", rs_per_t=R["basic"],
                     tag="REGISTER", source="BASIC FRGT / tonnes"))
    for h, (cat, val) in R["heads"].items():
        rows.append(dict(chain="rail freight detail", item=f"{cat}: {h}", symbol="F.other", rs_per_t=val,
                         tag="REGISTER", source="OTHER CHARGE head / tonnes (decoder tools/rr_register.py)"))
    if abs(R["other_uncategorised"]) > 1e-9:
        rows.append(dict(chain="rail freight detail", item="other charges not decoded", symbol="F.other",
                         rs_per_t=R["other_uncategorised"], tag="REGISTER", source="OTHER CHARGE TOTAL minus heads"))
    rows.append(dict(chain="rail freight detail", item="rebates", symbol="F.rebate", rs_per_t=-R["rebate"],
                     tag="REGISTER", source="REBATE TOTAL / tonnes"))
    rb = ROAD_RATES[ROAD_BASE]
    rows.append(dict(chain="road R1 direct", item=f"truck, {ROAD_BASE} x {D_road:.1f} km", symbol="C_road",
                     rs_per_t=rb.value * D_road, tag=rb.tag + "+CITED",
                     source=f"{rb.source}; road km {D_road:.1f} (OSRM, data/part2/road_km.csv)"))
    for name, inp in common.items():
        rows.append(dict(chain="common (both modes, not compared)", item=name, symbol="common", rs_per_t=inp.value,
                         tag=inp.tag, source=inp.source))
    rows.append(dict(chain="sensitivity (not in base)", item="warehousing in transit, rail only", symbol="WH",
                     rs_per_t=CD["warehousing"], tag="COSTDATA+ASSUMED",
                     source=f"{FIRM_ID} warehousing; ASSUMED to arise only in the rail chain"))
    rows.append(dict(chain="information (taxes excluded both sides)", item="GST on rail freight", symbol="GST",
                     rs_per_t=R["gst"], tag="REGISTER", source="GST DETAILS TOTL GST / tonnes"))
    items = pd.DataFrame(rows)
    C_rail_base = rail_cost(I["T1"].value, I["W_a"].value, I["F"].value, I["H_b"].value,
                            I["W_b"].value + I["wharfage"].value, I["T2"].value)
    C_road_base = road_cost(rb.value, D_road)

    # ---------------------------------------------------------------- 2. scenario grid
    sc = []
    for d in D_KM:
        for sname, slope in LAST_MILE_SLOPES.items():
            T2 = last_mile(d, I["T2"].value, slope.value)
            Cr = rail_cost(I["T1"].value, I["W_a"].value, I["F"].value, I["H_b"].value, I["W_b"].value, T2)
            for rname, rate in ROAD_RATES.items():
                for var, deltas in (("R1", (-d, 0.0, d)), ("R2", (0.0,))):
                    for delta in deltas:
                        Cd = road_cost(rate.value, D_road, var, delta, H_depot=I["H_b"].value, T2=T2)
                        sc.append(dict(d_km=d, lm_slope=sname, lm_rs_tkm=slope.value, road_class=rname,
                                       road_rs_tkm=rate.value, truck_size_class=rname in TRUCK_SIZE_CLASSES,
                                       variant=var, delta_km=delta, T1=I["T1"].value, W_a=I["W_a"].value,
                                       F=I["F"].value, H_b=I["H_b"].value, W_b=I["W_b"].value, T2=T2,
                                       C_rail=Cr, road_km=D_road + (delta if var == "R1" else 0.0), C_road=Cd,
                                       rail_minus_road=Cr - Cd, cheaper="rail" if Cr < Cd else "road"))
    sc = pd.DataFrame(sc)

    # ---------------------------------------------------------------- 3. one at a time around the base
    oat = []

    def add(inp, level, src, Cr, Cd=C_road_base):
        oat.append(dict(input=inp, level=level, source=src, C_rail=Cr, C_road=Cd, rail_minus_road=Cr - Cd))
    T2b = I["T2"].value
    for lvl, v in (("grade-A min", CD["rng_T2"]["min"]), ("grade-A median", CD["rng_T2"]["median"]),
                   (f"{FIRM_ID} (base)", T2b)):
        add("last mile at 40 km (T2 anchor)", lvl, "COSTDATA", C_rail_base - T2b + v)
    for lvl, v in (("grade-A min", CD["rng_H"]["min"]), ("grade-A median", CD["rng_H"]["median"]),
                   (f"{FIRM_ID} (base)", I["H_b"].value)):
        add("handling at goods shed (H_b)", lvl, "COSTDATA", C_rail_base - I["H_b"].value + v)
    for lvl in ("low", "mid", "high"):
        add("unloading detention (W_b)", f"{lvl} {UNLOAD_DETENTION_H[lvl].value:.2f} h", "CITED/ASSUMED",
            C_rail_base - I["W_b"].value + W_b[lvl])
    for lvl, m in (("none (loaded within free time)", 0.0), ("Part I value (base)", 1.0), ("twice", 2.0)):
        add("waiting at loading siding (W_a)", lvl, "RTSIM/ASSUMED", C_rail_base - I["W_a"].value * (1 - m))
    add("warehousing in transit (rail only)", f"+{CD['warehousing']:.0f}", "COSTDATA+ASSUMED",
        C_rail_base + CD["warehousing"])
    for lvl, v in (("busy-season charge removed", -R["heads"].get(
            "DPO (busy season charge (dynamic pricing), general goods)", ("", 0.0))[1]),):
        add("rail freight (F)", lvl, "REGISTER/RULE", C_rail_base + v)
    for rname, rate in ROAD_RATES.items():
        add("road cost per t-km (truck class)", rname, rate.tag, C_rail_base, road_cost(rate.value, D_road))
    oat = pd.DataFrame(oat)

    # ---------------------------------------------------------------- 4. break-evens
    be = []
    for d in D_KM:
        T2 = last_mile(d, T2b, LAST_MILE_SLOPES[SLOPE_BASE].value)
        E1 = ends(T2)
        E2 = I["W_a"].value + I["W_b"].value        # R2: handling and last mile cancel
        Cr = E1 + I["F"].value
        for rname, rate in ROAD_RATES.items():
            Cd = road_cost(rate.value, D_road)
            r_star = Cr / D_road
            # last-mile km at which rail = road (R1, delta 0), on the base slope
            T2_star = Cd - (Cr - T2)
            d_star = D0_KM + (T2_star - T2b) / LAST_MILE_SLOPES[SLOPE_BASE].value
            L1 = breakeven_lead(E1, fit["a"], fit["b"], rate.value, k_ratio)
            L2 = breakeven_lead(E2, fit["a"], fit["b"], rate.value, k_ratio)
            far = lambda L: (None if L is None else "beyond the longest ER cement lead" if L > fit["max_km"]  # noqa
                             else "within ER cement leads")
            be.append(dict(d_km=d, road_class=rname, road_rs_tkm=rate.value, C_rail=Cr, C_road_R1=Cd,
                           road_rate_star_R1=r_star, road_rate_star_R2=(I["W_a"].value + I["F"].value
                                                                         + I["W_b"].value) / D_road,
                           lead_star_R1_km=L1, lead_star_R1_note=far(L1), lead_star_R2_km=L2,
                           lead_star_R2_note=far(L2),
                           last_mile_star_km=d_star if d_star >= 0 else np.nan,
                           last_mile_star_note=("inside 30-50 km" if 30 <= d_star <= 50 else
                                                "no positive root" if d_star < 0 else
                                                "outside 30-50 km: extrapolated")))
    be = pd.DataFrame(be)

    # ---------------------------------------------------------------- 5. summary
    base40 = sc[(sc.d_km == 40) & (sc.lm_slope == SLOPE_BASE) & (sc.delta_km == 0)]
    ends_hi = ends(last_mile(50, T2b, LAST_MILE_SLOPES["CostData P75"].value), W_b["high"])
    ends_lo = ends(last_mile(30, CD["rng_T2"]["min"], LAST_MILE_SLOPES["CostData P25"].value), W_b["low"],
                   CD["rng_H"]["min"]) - I["W_a"].value
    S = dict(
        pair=f"{ORIGIN}->{DEST}", firm=CD["firm"], firm_grade=CD["grade"],
        register=dict(rrs=R["rrs"], rrs_rate_valid=R["rrs_rate_valid"], tonnes_mt=round(R["tonnes"] / 1e6, 3),
                      rail_km=R["km"], F=round(R["F"], 2), basic=round(R["basic"], 2),
                      other=round(R["other_total"], 2), rebate=round(R["rebate"], 2), gst=round(R["gst"], 2),
                      t_per_wagon=round(R["t_per_wagon"], 2), wagons_median=R["wagons_median"],
                      busy_season_share=round(R["busy_season_share"], 3),
                      identity_max_err_rs=R["identity_max_err"]),
        road_km=D_road, road_over_rail=k_ratio, straight_line_km=float(rk.straight_line_km),
        fit=dict(a=fit["a"], b=fit["b"], r2=round(fit["r2"], 4), n_ods=fit["n_ods"], max_km=fit["max_km"],
                 pred_at_pair=round(fit["a"] + fit["b"] * R["km"], 1)),
        inputs={k: dict(value=round(v.value, 3), tag=v.tag, source=v.source) for k, v in I.items()},
        W_b_levels={k: round(v, 3) for k, v in W_b.items()}, W_a=round(RT["per_t"], 3),
        base=dict(d_km=40, road_class=ROAD_BASE, C_rail=round(C_rail_base, 2), C_road_R1=round(C_road_base, 2),
                  rail_minus_road=round(C_rail_base - C_road_base, 2),
                  ends=round(ends(T2b), 2), ends_over_F=round(ends(T2b) / R["F"], 3)),
        ends_range=dict(low=round(ends_lo, 2), high=round(ends_hi, 2)),
        grid=dict(rows=len(sc), rail_cheaper_share=round((sc.cheaper == "rail").mean(), 3),
                  rail_cheaper_R1=round((sc[sc.variant == "R1"].cheaper == "rail").mean(), 3),
                  rail_cheaper_R2=round((sc[sc.variant == "R2"].cheaper == "rail").mean(), 3)),
        verdict_by_class_d40={r.road_class: dict(R1=round(r.rail_minus_road, 1)) for r in
                              base40[base40.variant == "R1"].itertuples()},
        verdict_R2_d40={r.road_class: round(r.rail_minus_road, 1) for r in
                        base40[base40.variant == "R2"].itertuples()},
        costdata_crosscheck=dict(road_part_combined_stated=CD["road_part_combined"],
                                 model_H_b_plus_T2=CD["H_b"] + CD["T2"],
                                 road_only_total_stated=CD["road_only_total"],
                                 rail_estimate_total_stated=CD["rail_estimate_total"],
                                 note="CostData totals are not lead-matched; shown for comparison only"),
        removal_free_time_h=REMOVAL_FREE_H.value,
    )
    os.makedirs(OUT, exist_ok=True)
    r3 = lambda df: df.round(4)  # noqa: E731
    r3(items).to_csv(os.path.join(OUT, "P1_cost_items.csv"), index=False)
    r3(sc).to_csv(os.path.join(OUT, "P1_scenarios.csv"), index=False)
    r3(oat).to_csv(os.path.join(OUT, "P1_oat.csv"), index=False)
    r3(be).to_csv(os.path.join(OUT, "P1_breakeven.csv"), index=False)
    json.dump(S, open(os.path.join(OUT, "P1_summary.json"), "w"), indent=1, default=float)

    print(f"P1 {ORIGIN}->{DEST} ({CD['firm']}, grade {CD['grade']}): {R['rrs']:,} RRs, {R['tonnes']/1e6:.2f} Mt, "
          f"rail {R['km']:.0f} km, road {D_road:.1f} km (OSRM), straight line {rk.straight_line_km} km")
    print(f"rail freight D1 Rs {R['F']:.2f}/t = basic {R['basic']:.2f} + other {R['other_total']:.2f} - rebate "
          f"{R['rebate']:.2f}; GST {R['gst']:.2f} excluded; busy-season charge on {R['busy_season_share']:.0%} of RRs")
    print(items[items.chain == "rail"][["symbol", "rs_per_t", "tag"]].to_string(index=False))
    print(f"base (40 km, {ROAD_BASE}): rail {C_rail_base:.1f} vs road direct {C_road_base:.1f} Rs/t "
          f"-> rail - road {C_rail_base - C_road_base:+.1f}; ends / freight {ends(T2b) / R['F']:.2f}")
    print(f"cement freight fit F = {fit['a']:.1f} + {fit['b']:.3f} x km (R2 {fit['r2']:.3f}, {fit['n_ods']} ODs)")
    print(be[be.d_km == 40][["road_class", "road_rs_tkm", "C_road_R1", "road_rate_star_R1", "lead_star_R1_km",
                             "lead_star_R2_km", "last_mile_star_km"]].round(1).to_string(index=False))
    print(f"grid: {len(sc)} rows; rail cheaper in {S['grid']['rail_cheaper_R1']:.0%} of direct-road (R1) rows "
          f"and {S['grid']['rail_cheaper_R2']:.0%} of via-depot (R2) rows")


if __name__ == "__main__":
    main()
