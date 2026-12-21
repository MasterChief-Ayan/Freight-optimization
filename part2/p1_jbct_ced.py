"""
part2/p1_jbct_ced.py  -  Part II layer P1: door-to-door cost of Nuvoco cement JBCT (Jojobera siding) -> CED (Cossipore
Road goods shed, Kolkata) -> customer 10/20/30 km away (v9), rail chain vs road only, and the validation of the same cost
model over all 27 ER cement goods-shed markets.

Question: per tonne, which mode is cheaper door-to-door, which items decide it, and where are the break-evens? Truck
size is a sensitivity (Ayan, 19-Dec-2026). Each leg is priced from its own source (part2/cost.py; Ayan, 06:47):
goods-shed transfer from the CWC RWC tariff, city delivery by a mix of NCAER small and medium trucks (v9), long
haul at NCAER/TERI distance-band rates (NCAER trip-distance classes below 200 km, v9), and the road alternative by
market type (Kolkata Police TP/25: metro -> via depot).

Validation (must pass before claims C1/C2 are decided; claim ledger V1, V2):
  V1  revealed preference: share of the register's cement rail tonnes the model calls rail-cheaper (>= 0.80).
  V2  two-sided: the model's rail share by lead band for non-metro flows must follow published cement evidence
      (data/part2/published_modal_evidence.csv): road-dominant below 250 km (share <= 0.5), rail-dominant above
      700 km (share >= 0.5), 50 % crossing inside 250-700 km. A model that always says rail fails V2.
      The share is taken over the spread of rail freight at a given lead (register quantiles) and last-mile km.
  LOMO leave-one-market-out over the 27 markets: the specification (band schedule x goods-shed transfer level x
      last-mile km) is chosen on 26 markets among those passing V2, and V1 is scored on the market left out.
Stress test (like Part I Layer 7): omitted factors with sourced magnitudes, or recorded as limits.
Road km per OD (frozen rerun, claim ledger v7, docs/P1_V1_PREREGISTRATION.md): OSRM driving distance
(data/part2/road_km_osrm.csv) for non-metro ODs with rail lead 100-500 km whose ends are located; every other OD keeps
the v6 rule (straight line x road/straight of the pair if located, else rail km x road/rail of the pair).
Final calibration round v9 (docs/P1B_V9_PREREGISTRATION.md): last mile 10/20/30 km (base 20), city truck mix 80 %
small / 20 % medium, NCAER short-haul classes; V1 reported for three groups (Kolkata; non-metro >= 300 km;
non-metro < 300 km); payer view (dealer pays the last mile) and truck-mix bounds reported apart from the pass rule.

    python part2/p1_jbct_ced.py          (needs data/raw for the register; ~10 s with the register cache)

Outputs (results/part2/): P1_cost_items.csv, P1_scenarios.csv, P1_oat.csv, P1_breakeven.csv, P1_v1_validation.csv,
  P1_v1_by_lead.csv, P1_v1_by_market.csv, P1_v1_road_km.csv, P1_v2_curve.csv, P1_v2_bands.csv, P1_lomo.csv,
  P1_stress.csv, P1_v1_groups.csv, P1_v9_sensitivities.csv, P1_summary.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from part2.cost import (BAND_SCHEDULES, SCHEDULE_BASE, TRUCK_CLASS, CLASS_BASE, CITY_TRUCK_RATE,  # noqa: E402
                        UNLOAD_FREE_H, REMOVAL_FREE_H, UNLOAD_DETENTION_H, Input, handling_levels, long_haul,
                        long_haul_array, city_truck, unload_demurrage_per_t, crossings, city_rate, D0_KM,
                        SMALL_TRUCK_RATE, MEDIUM_TRUCK_RATE, CITY_SMALL_SHARE, ROAD_END, ROAD_END_RS_T)
from part2.case import CASE, OUT, path, out  # noqa: E402

P1C = CASE["p1"]
ORIGIN, DEST = P1C["origin"], P1C["dest"]
FIRM_ID = None if P1C["costdata"] is None else P1C["costdata"]["firm"]   # CostData survey firm of the pair, if any
D_KM = tuple(P1C["d_km"])                                          # cement v9: E29 Ranit "10-30 km"
D_BASE = D0_KM                                                    # cement: 20 km
GROUP_RULES = [tuple(g) for g in P1C["groups"]]                   # (name, market type, min km, max km), in order
GROUPS = tuple(g[0] for g in GROUP_RULES)                         # reporting groups (cement v9, pre-registered)
PAYER = ("door-to-door (base)", "dealer pays the last mile")
LEAD_BANDS = [tuple(b) for b in P1C["lead_bands"]]
V2 = P1C["v2"]                                                    # published modal evidence; None = not tested
V2_BANDS = [tuple(b) for b in V2["bands"]]
V2_ROAD_BELOW, V2_RAIL_ABOVE, V1_PASS = V2["road_below"], V2["rail_above"], P1C["v1_pass"]
GRID = np.arange(*P1C["grid"])                                    # V2 lead grid, km
RATIO_Q = tuple(P1C["ratio_q"])                                   # freight spread at a given lead (register)
BASIS_MAIN, BASIS_ALT = P1C["basis_main"], P1C["basis_alt"]
RK = P1C["road_km"]
OSRM_FILE = path(RK["osrm_file"])
OSRM_LEAD = tuple(RK["osrm_lead"])                                # cement: frozen scope (claim ledger v7)
RULES = ("by market type (base)", "all direct", "all via depot")


def assign_groups(market_type, km):
    """Reporting group of each OD from the input file's rules: the first rule whose market type and lead range hold."""
    market_type, km = np.asarray(market_type), np.asarray(km, float)
    conds = []
    for _, typ, lo, hi in GROUP_RULES:
        k = market_type == typ
        if lo is not None:
            k = k & (km >= lo)
        if hi is not None:
            k = k & (km < hi)
        conds.append(k)
    return np.select(conds, list(GROUPS), default=None)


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


def ratio_quantiles(c, fit):
    """Tonne-weighted quantiles of (OD freight / fitted freight at its lead): the spread of rail freight."""
    r = (c.rs_per_t / (fit["a"] + fit["b"] * c.km_median)).values
    o = np.argsort(r)
    cum = np.cumsum(c.tonnes.values[o]) / c.tonnes.sum()
    return {q: float(r[o][np.searchsorted(cum, q)]) for q in RATIO_Q}


