"""
part2/p1_jbct_ced.py  -  Part II layer P1: door-to-door cost of Nuvoco cement, JBCT (Jojobera siding) -> CED
(Cossipore Road goods shed, Kolkata) -> customer 30/40/50 km away, rail chain vs road only; plus a revealed-preference
validation of the same cost model over all ER cement ODs.

Question: per tonne, which mode is cheaper door-to-door, which items decide it, and where are the break-evens
(rail lead, last-mile km, road cost level)? Truck size is a sensitivity (Ayan, 19-Dec-2026). Every truck leg is priced
by ONE function C(x) = f + r x (part2/cost.py; Ayan, 19-Dec-2026 06:17), so rail's last mile and road's trip pay the
same fixed part.

Validation (Ayan, 19-Dec-2026): every cement OD in the register moved by rail, so a cost model that is right (and a
choice driven by cost) should call rail cheaper for most of those tonnes. The share it does is reported per
calibration; a low share means the model is biased.

    python part2/p1_jbct_ced.py          (needs data/raw for the register; ~5 s with the register cache)

Inputs (tags in part2/cost.py):
  REGISTER  pair freight (D1) and its charge heads, t/wagon; cement freight-vs-lead fit and per-OD freight (P0)
  COSTDATA  Nuvoco (F02, grade A): terminal handling 190, first mile 0, common items; short truck anchors at 40 km
  RTSIM     loading-siding demurrage per tonne, bagged cement (results/layer6_C1_commodity_baseline.csv);
            truck payload 35 t (plausibility of the fixed part only)
  RULE      unloading free time 9 h, removal free time 12 h, graded demurrage (rtsim.accounting)
  CITED     road cost per t-km by truck class or source (E19, E24, E25), unloading detention (E23), NCAER long-haul
            band 2.7-3.1 Rs/t-km (validation), TCI-IIM truck time cost (plausibility)
  ASSUMED   distance x_L of the long anchor; class scaling; midpoint detention; wharfage 0; depot handling =
            goods-shed handling (R2); road km of other ODs = straight line x (road / straight line of this pair),
            or rail km x (road / rail of this pair) where an OD is not located
Outputs (results/part2/): P1_cost_items.csv, P1_truck_calibration.csv, P1_scenarios.csv, P1_oat.csv,
  P1_breakeven.csv, P1_rp_validation.csv, P1_rp_by_lead.csv, P1_summary.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from part2.cost import (ROAD_RATES, ROAD_BASE, TRUCK_SIZE_CLASSES, SHORT_ANCHORS, SHORT_BASE, X_L_KM,  # noqa: E402
                        X_L_BASE, X_S_KM, LONG_REF, NCAER_LONG_BAND, TRUCK_DELAY_RS_PER_H, TRUCK_TERMINAL_H,
                        TRUCK_PAYLOAD_T, UNLOAD_FREE_H, REMOVAL_FREE_H, UNLOAD_DETENTION_H, Input,
                        calibrate_truck, fixed_part_from_time, unload_demurrage_per_t, breakeven_lead)

OUT = os.path.join(ROOT, "results", "part2")
COSTDATA = os.path.join(ROOT, "results", "costdata", "CostData_Standardized.xlsx")
ORIGIN, DEST, FIRM_ID = "JBCT", "CED", "F02"
D_KM = (30.0, 40.0, 50.0)
LEAD_BANDS = [(0, 100), (100, 300), (300, 500), (500, 700), (700, 5000)]
BASIS_MAIN, BASIS_ALT = "located straight line (base)", "rail km x road/rail (pair)"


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


def cement_freight_fit(c):
    """Tonne-weighted least squares F = a + b x km over the P0 cement ODs (REGISTER, definition D1)."""
    c = c.dropna(subset=["rs_per_t"])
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

    def rng(name, basis="grade A firms"):
        q = p[(p.Parameter == name) & (p["Basis (rows used)"] == basis)].iloc[0]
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
        rng_T2=rng("Last mile (destination station -> final destination)"),
        perkm40=rng("Road part at typical last-mile km (rate x 40 km)", "per-km rows"))


def rtsim_loading_demurrage():
    l6 = pd.read_csv(os.path.join(ROOT, "results", "layer6_C1_commodity_baseline.csv"))
    row = l6[l6.commodity.str.startswith("CEMENT")].iloc[0]
    return dict(per_t=float(row.demurrage_per_rake / row.t_per_rake), per_rake=float(row.demurrage_per_rake),
                t_per_rake=float(row.t_per_rake), detention_h=float(row.detention_h),
                free_time_h=float(row.free_time_h), commodity=row.commodity)


# ------------------------------------------------------------------------------------------------ model
def trucks():
    """Reference truck for every (short anchor, x_L) calibration; class trucks scale it."""
    return {(sa, xl): calibrate_truck(A.value, LONG_REF.value, XL.value, label=f"ref {sa} @ {xl}")
            for sa, A in SHORT_ANCHORS.items() for xl, XL in X_L_KM.items()}


def class_truck(ref, rname):
    return ref.scaled(ROAD_RATES[rname].value / LONG_REF.value, rname)


def main():
    R = register_pair()
    cod = pd.read_csv(os.path.join(OUT, "P0_cement_ods.csv"))
    fit = cement_freight_fit(cod)
    CD = costdata()
    RT = rtsim_loading_demurrage()
    rk = pd.read_csv(os.path.join(ROOT, "data", "part2", "road_km.csv"))
    rk = rk[(rk["from"] == ORIGIN) & (rk["to"] == DEST)].iloc[0]
    D_road = float(rk.road_km)
    k_rail = D_road / R["km"]                      # road / charged rail km of this pair
    k_line = D_road / float(rk.straight_line_km)   # road / straight line of this pair
    W_b = {lvl: unload_demurrage_per_t(inp.value, UNLOAD_FREE_H.value, R["t_per_wagon"])
           for lvl, inp in UNLOAD_DETENTION_H.items()}
    TR = trucks()
    ref0 = TR[(SHORT_BASE, X_L_BASE)]

    I = {   # base inputs of the rail chain (Rs/t)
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
        "T2": Input(ref0.cost(X_S_KM), "COSTDATA+CITED+ASSUMED",
                    f"reference truck at 40 km: f {ref0.f:.1f} + r {ref0.r:.3f} x 40 (one truck function)"),
    }
    common = {
        "packing": Input(CD["packing"], "COSTDATA", f"{FIRM_ID} packing"),
        "loading at plant": Input(CD["loading"], "COSTDATA", f"{FIRM_ID} loading at origin"),
        "unloading at customer": Input(CD["unloading"], "COSTDATA", f"{FIRM_ID} unloading at destination"),
        "insurance": Input(CD["insurance"], "COSTDATA", f"{FIRM_ID} insurance"),
        "other logistics": Input(CD["other"], "COSTDATA", f"{FIRM_ID} other logistics costs (content not stated)"),
    }

    def Wsum(Wb=I["W_b"].value):
        return I["W_a"].value + Wb

    def rail(F, ref, d, H=I["H_b"].value, Wb=I["W_b"].value):
        return I["T1"].value + Wsum(Wb) + F + H + ref.cost(d)

    def road(ref, rname, x, variant="R1", d=40.0, H=I["H_b"].value):
        tk = class_truck(ref, rname)
        return tk.cost(x) if variant == "R1" else tk.cost(x) + H + ref.cost(d)

    # ---------------------------------------------------------------- 1. truck calibration table
    f_time = fixed_part_from_time()
    lo, hi = NCAER_LONG_BAND[0].value, NCAER_LONG_BAND[1].value
    cal = []
    for (sa, xl), t in TR.items():
        r750, r1000 = t.avg_rate(750), t.avg_rate(1000)
        cal.append(dict(short_anchor=sa, short_cost=SHORT_ANCHORS[sa].value, x_long_km=X_L_KM[xl].value,
                        long_rate=LONG_REF.value, f=t.f, r=t.r, tag="COSTDATA+CITED+ASSUMED",
                        cost_40=t.cost(X_S_KM), cost_pair_road=t.cost(D_road), rate_pair_road=t.avg_rate(D_road),
                        rate_750=r750, rate_1000=r1000,
                        ncaer_long_band=("inside" if lo <= r750 <= hi and lo <= r1000 <= hi else
                                         "above" if min(r750, r1000) > hi else
                                         "below" if max(r750, r1000) < lo else "partly"),
                        f_time_cited=f_time, f_residual=t.f - f_time,
                        base_calibration=(sa == SHORT_BASE and xl == X_L_BASE)))
    cal = pd.DataFrame(cal)

    # ---------------------------------------------------------------- 2. cost items (base: d 40 km, road average)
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
    rows.append(dict(chain="road R1 direct", item=f"truck fixed part f ({ROAD_BASE})", symbol="road.f",
                     rs_per_t=ref0.f, tag="COSTDATA+CITED+ASSUMED",
                     source=f"calibrated: 40 km leg = {SHORT_ANCHORS[SHORT_BASE].value:.0f} (COSTDATA {SHORT_BASE}), "
                            f"{X_L_KM[X_L_BASE].value:.0f} km leg = 3.78 Rs/t-km (CITED E19; distance ASSUMED)"))
    rows.append(dict(chain="road R1 direct", item=f"truck distance part r x {D_road:.1f} km", symbol="road.rx",
                     rs_per_t=ref0.r * D_road, tag="COSTDATA+CITED+ASSUMED",
                     source=f"r = {ref0.r:.3f} Rs/t-km (same calibration); road km OSRM (data/part2/road_km.csv)"))
    rows.append(dict(chain="truck fixed part, plausibility", item="time-based fixed part (load + unload)",
                     symbol="f.time", rs_per_t=f_time, tag="CITED+ASSUMED+RTSIM",
                     source=f"2 x {TRUCK_TERMINAL_H.value:.0f} h x Rs {TRUCK_DELAY_RS_PER_H.value}/h (E25, 2014-15) / "
                            f"{TRUCK_PAYLOAD_T.value:.0f} t"))
    rows.append(dict(chain="truck fixed part, plausibility", item="residual not explained by time costs",
                     symbol="f.residual", rs_per_t=ref0.f - f_time, tag="COSTDATA+CITED+ASSUMED",
                     source="f minus the time part: minimum trip charge, city access, empty running on short trips, "
                            "or survey error"))
    for name, inp in common.items():
        rows.append(dict(chain="common (both modes, not compared)", item=name, symbol="common", rs_per_t=inp.value,
                         tag=inp.tag, source=inp.source))
    rows.append(dict(chain="sensitivity (not in base)", item="warehousing in transit, rail only", symbol="WH",
                     rs_per_t=CD["warehousing"], tag="COSTDATA+ASSUMED",
                     source=f"{FIRM_ID} warehousing; ASSUMED to arise only in the rail chain"))
    rows.append(dict(chain="information (taxes excluded both sides)", item="GST on rail freight", symbol="GST",
                     rs_per_t=R["gst"], tag="REGISTER", source="GST DETAILS TOTL GST / tonnes"))
    items = pd.DataFrame(rows)
    C_rail_base = rail(R["F"], ref0, 40.0)
    C_road_base = road(ref0, ROAD_BASE, D_road)

    # ---------------------------------------------------------------- 3. scenario grid
    sc = []
    for (sa, xl), ref in TR.items():
        for d in D_KM:
            Cr = rail(R["F"], ref, d)
            for rname, rate in ROAD_RATES.items():
                for var, deltas in (("R1", (-d, 0.0, d)), ("R2", (0.0,))):
                    for delta in deltas:
                        x = D_road + (delta if var == "R1" else 0.0)
                        Cd = road(ref, rname, x, var, d)
                        sc.append(dict(short_anchor=sa, x_long_km=X_L_KM[xl].value, f_ref=ref.f, r_ref=ref.r,
                                       d_km=d, road_class=rname, road_rs_tkm=rate.value,
                                       class_scale=rate.value / LONG_REF.value,
                                       truck_size_class=rname in TRUCK_SIZE_CLASSES, variant=var, delta_km=delta,
                                       T1=I["T1"].value, W_a=I["W_a"].value, F=R["F"], H_b=I["H_b"].value,
                                       W_b=I["W_b"].value, T2=ref.cost(d), C_rail=Cr, road_km=x, C_road=Cd,
                                       rail_minus_road=Cr - Cd, cheaper="rail" if Cr < Cd else "road",
                                       base_calibration=(sa == SHORT_BASE and xl == X_L_BASE)))
    sc = pd.DataFrame(sc)

    # ---------------------------------------------------------------- 4. one at a time around the base
    oat = []

    def add(inp, level, src, Cr, Cd=C_road_base):
        oat.append(dict(input=inp, level=level, source=src, C_rail=Cr, C_road=Cd, rail_minus_road=Cr - Cd))
    for sa in SHORT_ANCHORS:
        ref = TR[(sa, X_L_BASE)]
        add("short truck anchor (40 km leg)", f"{sa} {SHORT_ANCHORS[sa].value:.0f}", "COSTDATA",
            rail(R["F"], ref, 40.0), road(ref, ROAD_BASE, D_road))
    for xl in X_L_KM:
        ref = TR[(SHORT_BASE, xl)]
        add("distance of the NCAER 3.78 anchor", xl, "ASSUMED", rail(R["F"], ref, 40.0),
            road(ref, ROAD_BASE, D_road))
    for lvl, v in (("grade-A min", CD["rng_H"]["min"]), ("grade-A median", CD["rng_H"]["median"]),
                   (f"{FIRM_ID} (base)", I["H_b"].value)):
        add("handling at goods shed (H_b)", lvl, "COSTDATA", rail(R["F"], ref0, 40.0, H=v))
    for lvl in ("low", "mid", "high"):
        add("unloading detention (W_b)", f"{lvl} {UNLOAD_DETENTION_H[lvl].value:.2f} h", "CITED/ASSUMED",
            rail(R["F"], ref0, 40.0, Wb=W_b[lvl]))
    for lvl, m in (("none (loaded within free time)", 0.0), ("Part I value (base)", 1.0), ("twice", 2.0)):
        add("waiting at loading siding (W_a)", lvl, "RTSIM/ASSUMED", C_rail_base - I["W_a"].value * (1 - m))
    add("warehousing in transit (rail only)", f"+{CD['warehousing']:.0f}", "COSTDATA+ASSUMED",
        C_rail_base + CD["warehousing"])
    dpo = R["heads"].get("DPO (busy season charge (dynamic pricing), general goods)", ("", 0.0))[1]
    add("rail freight (F)", "busy-season charge removed", "REGISTER/RULE", C_rail_base - dpo)
    for rname, rate in ROAD_RATES.items():
        add("road truck class or source (scales the truck)", rname, rate.tag, C_rail_base,
            road(ref0, rname, D_road))
    oat = pd.DataFrame(oat)

    # ---------------------------------------------------------------- 5. break-evens
    be = []
    for (sa, xl), ref in TR.items():
        for d in D_KM:
            Cr = rail(R["F"], ref, d)
            ends = Cr - R["F"]
            for rname, rate in ROAD_RATES.items():
                tk = class_truck(ref, rname)
                # R1: rail(L) = ends + a + b L ; road(L) = tk.f + tk.r x (road/rail) x L
                L1, n1 = breakeven_lead(ends + fit["a"], fit["b"], tk.f, tk.r * k_rail)
                # R2: both sides pay H_b and the city truck, so rail(L) = W + a + b L vs road(L) = trunk truck
                L2, n2 = breakeven_lead(Wsum() + fit["a"], fit["b"], tk.f, tk.r * k_rail)
                Cd = tk.cost(D_road)
                d_star = (Cd - (Cr - ref.cost(d)) - ref.f) / ref.r     # R1, this pair: rail = road
                far = lambda L, n: n if L is None or L <= fit["max_km"] else "beyond the longest ER cement lead"  # noqa
                be.append(dict(short_anchor=sa, x_long_km=X_L_KM[xl].value, d_km=d, road_class=rname,
                               road_rs_tkm=rate.value, C_rail=Cr, C_road_R1=Cd,
                               class_scale_star_R1=Cr / ref.cost(D_road),
                               lead_star_R1_km=L1, lead_star_R1_note=far(L1, n1),
                               lead_star_R2_km=L2, lead_star_R2_note=far(L2, n2),
                               last_mile_star_km=d_star if d_star >= 0 else np.nan,
                               last_mile_star_note=("inside 30-50 km" if 30 <= d_star <= 50 else
                                                    "no positive root" if d_star < 0 else
                                                    "outside 30-50 km: extrapolated"),
                               base_calibration=(sa == SHORT_BASE and xl == X_L_BASE)))
    be = pd.DataFrame(be)

    # ---------------------------------------------------------------- 6. revealed-preference validation
    c = cod.dropna(subset=["rs_per_t"]).copy()
    located = c.gc_km.notna() & ~c.geo_violation.fillna(False).astype(bool)
    road_km = {BASIS_MAIN: np.where(located, c.gc_km * k_line, c.km_median * k_rail),
               BASIS_ALT: (c.km_median * k_rail).values}
    T = c.tonnes.sum()
    rp = []
    for (sa, xl), ref in TR.items():
        Cr = (I["T1"].value + Wsum() + c.rs_per_t + I["H_b"].value + ref.cost(40.0)).values
        for rname in ROAD_RATES:
            tk = class_truck(ref, rname)
            for var in ("R1", "R2"):
                for basis, x in road_km.items():
                    Cd = tk.cost(x) + (I["H_b"].value + ref.cost(40.0) if var == "R2" else 0.0)
                    cheaper = Cr < Cd
                    rp.append(dict(short_anchor=sa, x_long_km=X_L_KM[xl].value, road_class=rname, variant=var,
                                   road_km_basis=basis, ods=len(c), tonnes_mt=T / 1e6,
                                   rail_cheaper_share=float(c.tonnes.values[cheaper].sum() / T),
                                   rail_cheaper_ods=int(cheaper.sum()),
                                   base_calibration=(sa == SHORT_BASE and xl == X_L_BASE)))
    rp = pd.DataFrame(rp)
    # by lead band, base calibration, average truck, main road-km basis
    Cr0 = (I["T1"].value + Wsum() + c.rs_per_t + I["H_b"].value + ref0.cost(40.0)).values
    c["rail_cheaper_R1"] = Cr0 < ref0.cost(road_km[BASIS_MAIN])
    c["rail_cheaper_R2"] = Cr0 < ref0.cost(road_km[BASIS_MAIN]) + I["H_b"].value + ref0.cost(40.0)
    for sa in SHORT_ANCHORS:   # R1 by band for every short anchor at the base x_L
        ref = TR[(sa, X_L_BASE)]
        Cr_sa = (I["T1"].value + Wsum() + c.rs_per_t + I["H_b"].value + ref.cost(40.0)).values
        c[f"rail_cheaper_R1|{sa}"] = Cr_sa < ref.cost(road_km[BASIS_MAIN])
    # bias size: the factor on every road truck cost at which each OD's rail tonnes become rail-cheaper (R1, base)
    c["road_scale_needed"] = Cr0 / ref0.cost(road_km[BASIS_MAIN])
    o = c.sort_values("road_scale_needed")
    cum = o.tonnes.cumsum() / T
    scale_needed = {q: float(o.road_scale_needed[cum >= q].iloc[0]) for q in (0.5, 0.8, 0.9)}
    labels = [f"{a}-{b}" if b < 5000 else f">={a}" for a, b in LEAD_BANDS]
    c["band"] = pd.cut(c.km_median, [b[0] for b in LEAD_BANDS] + [LEAD_BANDS[-1][1]], right=False, labels=labels)
    lead = []
    for band, g in c.groupby("band", observed=False):
        lead.append(dict(lead_band_km=str(band), ods=len(g), tonnes_mt=g.tonnes.sum() / 1e6,
                         tonnes_share=g.tonnes.sum() / T,
                         rail_cheaper_share_R1=float(g.tonnes[g.rail_cheaper_R1].sum() / g.tonnes.sum()),
                         rail_cheaper_share_R2=float(g.tonnes[g.rail_cheaper_R2].sum() / g.tonnes.sum()),
                         **{f"rail_cheaper_share_R1_{sa.replace(' ', '_')}":
                            float(g.tonnes[g[f"rail_cheaper_R1|{sa}"]].sum() / g.tonnes.sum()) for sa in SHORT_ANCHORS}))
    lead = pd.DataFrame(lead)

    # ---------------------------------------------------------------- 7. summary
    base40 = sc[sc.base_calibration & (sc.d_km == 40) & (sc.delta_km == 0)]
    beb = be[be.base_calibration & (be.d_km == 40)].set_index("road_class")
    rpm = rp[rp.road_km_basis == BASIS_MAIN]
    rp_share = lambda q: round(float(q.rail_cheaper_share.iloc[0]), 3)  # noqa: E731
    sel = lambda sa, xl, cls, var, basis=BASIS_MAIN: rp[(rp.short_anchor == sa) & (rp.x_long_km == X_L_KM[xl].value)  # noqa
                                                       & (rp.road_class == cls) & (rp.variant == var)
                                                       & (rp.road_km_basis == basis)]
    S = dict(
        pair=f"{ORIGIN}->{DEST}", firm=CD["firm"], firm_grade=CD["grade"],
        register=dict(rrs=R["rrs"], rrs_rate_valid=R["rrs_rate_valid"], tonnes_mt=round(R["tonnes"] / 1e6, 3),
                      rail_km=R["km"], F=round(R["F"], 2), basic=round(R["basic"], 2),
                      other=round(R["other_total"], 2), rebate=round(R["rebate"], 2), gst=round(R["gst"], 2),
                      t_per_wagon=round(R["t_per_wagon"], 2), wagons_median=R["wagons_median"],
                      busy_season_share=round(R["busy_season_share"], 3),
                      identity_max_err_rs=R["identity_max_err"]),
        road_km=D_road, road_over_rail=k_rail, road_over_straight=k_line,
        straight_line_km=float(rk.straight_line_km),
        fit=dict(a=fit["a"], b=fit["b"], r2=round(fit["r2"], 4), n_ods=fit["n_ods"], max_km=fit["max_km"],
                 pred_at_pair=round(fit["a"] + fit["b"] * R["km"], 1)),
        truck=dict(function="C(x) = f + r x, the same for every truck leg", base_short_anchor=SHORT_BASE,
                   base_x_long_km=X_L_KM[X_L_BASE].value, f=ref0.f, r=ref0.r, f_time_cited=f_time,
                   short_anchor_rs_t=SHORT_ANCHORS[SHORT_BASE].value, long_rate=LONG_REF.value,
                   calibrations_inside_ncaer_band=cal[cal.ncaer_long_band == "inside"][
                       ["short_anchor", "x_long_km"]].values.tolist()),
        inputs={k: dict(value=round(v.value, 3), tag=v.tag, source=v.source) for k, v in I.items()},
        W_b_levels={k: round(v, 3) for k, v in W_b.items()}, W_a=round(RT["per_t"], 3),
        base=dict(d_km=40, road_class=ROAD_BASE, C_rail=round(C_rail_base, 2), C_road_R1=round(C_road_base, 2),
                  rail_minus_road=round(C_rail_base - C_road_base, 2),
                  rail_minus_road_R2=round(float(base40[(base40.variant == "R2") &
                                                        (base40.road_class == ROAD_BASE)].rail_minus_road.iloc[0]), 2),
                  ends=round(C_rail_base - R["F"], 2), ends_over_F=round((C_rail_base - R["F"]) / R["F"], 3),
                  lead_star_R1_km=beb.loc[ROAD_BASE, "lead_star_R1_km"],
                  lead_star_R2_km=beb.loc[ROAD_BASE, "lead_star_R2_km"],
                  class_scale_star_R1=round(beb.loc[ROAD_BASE, "class_scale_star_R1"], 3)),
        previous_version=dict(commit="86423d2", note="last mile had its own slope; road leg = rate x km, no fixed part",
                              C_rail=1272.98, C_road_R1=1076.92, rail_minus_road=196.06, lead_star_R1_avg_km=360.2,
                              lead_star_R2_avg_km=64.4),
        grid=dict(rows=len(sc), rail_cheaper_R1=round((sc[sc.variant == "R1"].cheaper == "rail").mean(), 3),
                  rail_cheaper_R2=round((sc[sc.variant == "R2"].cheaper == "rail").mean(), 3)),
        verdict_by_class_d40_R1={r.road_class: round(r.rail_minus_road, 1) for r in
                                 base40[base40.variant == "R1"].itertuples()},
        verdict_by_class_d40_R2={r.road_class: round(r.rail_minus_road, 1) for r in
                                 base40[base40.variant == "R2"].itertuples()},
        rp_validation=dict(
            ods=len(c), tonnes_mt=round(T / 1e6, 3), located_share=round(float(c.tonnes[located].sum() / T), 3),
            base_R1=rp_share(sel(SHORT_BASE, X_L_BASE, ROAD_BASE, "R1")),
            base_R2=rp_share(sel(SHORT_BASE, X_L_BASE, ROAD_BASE, "R2")),
            base_R1_alt_road_km=rp_share(sel(SHORT_BASE, X_L_BASE, ROAD_BASE, "R1", BASIS_ALT)),
            R1_avg_truck_all_calibrations=[
                round(float(rpm[(rpm.road_class == ROAD_BASE) & (rpm.variant == "R1")].rail_cheaper_share.min()), 3),
                round(float(rpm[(rpm.road_class == ROAD_BASE) & (rpm.variant == "R1")].rail_cheaper_share.max()), 3)],
            R2_avg_truck_all_calibrations=[
                round(float(rpm[(rpm.road_class == ROAD_BASE) & (rpm.variant == "R2")].rail_cheaper_share.min()), 3),
                round(float(rpm[(rpm.road_class == ROAD_BASE) & (rpm.variant == "R2")].rail_cheaper_share.max()), 3)],
            road_scale_needed_R1={f"{int(q * 100)} % of tonnes": round(v, 3) for q, v in scale_needed.items()},
            by_class_base_R1={k: rp_share(sel(SHORT_BASE, X_L_BASE, k, "R1")) for k in ROAD_RATES},
            by_class_base_R2={k: rp_share(sel(SHORT_BASE, X_L_BASE, k, "R2")) for k in ROAD_RATES}),
        costdata_crosscheck=dict(road_part_combined_stated=CD["road_part_combined"],
                                 road_only_total_stated=CD["road_only_total"],
                                 rail_estimate_total_stated=CD["rail_estimate_total"],
                                 note="CostData totals are not lead-matched; shown for comparison only"),
        removal_free_time_h=REMOVAL_FREE_H.value,
    )
    os.makedirs(OUT, exist_ok=True)
    r4 = lambda df: df.round(6)  # noqa: E731   (6 dp so the identities re-check exactly)
    r4(items).to_csv(os.path.join(OUT, "P1_cost_items.csv"), index=False)
    r4(cal).to_csv(os.path.join(OUT, "P1_truck_calibration.csv"), index=False)
    r4(sc).to_csv(os.path.join(OUT, "P1_scenarios.csv"), index=False)
    r4(oat).to_csv(os.path.join(OUT, "P1_oat.csv"), index=False)
    r4(be).to_csv(os.path.join(OUT, "P1_breakeven.csv"), index=False)
    r4(rp).to_csv(os.path.join(OUT, "P1_rp_validation.csv"), index=False)
    r4(lead).to_csv(os.path.join(OUT, "P1_rp_by_lead.csv"), index=False)
    json.dump(S, open(os.path.join(OUT, "P1_summary.json"), "w"), indent=1, default=float)

    print(f"P1 {ORIGIN}->{DEST} ({CD['firm']}, grade {CD['grade']}): {R['rrs']:,} RRs, {R['tonnes']/1e6:.2f} Mt, "
          f"rail {R['km']:.0f} km, road {D_road:.1f} km (OSRM), straight line {rk.straight_line_km} km")
    print(f"rail freight D1 Rs {R['F']:.2f}/t = basic {R['basic']:.2f} + other {R['other_total']:.2f} - rebate "
          f"{R['rebate']:.2f}; GST {R['gst']:.2f} excluded")
    print("truck calibrations (C = f + r x):")
    print(cal[["short_anchor", "x_long_km", "f", "r", "cost_pair_road", "rate_750", "rate_1000", "ncaer_long_band",
               "f_residual"]].round(2).to_string(index=False))
    print(f"base truck f {ref0.f:.1f} Rs/t + r {ref0.r:.3f} Rs/t-km; time-based fixed part (E25) {f_time:.1f} Rs/t")
    print(f"base (40 km, {ROAD_BASE}): rail {C_rail_base:.1f} vs road direct {C_road_base:.1f} Rs/t -> rail - road "
          f"{C_rail_base - C_road_base:+.1f}; via depot (R2) {S['base']['rail_minus_road_R2']:+.1f}")
    print(beb[["road_rs_tkm", "C_road_R1", "lead_star_R1_km", "lead_star_R1_note", "lead_star_R2_km",
               "last_mile_star_km"]].round(1).to_string())
    print(f"revealed preference ({len(c)} cement ODs, {T/1e6:.2f} Mt): model calls rail cheaper for "
          f"{S['rp_validation']['base_R1']:.0%} of rail tonnes (direct road, base) and "
          f"{S['rp_validation']['base_R2']:.0%} (road via depot)")
    print(f"road cost factor needed for rail to be cheaper (R1, base): {S['rp_validation']['road_scale_needed_R1']}")
    print(lead.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