def costdata():
    f = pd.read_excel(path(P1C["costdata"]["file"]), "Firms_Standardized", header=4)
    r = f[f["Firm ID"] == FIRM_ID].iloc[0]
    col = lambda k: float(r[k])  # noqa: E731
    return dict(firm=r["Firm (as received)"], grade=r["Quality grade (A/B/C)"],
                H_b=col("Handling at railway terminal (Rs/t as stated)"),
                T2=col("Last mile: destination station -> final destination (Rs/t as stated)"),
                T1=col("First mile: factory -> railway terminal (Rs/t as stated)"),
                packing=col("Packing (Rs/t as stated)"), loading=col("Loading at origin (Rs/t as stated)"),
                unloading=col("Unloading at destination (Rs/t as stated)"),
                insurance=col("Insurance (Rs/t as stated)"), other=col("Other logistics costs (Rs/t as stated)"))


def rtsim_loading_demurrage():
    l6 = pd.read_csv(os.path.join(ROOT, "results", "layer6_C1_commodity_baseline.csv"))
    row = l6[l6.commodity.str.startswith(P1C["rtsim_commodity"])].iloc[0]
    return dict(per_t=float(row.demurrage_per_rake / row.t_per_rake), per_rake=float(row.demurrage_per_rake),
                t_per_rake=float(row.t_per_rake), commodity=row.commodity)


# ------------------------------------------------------------------------------------------------ model
class Model:
    """One specification of the cost model; f_* are stress multipliers (1 = base)."""

    def __init__(self, W, H, schedule=SCHEDULE_BASE, truck=CLASS_BASE, d=D_BASE, rule=RULES[0], f_road=1.0,
                 f_rail=1.0, f_city=None, city_rate_nonmetro=None, T1=0.0, small_share=None, payer=PAYER[0],
                 road_end=ROAD_END_RS_T):
        self.W, self.H, self.schedule, self.truck, self.d, self.rule = W, H, schedule, truck, d, rule
        self.road_end = road_end          # road-only handling at both ends (input file; cement 0)
        self.f_road, self.f_rail = f_road, f_rail
        self.f_city = f_road if f_city is None else f_city
        self.city_rate_nonmetro, self.T1 = city_rate_nonmetro, T1
        self.small_share = CITY_SMALL_SHARE.value if small_share is None else small_share
        self.payer = payer

    def with_(self, **kw):
        a = dict(W=self.W, H=self.H, schedule=self.schedule, truck=self.truck, d=self.d, rule=self.rule,
                 f_road=self.f_road, f_rail=self.f_rail, f_city=self.f_city,
                 city_rate_nonmetro=self.city_rate_nonmetro, T1=self.T1, small_share=self.small_share,
                 payer=self.payer, road_end=self.road_end)
        a.update(kw)
        return Model(**a)

    def city(self, metro):
        """City leg (goods shed or depot -> customer), Rs/t; zero for the shipper when the dealer pays it."""
        if self.payer == PAYER[1]:
            return 0.0
        rate = city_rate(self.small_share) if (metro or self.city_rate_nonmetro is None) else self.city_rate_nonmetro
        return rate * self.d * self.f_city

    def metro_flag(self, market_type):
        market_type = np.asarray(market_type)
        if self.rule == "all direct":
            return np.zeros(market_type.shape, dtype=bool)
        if self.rule == "all via depot":
            return np.ones(market_type.shape, dtype=bool)
        return market_type == "metro"

    def costs(self, F, road_km, market_type):
        """Rail and road cost per tonne for arrays of OD freight, road km and market type.
        metro: road = long haul + depot transfer + city truck; non-metro: road = long haul to the customer
        (+ road-only end handling from the input file, cement 0)."""
        F, road_km = np.asarray(F, float), np.asarray(road_km, float)
        metro = self.metro_flag(market_type)
        rail = self.T1 + self.W + F * self.f_rail + self.H + np.where(metro, self.city(True), self.city(False))
        lh = long_haul_array(road_km, self.schedule, self.truck, self.f_road)
        road = np.where(metro, lh + self.H + self.city(True), lh + self.road_end)
        return rail, road


def v1_share(model, c, road_km_col="road_km"):
    rail, road = model.costs(c.rs_per_t.values, c[road_km_col].values, c.market_type.values)
    cheaper = rail < road
    return float(c.tonnes.values[cheaper].sum() / c.tonnes.sum()), cheaper


def v2_curve(model, fit, k_rail, ratios, metro=False):
    """Model rail share at each lead: mean over freight quantiles and last-mile km D_KM of 1[rail < road]."""
    out, n = np.zeros(len(GRID)), 0
    typ = np.array(["metro" if metro else "non-metro"] * len(GRID))
    for r in ratios.values():
        for d in D_KM:
            rail, road = model.with_(d=d, rule=RULES[0]).costs((fit["a"] + fit["b"] * GRID) * r, GRID * k_rail, typ)
            out += (rail < road)
            n += 1
    return out / n


def v2_test(curve):
    """Two-sided test against published modal evidence: road-dominant in the first band, rail-dominant in the last,
    50 % crossing between the two thresholds. Without thresholds in the input file (no evidence opened) the bands
    are reported, the flags are None and every specification counts as passing."""
    band = {f"{a}-{b}": float(curve[(GRID >= a) & ((GRID < b) if b < GRID[-1] else (GRID <= b))].mean())
            for a, b in V2_BANDS}
    above = np.where(curve >= 0.5)[0]
    l50 = float(GRID[above[0]]) if len(above) else None
    if V2_ROAD_BELOW is None:
        return dict(bands=band, l50_km=l50, road_dominant_below_250=None, rail_dominant_above_700=None,
                    crossing_in_250_700=None, passes=True)
    keys = list(band)
    a_ok = band[keys[0]] <= 0.5
    b_ok = band[keys[-1]] >= 0.5
    c_ok = l50 is not None and V2_ROAD_BELOW <= l50 <= V2_RAIL_ABOVE
    return dict(bands=band, l50_km=l50, road_dominant_below_250=a_ok, rail_dominant_above_700=b_ok,
                crossing_in_250_700=c_ok, passes=bool(a_ok and b_ok and c_ok))


def main():
    R = register_pair()
    cod = pd.read_csv(out("P0_{tag}_ods.csv"))
    fit = cement_freight_fit(cod)
    CD = None if FIRM_ID is None else costdata()
    RT = rtsim_loading_demurrage()
    HL = handling_levels()
    mt = pd.read_csv(path(CASE["files"]["market_type"]))
    if RK["pair_file"] is not None:               # measured road km of the pair (cement: OSRM, data/part2/road_km.csv)
        rk = pd.read_csv(path(RK["pair_file"]))
        rk = rk[(rk["from"] == ORIGIN) & (rk["to"] == DEST)].iloc[0]
        D_road = float(rk.road_km)
        k_rail = D_road / R["km"]
        k_line = D_road / float(rk.straight_line_km)
        sl_km = float(rk.straight_line_km)
    else:                                         # no measured road km: factors from the input file (DERIVED)
        k_rail, k_line = RK["k_rail"], RK["k_line"]
        D_road = R["km"] * k_rail
        sl_km = D_road / k_line
    W_b = {lvl: unload_demurrage_per_t(inp_.value, UNLOAD_FREE_H.value, R["t_per_wagon"])
           for lvl, inp_ in UNLOAD_DETENTION_H.items()}
    W = RT["per_t"] + W_b["mid"]
    pair_type = mt.set_index("code").market_type[DEST]

    PI = P1C["inputs"]
    t1 = PI["T1"]
    I = {
        "T1": Input(CD[t1["from_costdata"]] if "from_costdata" in t1 else t1["value"], t1["tag"], t1["source"]),
        "W_a": Input(RT["per_t"], "RTSIM", PI["W_a_source"].format(**RT)),
        "F": Input(R["F"], "REGISTER", f"{ORIGIN}->{DEST} TOTAL FRGT / tonnes over {R['rrs_rate_valid']:,} "
                   f"rate-valid RRs (D1), excl. GST"),
        "H_gs": Input(HL["base"].value, HL["base"].tag, HL["base"].source + PI["H_gs_suffix"]),
        "W_b": Input(W_b["mid"], PI["W_b"]["tag"], PI["W_b"]["source"].format(
            det=UNLOAD_DETENTION_H['mid'].value, tpw=R['t_per_wagon'], free=UNLOAD_FREE_H.value)),
        "wharfage": Input(*PI["wharfage"]),
        "C_city": Input(city_truck(D_BASE), CITY_TRUCK_RATE.tag, PI["C_city_source"].format(
            src=CITY_TRUCK_RATE.source, rate=CITY_TRUCK_RATE.value, d=D_BASE)),
    }
    common = {} if CD is None else {
        "packing": Input(CD["packing"], "COSTDATA", f"{FIRM_ID} packing"),
        "loading at plant": Input(CD["loading"], "COSTDATA", f"{FIRM_ID} loading at origin"),
        "unloading at customer": Input(CD["unloading"], "COSTDATA", f"{FIRM_ID} unloading at destination"),
        "insurance": Input(CD["insurance"], "COSTDATA", f"{FIRM_ID} insurance"),
        "other logistics": Input(CD["other"], "COSTDATA", f"{FIRM_ID} other logistics costs (content not stated)"),
    }
    base = Model(W, HL["base"].value)

    def pair(m, variant=None, delta=0.0):
        """Rail and road for the pair; variant overrides the market rule ('via depot' / 'direct')."""
        typ = pair_type if variant is None else ("metro" if variant == "via depot" else "non-metro")
        typ = "non-metro" if m.rule == "all direct" else ("metro" if m.rule == "all via depot" else typ)
        m0 = m.with_(rule=RULES[0])
        rail, _ = m0.costs([R["F"]], [D_road], [pair_type])      # the rail chain does not depend on the road option
        _, road = m0.costs([R["F"]], [D_road + (delta if typ == "non-metro" else 0.0)], [typ])
        return float(rail[0]), float(road[0])

    C_rail0, C_road0 = pair(base)
    _, C_road0_dir = pair(base, "direct")

    # ---------------------------------------------------------------- 1. cost items (base)
    rows = []
    for sym in ("T1", "W_a", "F", "H_gs", "W_b", "wharfage", "C_city"):
        name = P1C["item_names"][sym].format(d=D_BASE)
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
    lh0 = long_haul(D_road)
    band0 = [b for b in BAND_SCHEDULES[SCHEDULE_BASE] if b[0] <= D_road < b[1]][0][2]
    if pair_type == "metro":
        for sym, name, v, tag, src in [
                ("road.lh", f"long-haul truck, {D_road:.1f} km at {band0.value} Rs/t-km", lh0, "CITED",
                 f"{band0.source}; {RK['pair_note']}"),
                ("road.depot", "depot transfer (unload, stack, reload)", HL["base"].value, "CITED+ASSUMED",
                 HL["base"].source + "; ASSUMED equal to the goods-shed transfer"),
                ("road.city", f"city-delivery truck ({D_BASE:.0f} km)", city_truck(D_BASE), "CITED+ASSUMED",
                 I["C_city"].source)]:
            rows.append(dict(chain=f"road via depot ({pair_type} market, base)", item=name, symbol=sym, rs_per_t=v,
                             tag=tag, source=src))
    rows.append(dict(chain="road direct (alternative)" if pair_type == "metro" else "road direct (base)",
                     item=f"long-haul truck to the customer, {D_road:.1f} km", symbol="road.direct", rs_per_t=lh0,
                     tag="CITED", source=band0.source if pair_type == "metro" else f"{band0.source}; {RK['pair_note']}"))
    if ROAD_END is not None:
        rows.append(dict(chain="road direct (alternative)" if pair_type == "metro" else "road direct (base)",
                         item="road-only handling at both ends", symbol="road.end", rs_per_t=ROAD_END.value,
                         tag=ROAD_END.tag, source=ROAD_END.source))
    for name, inp in common.items():
        rows.append(dict(chain="common (both modes, not compared)", item=name, symbol="common", rs_per_t=inp.value,
                         tag=inp.tag, source=inp.source))
    if CD is not None:
        rows.append(dict(chain="cross-check (not used)", item=f"CostData {FIRM_ID} handling at railway terminal",
                         symbol="xc.H", rs_per_t=CD["H_b"], tag="COSTDATA", source="survey; the CWC transfer is used"))
        rows.append(dict(chain="cross-check (not used)", item=f"CostData {FIRM_ID} last mile", symbol="xc.T2",
                         rs_per_t=CD["T2"], tag="COSTDATA",
                         source=f"survey; the NCAER truck mix x {D_BASE:.0f} km is used"))
    rows.append(dict(chain="information (taxes excluded both sides)", item="GST on rail freight", symbol="GST",
                     rs_per_t=R["gst"], tag="REGISTER", source="GST DETAILS TOTL GST / tonnes"))
    items = pd.DataFrame(rows)

    # ---------------------------------------------------------------- 2. pair scenario grid
    sc = []
    for sched in BAND_SCHEDULES:
        for truck in TRUCK_CLASS:
            for hl, H in HL.items():
                for d in D_KM:
                    m = Model(W, H.value, sched, truck, d)
                    for variant, deltas in (("via depot", (0.0,)), ("direct", (-d, 0.0, d))):
                        for delta in deltas:
                            cr, cd = pair(m, variant, delta)
                            x = D_road + (delta if variant == "direct" else 0.0)
                            sc.append(dict(schedule=sched, truck=truck, handling=hl, H=H.value, d_km=d,
                                           variant=variant, delta_km=delta, T1=0.0, W_a=RT["per_t"],
                                           W_b=W_b["mid"], F=R["F"], C_city=city_truck(d), C_rail=cr, road_km=x,
                                           long_haul=long_haul(x, sched, truck), C_road=cd,
                                           rail_minus_road=cr - cd, cheaper="rail" if cr < cd else "road",
                                           base=(sched == SCHEDULE_BASE and truck == CLASS_BASE and hl == "base")))
    sc = pd.DataFrame(sc)

    # ---------------------------------------------------------------- 3. one at a time (pair, base = via depot)
    oat = []

    def add(inp, level, src, m=None, variant=None, cr=None, cd=None):
        if cr is None:
            cr, cd = pair(m or base, variant)
        oat.append(dict(input=inp, level=level, source=src, C_rail=cr, C_road=cd, rail_minus_road=cr - cd))
    for hl, H in HL.items():
        add("goods-shed and depot transfer", f"{hl} {H.value:.1f}", "CITED", base.with_(H=H.value))
    for lvl in ("low", "mid", "high"):
        add("unloading detention (W_b)", f"{lvl} {UNLOAD_DETENTION_H[lvl].value:.2f} h", "CITED/ASSUMED",
            base.with_(W=RT["per_t"] + W_b[lvl]))
    for lvl, mult in (("none (loaded within free time)", 0.0), ("Part I value (base)", 1.0), ("twice", 2.0)):
        add("waiting at loading siding (W_a)", lvl, "RTSIM/ASSUMED", base.with_(W=RT["per_t"] * mult + W_b["mid"]))
    dpo = R["heads"].get("DPO (busy season charge (dynamic pricing), general goods)", ("", 0.0))[1]
    add("rail freight (F)", "busy-season charge removed", "REGISTER/RULE", cr=C_rail0 - dpo, cd=C_road0)
    for sched in BAND_SCHEDULES:
        add("long-haul band schedule", sched, "CITED", base.with_(schedule=sched))
    for truck in TRUCK_CLASS:
        add("long-haul truck class", truck, TRUCK_CLASS[truck].tag, base.with_(truck=truck))
    for d in D_KM:
        add("last-mile km", f"{d:.0f} km", "EXPERT (E29: 10-30 km)", base.with_(d=d))
    for sh in (1.0, CITY_SMALL_SHARE.value, 0.6):
        add("city truck mix (small-truck share)", f"{sh:.1f}", "ASSUMED (E29)", base.with_(small_share=sh))
    add("road alternative", "direct (HGV at night, 22:00-06:00)", "CITED", variant="direct")
    oat = pd.DataFrame(oat)

    # ---------------------------------------------------------------- 4. break-evens (lead grid, fitted freight)
    Lg = np.arange(20, 1701, 1.0)
    be = []
    for sched in BAND_SCHEDULES:
        for truck in TRUCK_CLASS:
            for d in D_KM:
                for typ in ("metro", "non-metro"):
                    rail, road = base.with_(schedule=sched, truck=truck, d=d).costs(
                        fit["a"] + fit["b"] * Lg, Lg * k_rail, np.array([typ] * len(Lg)))
                    diff = rail - road
                    cx = crossings(Lg, diff)
                    first = next((x for x, n in cx if n == "rail cheaper beyond"), None)
                    be.append(dict(schedule=sched, truck=truck, d_km=d, market_type=typ,
                                   road_alternative="via depot" if typ == "metro" else "direct",
                                   rail_cheaper_at_100km=bool(diff[Lg == 100][0] < 0),
                                   rail_cheaper_at_1500km=bool(diff[Lg == 1500][0] < 0),
                                   n_crossings=len(cx), crossings_km=";".join(f"{x:.0f} ({n})" for x, n in cx),
                                   first_rail_cheaper_km=0.0 if diff[0] < 0 else first,
                                   base=(sched == SCHEDULE_BASE and truck == CLASS_BASE)))
    be = pd.DataFrame(be)
    C_rail_dir = C_rail0                                    # same rail chain
    s_star_depot = (C_rail0 - HL["base"].value - city_truck(D_BASE)) / lh0   # road factor at which via depot = rail
    s_star_direct = (C_rail_dir - ROAD_END_RS_T) / lh0
    d_star_direct = (lh0 + ROAD_END_RS_T - (C_rail_dir - city_truck(D_BASE))) / CITY_TRUCK_RATE.value

    # ---------------------------------------------------------------- 5. V1 (revealed preference)
    c = cod.dropna(subset=["rs_per_t"]).copy()
    c = c.merge(mt[["code", "market_type"]], left_on="to", right_on="code", how="left")
    located = c.gc_km.notna() & ~c.geo_violation.fillna(False).astype(bool)
    if OSRM_FILE is not None:
        osrm = pd.read_csv(OSRM_FILE).rename(columns={"from": "frm", "road_km": "osrm_km"})
        c = c.merge(osrm[["frm", "to", "osrm_km"]], on=["frm", "to"], how="left")
    else:
        c["osrm_km"] = np.nan
    in_scope = (c.market_type == "non-metro") & (c.km_median >= OSRM_LEAD[0]) & (c.km_median < OSRM_LEAD[1])
    measured = in_scope & located & c.osrm_km.notna()
    if RK["rule"] == "osrm_line_rail":    # OSRM where measured, else straight line x k_line, else rail km x k_rail
        c["road_km"] = np.where(measured, c.osrm_km, np.where(located, c.gc_km * k_line, c.km_median * k_rail))
        c["road_basis"] = np.select([measured, located], ["OSRM", "straight line x road/straight (pair)"],
                                    "rail km x road/rail (pair)")
    elif RK["rule"] == "rail":            # every OD: rail km x k_rail (input file)
        c["road_km"] = c.km_median * k_rail
        c["road_basis"] = "rail km x road/rail (pair)"
    else:
        raise ValueError(f"unknown road-km rule {RK['rule']!r}")
    c["road_km_alt"] = c.km_median * k_rail
    mz = c[measured]
    def wq(x, w, q):                                   # tonne-weighted quantile (mid-point rule)
        o = np.argsort(x)
        cw = (np.cumsum(w[o]) - 0.5 * w[o]) / w.sum()
        return float(np.interp(q, cw, x[o]))

    circ = {} if len(mz) else None       # no measured road km: no circuity statistics
    for name, ratio, assumed in [] if circ is None else (("road_over_straight", mz.osrm_km / mz.gc_km, k_line),
                                 ("road_over_rail", mz.osrm_km / mz.km_median, k_rail)):
        x, w = ratio.values, mz.tonnes.values
        circ[name] = dict(assumed_v6=round(k_line if name == "road_over_straight" else k_rail, 4),
                          tonne_weighted_quantiles={str(q): round(wq(x, w, q), 3) for q in (0.1, 0.25, 0.5, 0.75, 0.9)},
                          median_unweighted=round(float(np.median(x)), 3), mean_unweighted=round(float(x.mean()), 3),
                          min=round(float(x.min()), 3), max=round(float(x.max()), 3),
                          tonnes_share_above_assumed=round(float(w[x > assumed].sum() / w.sum()), 3))
    v6_rule = np.where(located, c.gc_km * k_line, c.km_median * k_rail)[measured.values]
    osrm_s = dict(scope=dict(rule=f"non-metro market, {OSRM_LEAD[0]:.0f} <= rail km < {OSRM_LEAD[1]:.0f}",
                             ods=int(in_scope.sum()), tonnes_mt=round(float(c.tonnes[in_scope].sum() / 1e6), 3)),
                  measured=dict(ods=int(measured.sum()), tonnes_mt=round(float(mz.tonnes.sum() / 1e6), 3),
                                tonnes_share_of_scope=round(float(mz.tonnes.sum() / c.tonnes[in_scope].sum()), 3)
                                if in_scope.any() else None),
                  fallback=dict(unlocated_or_grade_x=int((in_scope & c.gc_km.isna()).sum()),
                                p0_location_flag=int((in_scope & c.gc_km.notna() & ~located).sum()),
                                no_route=int((in_scope & located & c.osrm_km.isna()).sum())),
                  circuity=circ,
                  road_km_change_vs_v6=None if circ is None else dict(
                      tonne_weighted_mean_km=round(float(np.average(mz.osrm_km.values - v6_rule, weights=mz.tonnes)), 1),
                      tonne_weighted_mean_pct=round(float(np.average(mz.osrm_km.values / v6_rule - 1,
                                                                     weights=mz.tonnes) * 100), 1)),
                  source=RK["osrm_source"])
    T = c.tonnes.sum()
    v1 = []
    for sched in BAND_SCHEDULES:
        for truck in TRUCK_CLASS:
            for hl, H in HL.items():
                for d in D_KM:
                    for rule in RULES:
                        for basis, col in ((BASIS_MAIN, "road_km"), (BASIS_ALT, "road_km_alt")):
                            s, _ = v1_share(Model(W, H.value, sched, truck, d, rule), c, col)
                            v1.append(dict(schedule=sched, truck=truck, handling=hl, d_km=d, rule=rule,
                                           road_km_basis=basis, ods=len(c), tonnes_mt=T / 1e6,
                                           rail_cheaper_share=s,
                                           base=(sched == SCHEDULE_BASE and truck == CLASS_BASE and hl == "base"
                                                 and d == D_BASE and rule == RULES[0] and basis == BASIS_MAIN)))
    v1 = pd.DataFrame(v1)
    s_base, cheap0 = v1_share(base, c)
    c["rail_cheaper"] = cheap0
    c["band"] = pd.cut(c.km_median, [b[0] for b in LEAD_BANDS] + [LEAD_BANDS[-1][1]], right=False,
                       labels=[f"{a}-{b}" if b < 5000 else f">={a}" for a, b in LEAD_BANDS])
    alt = {r: v1_share(base.with_(rule=r), c)[1] for r in RULES[1:]}
    v1_lead = []
    for band, g in c.groupby("band", observed=False):
        gi = g.index
        row = dict(lead_band_km=str(band), ods=len(g), tonnes_mt=g.tonnes.sum() / 1e6,
                   tonnes_share=g.tonnes.sum() / T,
                   metro_tonnes_share=float(g.tonnes[g.market_type == "metro"].sum() / g.tonnes.sum()),
                   rail_cheaper_share=float(g.tonnes[g.rail_cheaper].sum() / g.tonnes.sum()))
        for r, ch in alt.items():
            row[f"rail_cheaper_share_{r.replace(' ', '_')}"] = float(c.tonnes[gi][ch[gi]].sum() / g.tonnes.sum())
        v1_lead.append(row)
    v1_lead = pd.DataFrame(v1_lead)
    v1_mkt = []
    for (to, typ), g in c.groupby(["to", "market_type"]):
        v1_mkt.append(dict(to=to, market_type=typ, ods=len(g), tonnes_mt=g.tonnes.sum() / 1e6,
                           lead_km_tonne_weighted=float(np.average(g.km_median, weights=g.tonnes)),
                           rail_cheaper_share=float(g.tonnes[g.rail_cheaper].sum() / g.tonnes.sum())))
    v1_mkt = pd.DataFrame(v1_mkt).sort_values("tonnes_mt", ascending=False)
    v1_od = c[["frm", "to", "market_type", "km_median", "gc_km", "osrm_km", "road_km", "road_basis", "tonnes",
               "rs_per_t", "rail_cheaper"]].sort_values(["frm", "to"])

    # ---------------------------------------------------------------- 6. V2 (two-sided, published evidence)
    ratios = ratio_quantiles(c, fit)
    curve, bands = [], []
    for sched in BAND_SCHEDULES:
        for truck in TRUCK_CLASS:
            for hl, H in HL.items():
                m = Model(W, H.value, sched, truck)
                for metro in (False, True):
                    cv = v2_curve(m, fit, k_rail, ratios, metro)
                    typ = "metro" if metro else "non-metro"
                    for L, s in zip(GRID, cv):
                        curve.append(dict(schedule=sched, truck=truck, handling=hl, market_type=typ, lead_km=L,
                                          model_rail_share=s))
                    t2 = v2_test(cv)
                    bands.append(dict(schedule=sched, truck=truck, handling=hl, market_type=typ,
                                      **{f"share_{k}": v for k, v in t2["bands"].items()},
                                      l50_km=t2["l50_km"], road_dominant_below_250=t2["road_dominant_below_250"],
                                      rail_dominant_above_700=t2["rail_dominant_above_700"],
                                      crossing_in_250_700=t2["crossing_in_250_700"], v2_passes=t2["passes"],
                                      base=(sched == SCHEDULE_BASE and truck == CLASS_BASE and hl == "base")))
    curve, bands = pd.DataFrame(curve), pd.DataFrame(bands)
    v2_base = bands[bands.base & (bands.market_type == "non-metro")].iloc[0]
    v2_metro = bands[bands.base & (bands.market_type == "metro")].iloc[0]

    # ---------------------------------------------------------------- 7. leave-one-market-out
    specs = [(s, hl, d) for s in BAND_SCHEDULES for hl in HL for d in D_KM]

    def run_lomo(col, kw):
        """One LOMO pass; kw = settings held fixed (payer view, truck mix). Returns fold rows and the
        out-of-sample rail-cheaper flag of every OD (scored with the specification chosen without its market)."""
        rows, oos_ = [], pd.Series(False, index=c.index)
        for m_out in sorted(c.to.unique()):
            train, test = c[c.to != m_out], c[c.to == m_out]
            fit_tr = cement_freight_fit(train)
            rat_tr = ratio_quantiles(train, fit_tr)
            best, best_s, n_ok = None, -1.0, 0
            for s, hl, d in specs:
                m = Model(W, HL[hl].value, s, CLASS_BASE, d).with_(**kw)
                if not v2_test(v2_curve(m, fit_tr, k_rail, rat_tr))["passes"]:
                    continue
                n_ok += 1
                sh, _ = v1_share(m, train, col)
                if sh > best_s + 1e-12:
                    best, best_s = (s, hl, d), sh
            if best is None:                     # no spec passes V2 on this fold: keep the base and flag it
                best, best_s = (SCHEDULE_BASE, "base", D_BASE), v1_share(base.with_(**kw), train, col)[0]
            m = Model(W, HL[best[1]].value, best[0], CLASS_BASE, best[2]).with_(**kw)
            sh_out, ch = v1_share(m, test, col)
            oos_[test.index] = ch
            rows.append(dict(market_left_out=m_out, market_type=test.market_type.iloc[0], ods=len(test),
                             tonnes_mt=test.tonnes.sum() / 1e6, specs_passing_v2=n_ok, chosen_schedule=best[0],
                             chosen_handling=best[1], chosen_d_km=best[2], v1_train=best_s, v1_left_out=sh_out))
        return pd.DataFrame(rows), oos_

    lomo, oos = [], {}
    for basis, col in ((BASIS_MAIN, "road_km"), (BASIS_ALT, "road_km_alt")):
        f_, oos[basis] = run_lomo(col, {})
        lomo.append(f_.assign(road_km_basis=basis))
    lomo = pd.concat(lomo, ignore_index=True)[["road_km_basis"] + list(f_.columns)]
    lomo_oos = {b_: float((g.v1_left_out * g.tonnes_mt).sum() / g.tonnes_mt.sum())
                for b_, g in lomo.groupby("road_km_basis")}
    v1_lomo = lomo_oos[BASIS_MAIN]

    # ---------------------------------------------------------------- 7b. three groups (v9, pre-registered)
    c["group"] = assign_groups(c.market_type, c.km_median)

    def by_group(ins, out):
        res = []
        for gname in GROUPS + ("all",):
            g = c.index if gname == "all" else c.index[c.group == gname]
            t = c.tonnes[g]
            res.append(dict(group=gname, ods=len(g), tonnes_mt=t.sum() / 1e6, tonnes_share=t.sum() / T,
                            v1_in_sample=float(t[ins[g].values].sum() / t.sum()),
                            v1_out_of_sample=float(t[out[g].values].sum() / t.sum()),
                            passes_v1=bool(t[out[g].values].sum() / t.sum() >= V1_PASS)))
        return pd.DataFrame(res)

    grp = by_group(pd.Series(cheap0, index=c.index), oos[BASIS_MAIN]).assign(setting="base (pass rule)")

    # ---------------------------------------------------------------- 7c. reported apart from the pass rule (v9)
    sens, grp_x = [], [grp]
    for label, kw in ((f"payer view: {PAYER[1]}", dict(payer=PAYER[1])),
                      ("truck mix: small share 1.0", dict(small_share=1.0)),
                      ("truck mix: small share 0.6", dict(small_share=0.6))):
        mk = base.with_(**kw)
        s_in, ch_in = v1_share(mk, c)
        f_, o_ = run_lomo("road_km", kw)
        s_out = float((f_.v1_left_out * f_.tonnes_mt).sum() / f_.tonnes_mt.sum())
        t2 = v2_test(v2_curve(mk, fit, k_rail, ratios))
        cr, cd = pair(mk)
        grp_x.append(by_group(pd.Series(ch_in, index=c.index), o_).assign(setting=label))
        sens.append(dict(setting=label, v1_in_sample=s_in, v1_out_of_sample=s_out, v2_l50_km=t2["l50_km"],
                         v2_passes=t2["passes"], **{f"v2_share_{k}": v for k, v in t2["bands"].items()},
                         pair_rail=cr, pair_road=cd, pair_rail_minus_road=cr - cd,
                         pair_verdict="rail cheaper" if cr < cd else "road cheaper",
                         would_pass_rule=bool(s_out >= V1_PASS and t2["passes"])))
    sens = pd.DataFrame(sens)
    grp_all = pd.concat(grp_x, ignore_index=True)
    grp_all = grp_all[["setting"] + [k for k in grp_all.columns if k != "setting"]]

    # ---------------------------------------------------------------- 8. omitted-factor stress test
    basic_share = R["basic"] / R["F"]
    named = {"$medium_truck_rate": MEDIUM_TRUCK_RATE.value}

    def stress_entry(e):
        """Input-file stress row [id, factor, change, source, model settings (None = limit), parameters]; a value
        '$name' is a named quantity ($rebate_factor = 1 - rebate_of_basic x basic share of F)."""
        sid, name, change, src, kw = e[:5]
        par = dict(e[5]) if len(e) > 5 else {}
        if "rebate_of_basic" in par:
            par["rebate_factor"] = 1 - par["rebate_of_basic"] * basic_share
        val = {**named, **{"$" + k: v for k, v in par.items()}}
        kw = None if kw is None else {k: (val[v] if isinstance(v, str) and v.startswith("$") else v)
                                      for k, v in kw.items()}
        return sid, name, change.format(**par), src, kw
    stress_defs = [stress_entry(e) for e in P1C["stress"]]
    st = []
    for sid, name, change, src, kw in stress_defs:
        if kw is None:
            st.append(dict(id=sid, factor=name, change=change, source=src))
            continue
        m = base.with_(**kw)
        cr, cd = pair(m)
        s1, _ = v1_share(m, c)
        t2 = v2_test(v2_curve(m, fit, k_rail, ratios))
        st.append(dict(id=sid, factor=name, change=change, source=src, pair_rail_minus_road=cr - cd,
                       pair_verdict="rail cheaper" if cr < cd else "road cheaper", v1_share=s1,
                       v1_passes=bool(s1 >= V1_PASS), v2_l50_km=t2["l50_km"], v2_passes=t2["passes"]))
    st = pd.DataFrame(st)
    b0 = st.iloc[0]
    st["changes_a_conclusion"] = [None if pd.isna(r.v1_share) else bool(
        r.pair_verdict != b0.pair_verdict or r.v1_passes != b0.v1_passes or r.v2_passes != b0.v2_passes)
        for r in st.itertuples()]

    # ---------------------------------------------------------------- 9. summary
    v1m = v1[(v1.rule == RULES[0]) & (v1.road_km_basis == BASIS_MAIN)]
    v1alt = v1[(v1.schedule == SCHEDULE_BASE) & (v1.truck == CLASS_BASE) & (v1.handling == "base")
               & (v1.d_km == D_BASE) & (v1.rule == RULES[0]) & (v1.road_km_basis == BASIS_ALT)]
    S = dict(
        pair=f"{ORIGIN}->{DEST}", pair_market_type=pair_type, firm=CD["firm"] if CD is not None else P1C["firm_name"],
        register=dict(rrs=R["rrs"], rrs_rate_valid=R["rrs_rate_valid"], tonnes_mt=round(R["tonnes"] / 1e6, 3),
                      rail_km=R["km"], F=round(R["F"], 2), basic=round(R["basic"], 2),
                      other=round(R["other_total"], 2), rebate=round(R["rebate"], 2), gst=round(R["gst"], 2),
                      t_per_wagon=round(R["t_per_wagon"], 2), identity_max_err_rs=R["identity_max_err"]),
        road_km=D_road, road_over_rail=k_rail, road_over_straight=k_line,
        straight_line_km=sl_km,
        fit=dict(a=fit["a"], b=fit["b"], r2=round(fit["r2"], 4), n_ods=fit["n_ods"], max_km=fit["max_km"],
                 pred_at_pair=round(fit["a"] + fit["b"] * R["km"], 1)),
        gst_basis=P1C["notes"]["gst_basis"],
        inputs={k: dict(value=round(v.value, 3), tag=v.tag, source=v.source) for k, v in I.items()},
        handling_levels={k: v.value for k, v in HL.items()},
        W_b_levels={k: round(v, 3) for k, v in W_b.items()}, W_a=round(RT["per_t"], 3),
        base=dict(d_km=D_BASE, city_rate=round(CITY_TRUCK_RATE.value, 4), small_share=CITY_SMALL_SHARE.value,
                  schedule=SCHEDULE_BASE, truck=CLASS_BASE,
                  road_alternative="via depot" if pair_type == "metro" else "direct",
                  C_rail=round(C_rail0, 2), C_road=round(C_road0, 2), rail_minus_road=round(C_rail0 - C_road0, 2),
                  C_road_direct=round(C_road0_dir, 2), rail_minus_road_direct=round(C_rail0 - C_road0_dir, 2),
                  road_factor_star_via_depot=round(s_star_depot, 3), road_factor_star_direct=round(s_star_direct, 3),
                  last_mile_star_direct_km=round(d_star_direct, 1)),
        previous_version=P1C["notes"]["previous_version"],
        v1=dict(base=round(s_base, 3), passes=bool(s_base >= V1_PASS), threshold=V1_PASS, ods=len(c),
                tonnes_mt=round(T / 1e6, 3),
                metro_tonnes_share=round(float(c.tonnes[c.market_type == "metro"].sum() / T), 3),
                all_direct=round(float(c.tonnes[alt["all direct"]].sum() / T), 3),
                all_via_depot=round(float(c.tonnes[alt["all via depot"]].sum() / T), 3),
                range_all_specs=[round(float(v1m.rail_cheaper_share.min()), 3),
                                 round(float(v1m.rail_cheaper_share.max()), 3)],
                alt_road_km=round(float(v1alt.rail_cheaper_share.iloc[0]), 3),
                metro=round(float(c.tonnes[cheap0 & (c.market_type == "metro").values].sum()
                                  / c.tonnes[c.market_type == "metro"].sum()), 3),
                non_metro=round(float(c.tonnes[cheap0 & (c.market_type == "non-metro").values].sum()
                                      / c.tonnes[c.market_type == "non-metro"].sum()), 3),
                non_metro_100_500km_tonnes_share=round(float(c.tonnes[(c.market_type == "non-metro")
                                                                      & c.km_median.between(100, 499.99)].sum() / T), 3),
                best_v2_passing_spec={b_: round(float(v1[(v1.rule == RULES[0]) & (v1.road_km_basis == b_)
                                                         & v1.set_index(["schedule", "truck", "handling"]).index.isin(
                                                             bands[(bands.market_type == "non-metro")
                                                                   & bands.v2_passes].set_index(
                                                                 ["schedule", "truck", "handling"]).index)]
                                                      .rail_cheaper_share.max()), 3)
                                      for b_ in (BASIS_MAIN, BASIS_ALT)},
                lomo_out_of_sample={b_: round(v, 3) for b_, v in lomo_oos.items()}),
        v2=dict(base_bands={k.replace("share_", ""): round(float(v2_base[k]), 3) for k in v2_base.index
                            if k.startswith("share_")},
                base_l50_km=v2_base.l50_km, passes=bool(v2_base.v2_passes),
                metro_bands={k.replace("share_", ""): round(float(v2_metro[k]), 3) for k in v2_metro.index
                             if k.startswith("share_")},
                thresholds=dict(road_dominant_below_km=V2_ROAD_BELOW, rail_dominant_above_km=V2_RAIL_ABOVE),
                specs_passing=int(bands[bands.market_type == "non-metro"].v2_passes.sum()),
                specs_total=int((bands.market_type == "non-metro").sum()),
                freight_ratio_quantiles={str(k): round(v, 3) for k, v in ratios.items()},
                **({} if V2_ROAD_BELOW is not None else
                   {"tested": False, "note": "no published modal evidence in the input file: bands reported, "
                                             "every specification counts as passing"})),
        lomo=dict(folds_per_basis=int(c.to.nunique()), out_of_sample_v1={b_: round(v, 3) for b_, v in lomo_oos.items()},
                  folds_with_no_v2_spec=int((lomo.specs_passing_v2 == 0).sum()),
                  chosen_specs=lomo.groupby(["road_km_basis", "chosen_schedule", "chosen_handling", "chosen_d_km"])
                  .size().reset_index().astype(str).values.tolist()),
        stress=dict(factors_quantified=int(st.v1_share.notna().sum() - 1), limits=int(st.v1_share.isna().sum()),
                    change_a_conclusion=st[st.changes_a_conclusion.fillna(False).astype(bool)].id.tolist()),
        removal_free_time_h=REMOVAL_FREE_H.value,
        osrm=osrm_s,
        frozen_rule_v9=dict(
            rule=P1C["notes"]["frozen_rule"],
            lomo_out_of_sample_v1=round(v1_lomo, 3), v1_in_sample=round(s_base, 3),
            v2_base_passes=bool(v2_base.v2_passes), v2_l50_km=v2_base.l50_km,
            verdict="PASS" if (v1_lomo >= V1_PASS and bool(v2_base.v2_passes)) else "FAIL",
            groups={r_.group: dict(tonnes_mt=round(r_.tonnes_mt, 3), v1_in_sample=round(r_.v1_in_sample, 3),
                                   v1_out_of_sample=round(r_.v1_out_of_sample, 3), passes_v1=bool(r_.passes_v1))
                    for r_ in grp.itertuples()},
            pair=dict(rail_minus_road_via_depot=round(C_rail0 - C_road0, 2),
                      rail_minus_road_direct=round(C_rail0 - C_road0_dir, 2),
                      verdict="rail cheaper" if C_rail0 < C_road0 else "road cheaper"),
            market_types=dict(metro=sorted(mt[mt.market_type == "metro"].code),
                              basis=P1C["notes"]["market_types_basis"])),
        reported_apart={r_.setting: dict(v1_in_sample=round(r_.v1_in_sample, 3),
                                         v1_out_of_sample=round(r_.v1_out_of_sample, 3), v2_l50_km=r_.v2_l50_km,
                                         v2_passes=bool(r_.v2_passes),
                                         pair_rail_minus_road=round(r_.pair_rail_minus_road, 2),
                                         would_pass_rule=bool(r_.would_pass_rule))
                        for r_ in sens.itertuples()},
        city_trucks=dict(small=SMALL_TRUCK_RATE.value, medium=MEDIUM_TRUCK_RATE.value,
                         small_share=CITY_SMALL_SHARE.value, effective=round(CITY_TRUCK_RATE.value, 4)),
    )
    os.makedirs(OUT, exist_ok=True)
    for name, df in (("P1_cost_items", items), ("P1_scenarios", sc), ("P1_oat", oat), ("P1_breakeven", be),
                     ("P1_v1_validation", v1), ("P1_v1_by_lead", v1_lead), ("P1_v1_by_market", v1_mkt),
                     ("P1_v1_road_km", v1_od), ("P1_v1_groups", grp_all), ("P1_v9_sensitivities", sens),
                     ("P1_v2_curve", curve), ("P1_v2_bands", bands), ("P1_lomo", lomo), ("P1_stress", st)):
        df.round(6).to_csv(out(f"{name}.csv"), index=False)
    json.dump(S, open(out("P1_summary.json"), "w"), indent=1, default=float)

    print(f"P1 {ORIGIN}->{DEST} ({pair_type}): rail {R['km']:.0f} km, road {D_road:.1f} km; F {R['F']:.2f} Rs/t ex-GST")
    print(items[items.chain == "rail"][["symbol", "rs_per_t", "tag"]].round(2).to_string(index=False))
    print(f"base: rail {C_rail0:.1f} vs road via depot {C_road0:.1f} -> {C_rail0 - C_road0:+.1f}; "
          f"road direct {C_road0_dir:.1f} -> {C_rail0 - C_road0_dir:+.1f}")
    print(be[be.base][["d_km", "market_type", "crossings_km", "first_rail_cheaper_km"]].to_string(index=False))
    print(f"V1: {S['v1']}")
    print(f"OSRM: {json.dumps(osrm_s, indent=1)}")
    print(f"frozen rule v9: {json.dumps(S['frozen_rule_v9'], indent=1)}")
    print(grp_all.round(3).to_string(index=False))
    print(sens.round(3).to_string(index=False))
    print(v1_lead.round(3).to_string(index=False))
    print(f"V2 base: {S['v2']}")
    print(lomo[["road_km_basis", "market_left_out", "specs_passing_v2", "chosen_schedule", "chosen_handling", "chosen_d_km",
                "v1_left_out"]].round(3).to_string(index=False))
    print(st[["id", "factor", "pair_rail_minus_road", "v1_share", "v2_l50_km", "v2_passes",
              "changes_a_conclusion"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
