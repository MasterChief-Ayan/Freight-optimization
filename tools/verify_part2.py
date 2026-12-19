"""
verify_part2.py  -  integrity checks for Part II (MTP-2), layer by layer.

    python tools/fetch_external.py && python tools/od_table.py && python tools/verify_part2.py

Same contract as tools/verify_extensions.py: every check prints PASS/FAIL with the measured value.
Reference values come from the project record (27-Nov-2026 OD facts, Part I field decoding, 19-Dec-2026
approach scan); they are checks, not inputs. Checks that need data/raw or git are skipped when absent.
"""
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.verify_extensions import Check  # noqa: E402  (same PASS/FAIL printer)

OUT = os.path.join(ROOT, "results", "part2")


def near(x, ref, tol):
    return abs(float(x) - ref) <= tol


def p0(c):
    S = json.load(open(os.path.join(OUT, "P0_summary.json")))
    od = pd.read_csv(os.path.join(OUT, "P0_od_table.csv"))
    cm = pd.read_csv(os.path.join(OUT, "P0_cement_markets.csv"))
    cod = pd.read_csv(os.path.join(OUT, "P0_cement_ods.csv"))
    sg = pd.read_csv(os.path.join(OUT, "P0_station_grades.csv"), index_col=0)

    # --- reconciliation with the register and the 27-Nov facts
    c.assert_("register totals: 220,395 RRs and 508.5 Mt",
              S["rrs"] == 220395 and near(S["tonnes_mt"], 508.55, 0.05), f"{S['rrs']:,} RRs, {S['tonnes_mt']} Mt")
    c.assert_("6,454 OD pairs, 1,192 origins, 231 destinations",
              (S["od_pairs"], S["origins"], S["destinations"]) == (6454, 1192, 231),
              f"{S['od_pairs']} / {S['origins']} / {S['destinations']}")
    cons = S["od_conservation"]
    c.assert_("OD table conserves RRs, tonnes and freight of the register",
              cons["rrs"] == S["rrs"] and cons["tonnes_mt"] == S["tonnes_mt"]
              and cons["freight_rs_cr"] == S["freight_rs_cr"] and len(od) == S["od_pairs"],
              f"{cons['rrs']:,} RRs, {cons['tonnes_mt']} Mt, Rs {cons['freight_rs_cr']:,} cr")
    c.assert_("concentration = 27-Nov: 67 / 420 / 971 pairs carry 50 / 80 / 90 %",
              S["pairs_for_50_80_90"] == [67, 420, 971], str(S["pairs_for_50_80_90"]))
    c.assert_("top 10 / 50 / 100 pairs = 22.6 / 45.1 / 57.0 % of tonnes (27-Nov)",
              S["top10_50_100_share"] == [22.6, 45.1, 57.0], str(S["top10_50_100_share"]))
    r = S["rs_tkm_rr_median_27nov"]
    ref = {"COAL": 3.38, "IRON ORE": 2.38, "CEMENT": 1.82, "FOODGRAINS": 1.47}
    c.assert_("reproduction: RR-median Rs/t-km = 27-Nov (coal 3.38, iron ore 2.38, cement 1.82, foodgrains 1.47)",
              all(r[k] == v for k, v in ref.items()), str({k: r[k] for k in ref}))
    c.assert_("rates (definition D1) use only rate-valid RRs; nominal-freight RRs stay in volumes",
              (od.rs_per_t.dropna() > 0).all() and (od.rs_per_tkm.dropna() >= 0.1).all()
              and S["rrs_nominal_freight"] == 15,
              f"{S['rrs_rate_excluded']} RRs out of rates, {S['rrs_nominal_freight']} of them nominal freight")
    if os.path.isdir(os.path.join(ROOT, "data", "raw", "RR_base_IN_freight_details")):
        from tools.od_table import clean_register
        d = clean_register()
        x = d[(d.frm == "JCWS") & (d.to == "CED")]
        v = x[x.rate_ok]
        all_rr, d1 = x.freight.sum() / x.tonnes.sum(), v.freight.sum() / v.tonnes.sum()
        row = od[(od.frm == "JCWS") & (od.to == "CED")].iloc[0]
        c.assert_("D1 exact: JCWS -> CED Rs/t = 1,401.3 (one nominal RR out); all RRs would give 1,397.4",
                  round(d1, 1) == 1401.3 and round(all_rr, 1) == 1397.4 and round(row.rs_per_t, 1) == 1401.3
                  and len(x) - len(v) == 1, f"D1 {d1:.1f}, all-RR {all_rr:.1f}, table {row.rs_per_t:.1f}")
        cem = d[(d.group == "CEMENT") & d.rate_ok]
        w = cem.freight.sum() / (cem.tonnes * cem.km).sum()
        c.assert_("D1 exact: cement Rs/t-km in the summary = sum(freight) / sum(tonne-km)",
                  round(w, 2) == S["rs_per_tkm"]["CEMENT"], f"{w:.4f} vs {S['rs_per_tkm']['CEMENT']}")
    else:
        c.skipped("D1 exact recomputation", "needs data/raw")

    # --- cement and Nuvoco facts used by the roadmap
    ce = S["cement"]
    c.assert_("cement: 26.9 Mt to 27 destinations, 24 fed by >=2 origins (>=5 % share)",
              ce["tonnes_mt"] == 26.9 and ce["destinations"] == 27 and ce["multi_origin_destinations"] == 24
              and len(cm) == 27 and cm.multi_origin.sum() == 24,
              f"{ce['tonnes_mt']} Mt, {ce['destinations']} dest, {ce['multi_origin_destinations']} multi-origin")
    c.assert_("cement goes to goods sheds: >=99 % by back-filled AND by raw siding-type field",
              ce["goods_shed_share_filled"] >= 0.99 and ce["goods_shed_share_raw"] >= 0.99,
              f"filled {ce['goods_shed_share_filled']}, raw {ce['goods_shed_share_raw']} "
              f"(raw field on {ce['raw_field_rr_share']:.1%} of RRs)")
    c.assert_("cement lead: tonne-weighted median 283 km; 54.2 % < 300 km; 78.7 % < 700 km",
              ce["lead_km_tonne_weighted_median"] == 283 and ce["share_below_300km"] == 0.542
              and ce["share_below_700km"] == 0.787,
              f"{ce['lead_km_tonne_weighted_median']} km, {ce['share_below_300km']}, {ce['share_below_700km']}")
    nv = S["nuvoco"]
    ty = nv["od_types"]
    c.assert_("Nuvoco: 5,853 RRs, 12.79 Mt, 73 ODs = 58 cement goods-shed + 15 clinker siding",
              nv["rrs"] == 5853 and nv["tonnes_mt"] == 12.79 and nv["od_pairs"] == 73
              and ty.get("CEMENT|GOODS SHED", [0])[0] == 58 and ty.get("CLINKER|PRIVATE SIDING", [0])[0] == 15,
              f"{nv['rrs']} RRs, {nv['tonnes_mt']} Mt, {nv['od_pairs']} ODs, {ty}")
    jc = nv["JBCT_CED"]
    c.assert_("P1 pair JBCT -> CED: 1,605 RRs, 2.06 Mt, 274 km, Rs 498.7/t (D1), goods shed",
              jc["rrs"] == 1605 and jc["tonnes_mt"] == 2.06 and jc["km"] == 274 and jc["rs_per_t"] == 498.7
              and jc["siding_type_raw"] == "GOODS SHED", str(jc))
    c.assert_("top Nuvoco pair by tonnes is PCPN -> PMLR (clinker), not JBCT -> CED",
              nv["top_pair_by_tonnes"] == "PCPN->PMLR", nv["top_pair_by_tonnes"])

    # --- station master and geography
    st = S["stations"]
    c.assert_("every located station lies inside India", st["all_inside_india"], f"{st['by_grade']}")
    c.assert_("cement cluster located: all 27 destinations; >=80 % of origin tonnes",
              ce["destinations_located"] == 27 and ce["origin_tonne_share_located"] >= 0.80,
              f"{ce['destinations_located']}/27 destinations; origins {ce['origin_tonne_share_located']:.1%} of tonnes")
    g = S["geo_check"]
    c.assert_("after grade-X removal, pairs failing the location check carry < 1 % of located tonnes",
              g["violation_tonne_share"] < 0.01,
              f"{g['violations_after_X']} pairs, {g['violation_tonne_share']:.2%} of tonnes (flagged in P0_od_table)")
    c.assert_("every grade-X station has independent evidence (PIN district conflicts with erail district)",
              set(st["suspect_X"]) <= set(st["pin_district_conflicts"]),
              f"X {st['suspect_X']} vs conflicts {st['pin_district_conflicts']}")
    pc = np.array(st["pin_check_km"])
    c.assert_("PIN-centroid method: median distance to the serving station <= 10 km",
              len(pc) >= 5 and np.median(pc) <= 10, f"n {len(pc)}, median {np.median(pc):.1f} km, max {pc.max():.1f} km")
    bands = st["circuity_AA_bands_n_p99"]
    c.assert_("threshold 3.0 lies above the A-A circuity 99th percentile in every lead band",
              all(v[1] < 3.0 for v in bands.values()), str(bands))
    ok = od.gc_km.dropna()
    c.assert_("located pairs: median rail/straight-line ratio in a plausible 1.1-1.4 band",
              1.1 <= g["circuity_median"] <= 1.4 and (od.circuity.dropna() > 0).all(),
              f"median {g['circuity_median']}, p05-p95 {g['circuity_p05_p95']}, {len(ok)} pairs")
    _synthetic_geo(c)

    # --- grading and licence rule
    cmap = pd.read_csv(os.path.join(ROOT, "data", "part2", "consignor_map.csv"))
    c.assert_("every cement consignor code is graded; >= 90 % of cement tonnes graded A/B",
              ce["consignors_graded"] == ce["consignors"] and ce["consignor_tonnes_grade_A_or_B"] >= 0.90
              and cmap.grade.isin(["A", "B", "C"]).all(),
              f"{ce['consignors_graded']}/{ce['consignors']} codes; A/B {ce['consignor_tonnes_grade_A_or_B']:.1%} of tonnes")
    c.assert_("every cement OD carries firm grade and both location grades",
              cod.firm_grade.notna().all() and cod.o_grade.notna().all() and cod.d_grade.notna().all(), f"{len(cod)} ODs")
    committed = [f for f in os.listdir(OUT) if f.startswith("P0_") and f.endswith(".csv")]
    has_xy = [f for f in committed if {"lat", "lon"} & set(pd.read_csv(os.path.join(OUT, f), nrows=1).columns)]
    c.assert_("committed P0 outputs carry no coordinates (public station file has no stated licence)",
              not has_xy and set(sg.columns) == {"name", "grade", "basis"}, f"{len(committed)} files; with lat/lon: {has_xy}")

    # --- regression: Part I code untouched
    try:
        diff = subprocess.run(["git", "diff", "--stat", "main", "--", "rtsim/"], cwd=ROOT,
                              capture_output=True, text=True, check=True).stdout.strip()
        c.assert_("rtsim/ is byte-identical to main (Part I model untouched)", diff == "", diff or "no changes")
    except Exception as e:  # not a git checkout, or no main branch
        c.skipped("rtsim/ is byte-identical to main", str(e)[:60])


def _synthetic_geo(c):
    """The location check must catch a planted error and leave correct points alone."""
    from tools.od_table import geography, haversine_km
    c.assert_("haversine: 1 degree of longitude at the equator = 111.19 km",
              near(haversine_km(0.0, 0.0, 0.0, 1.0), 111.19, 0.01), f"{haversine_km(0.0, 0.0, 0.0, 1.0):.2f} km")
    # five stations on a circle of ~1.8 degrees; charged rail km = 1.2 x straight line
    rng = np.random.default_rng(7)
    sm = pd.DataFrame({"lat": 22 + rng.uniform(-1, 1, 5), "lon": 87 + rng.uniform(-1, 1, 5),
                       "grade": "A", "basis": "test"}, index=list("ABCDE"))
    rows = []
    for i in sm.index:
        for j in sm.index:
            if i != j:
                k = 1.2 * haversine_km(sm.at[i, "lat"], sm.at[i, "lon"], sm.at[j, "lat"], sm.at[j, "lon"])
                rows.append(dict(frm=i, to=j, km_min=k, km_median=k, tonnes=1000.0))
    od = pd.DataFrame(rows)
    _, clean, sus0 = geography(od.copy(), sm.copy())
    bad = sm.copy()
    bad.loc["C", ["lat", "lon"]] = [bad.at["C", "lat"] + 3.0, bad.at["C", "lon"]]   # planted error ~330 km
    _, flagged, sus1 = geography(od.copy(), bad)
    c.assert_("location check flags a planted 330 km error and nothing else",
              sus0 == [] and sus1 == ["C"], f"clean {sus0}, planted {sus1}")


def p1(c):
    """P1: door-to-door cost of Nuvoco cement JBCT -> CED and the revealed-preference test (part2/p1_jbct_ced.py)."""
    from part2.cost import (valid_tag, TAGS, ROAD_RATES, SHORT_ANCHORS, X_L_KM, LONG_REF, X_S_KM,
                            unload_demurrage_per_t, calibrate_truck)
    S = json.load(open(os.path.join(OUT, "P1_summary.json")))
    it = pd.read_csv(os.path.join(OUT, "P1_cost_items.csv"))
    cal = pd.read_csv(os.path.join(OUT, "P1_truck_calibration.csv"))
    sc = pd.read_csv(os.path.join(OUT, "P1_scenarios.csv"))
    oat = pd.read_csv(os.path.join(OUT, "P1_oat.csv"))
    be = pd.read_csv(os.path.join(OUT, "P1_breakeven.csv"))
    rp = pd.read_csv(os.path.join(OUT, "P1_rp_validation.csv"))
    I = {k: v["value"] for k, v in S["inputs"].items()}
    R = S["register"]

    bad = it[~it.tag.map(valid_tag) | it.source.isna() | (it.source.astype(str).str.len() < 5)]
    c.assert_(f"every cost item and truck calibration carries a source and a tag from {'/'.join(TAGS)}",
              bad.empty and cal.tag.map(valid_tag).all() and all(valid_tag(v["tag"]) for v in S["inputs"].values()),
              f"{len(it)} items, {len(cal)} calibrations, {len(bad)} without")

    rail = it[it.chain == "rail"]
    c.assert_("base rail total = sum of the rail-chain items; common items (packing, loading, unloading, insurance, "
              "other) are in neither total",
              near(rail.rs_per_t.sum(), S["base"]["C_rail"], 0.01)
              and it[it.chain.str.startswith("common")].shape[0] == 5,
              f"items {rail.rs_per_t.sum():.2f} vs total {S['base']['C_rail']}")

    ok_cal = True
    for r in cal.itertuples():
        t = calibrate_truck(r.short_cost, r.long_rate, r.x_long_km)
        ok_cal &= (near(t.cost(X_S_KM), r.short_cost, 1e-6) and near(t.cost(r.x_long_km), r.long_rate * r.x_long_km, 1e-6)
                   and near(t.f, r.f, 1e-3) and near(t.r, r.r, 1e-5) and t.f >= 0 and t.r > 0)
    c.assert_("truck calibration identity: C(40 km) = survey anchor and C(x_L) = 3.78 x x_L for all "
              f"{len(SHORT_ANCHORS)} x {len(X_L_KM)} calibrations; f >= 0, r > 0", ok_cal and len(cal) == 9,
              f"{len(cal)} calibrations, base f {S['truck']['f']:.1f}, r {S['truck']['r']:.3f}")

    parts = sc[["T1", "W_a", "F", "H_b", "W_b", "T2"]].sum(axis=1)
    truck = lambda x: sc.class_scale * (sc.f_ref + sc.r_ref * x)  # noqa: E731
    road = np.where(sc.variant == "R1", truck(sc.road_km),
                    truck(sc.road_km) + sc.H_b + sc.f_ref + sc.r_ref * sc.d_km)
    c.assert_("ONE truck function: every last mile = f + r d, every road leg = (class factor) x (f + r km), "
              "and every scenario adds up",
              (abs(sc.T2 - (sc.f_ref + sc.r_ref * sc.d_km)) < 1e-3).all() and (abs(road - sc.C_road) < 1e-3).all()
              and (abs(parts - sc.C_rail) < 1e-3).all()
              and np.allclose(sc.class_scale, sc.road_rs_tkm / LONG_REF.value), f"{len(sc)} rows")
    r1 = sc[(sc.variant == "R1") & (sc.class_scale == 1.0)]
    ident = r1.W_a + r1.W_b + r1.H_b + r1.F - r1.r_ref * (r1.road_km - r1.d_km)
    c.assert_("same fixed part on both sides: rail - direct road = W + H_b + F - r x (road km - last-mile km) "
              "for the reference truck", (abs(ident - r1.rail_minus_road) < 1e-3).all(),
              f"{len(r1)} rows, max gap {abs(ident - r1.rail_minus_road).max():.4f} Rs/t")

    det = it[it.chain == "rail freight detail"].rs_per_t.sum()
    c.assert_("rail freight = register (D1, Rs 498.65/t) and its charge heads add up to it",
              near(I["F"], 498.65, 0.01) and near(det, I["F"], 0.01) and R["identity_max_err_rs"] < 1.0,
              f"F {I['F']:.2f}, heads {det:.2f}, basic+other-rebate vs TOTAL FRGT max error Rs {R['identity_max_err_rs']:.2f}")
    if os.path.isdir(os.path.join(ROOT, "data", "raw", "RR_base_IN_freight_details")):
        from tools.od_table import clean_register
        d = clean_register()
        x = d[(d.frm == "JBCT") & (d.to == "CED") & d.rate_ok]
        f_raw = x.freight.sum() / x.tonnes.sum()
        c.assert_("rail freight recomputed from the raw register (sum freight / sum tonnes)",
                  near(f_raw, I["F"], 0.005) and len(x) == R["rrs_rate_valid"], f"{f_raw:.3f} over {len(x)} RRs")
    else:
        c.skipped("rail freight recomputed from the raw register", "needs data/raw")

    g = sc.sort_values("d_km").groupby(["short_anchor", "x_long_km", "road_class", "variant", "delta_km"]).C_rail
    up_d = g.apply(lambda s: bool(np.all(np.diff(s.values) > 0)) if len(s) > 1 else True)
    g2 = sc.sort_values("road_rs_tkm").groupby(["short_anchor", "x_long_km", "d_km", "variant", "delta_km"]).C_road
    up_r = g2.apply(lambda s: bool(np.all(np.diff(s.values) > 0)))
    wb = oat[oat.input.str.startswith("unloading detention")].C_rail.values
    c.assert_("monotone: rail cost rises with last-mile km; road cost rises with the truck class cost; demurrage "
              "rises with detention", up_d.all() and up_r.all() and np.all(np.diff(wb) > 0),
              f"{up_d.sum()}/{len(up_d)} and {up_r.sum()}/{len(up_r)} groups")

    l6 = pd.read_csv(os.path.join(ROOT, "results", "layer6_C1_commodity_baseline.csv"))
    cem = l6[l6.commodity.str.startswith("CEMENT")].iloc[0]
    c.assert_("W_a = Part I Layer 6 bagged-cement demurrage per rake / tonnes per rake (RTSIM, unchanged)",
              near(I["W_a"], cem.demurrage_per_rake / cem.t_per_rake, 1e-3),
              f"{I['W_a']:.3f} = {cem.demurrage_per_rake:,.2f} / {cem.t_per_rake:,.2f}")
    e = 16.6166667 - 9.0
    hand = (150 * min(e, 6) + 165 * max(0.0, e - 6)) / R["t_per_wagon"]
    c.assert_("W_b by hand: (150 x 6 h + 165 x 1.62 h) / t per wagon = rtsim graded_demurrage per tonne",
              near(hand, I["W_b"], 0.01) and near(unload_demurrage_per_t(16.6166667, 9.0, R["t_per_wagon"]), hand, 0.01),
              f"hand {hand:.3f}, model {I['W_b']:.3f} Rs/t")

    r_h = (3.78 * 300 - 536) / (300 - 40)
    f_h = 536 - 40 * r_h
    hand_rail = 0.0 + I["W_a"] + 498.6513 + 190 + hand + (f_h + 40 * r_h)
    hand_road = f_h + r_h * S["road_km"]
    c.assert_("hand check of the base case (truck through Rs 536 at 40 km and 3.78 Rs/t-km at 300 km; "
              "direct road 284.9 km)",
              near(hand_rail, S["base"]["C_rail"], 0.05) and near(hand_road, S["base"]["C_road_R1"], 0.05),
              f"f {f_h:.1f}, r {r_h:.3f}; rail {hand_rail:.2f} vs {S['base']['C_rail']}, "
              f"road {hand_road:.2f} vs {S['base']['C_road_R1']}")

    fit, k = S["fit"], S["road_over_rail"]
    ok_root, n_root = True, 0
    for r in be.itertuples():
        ref = calibrate_truck(SHORT_ANCHORS[r.short_anchor].value, LONG_REF.value, r.x_long_km)
        s_k = r.road_rs_tkm / LONG_REF.value
        E1 = r.C_rail - I["F"]
        diff = lambda L: E1 + fit["a"] + fit["b"] * L - s_k * (ref.f + ref.r * k * L)  # noqa: E731
        if pd.notna(r.lead_star_R1_km) and r.lead_star_R1_km > 0:
            n_root += 1
            ok_root &= diff(r.lead_star_R1_km - 10) > 0 > diff(r.lead_star_R1_km + 10)
        elif pd.notna(r.lead_star_R1_km):
            ok_root &= diff(0) <= 0 and diff(3000) < 0
        else:
            ok_root &= diff(0) > 0 and diff(3000) > 0
    c.assert_("break-even lead: rail - road changes sign at every root; 'rail cheaper at every lead' and "
              "'road cheaper at every lead' hold at 0 and 3,000 km", ok_root, f"{n_root} roots in {len(be)} rows")
    c.assert_("cement freight fit F = a + b x km: R2 >= 0.95 and predicts the pair within 5 % of the register",
              fit["r2"] >= 0.95 and abs(fit["pred_at_pair"] / I["F"] - 1) < 0.05,
              f"F = {fit['a']:.1f} + {fit['b']:.3f} x km, R2 {fit['r2']}, pair {fit['pred_at_pair']} vs {I['F']:.1f}")
    c.assert_("road km plausible: road / straight line in 1.1-1.5 and road / rail km in 0.9-1.2",
              1.1 <= S["road_over_straight"] <= 1.5 and 0.9 <= k <= 1.2,
              f"{S['road_km']} km road, ratios {S['road_over_straight']:.2f} and {k:.2f}")
    c.assert_("every CITED road source appears in the grid; truck-size classes 1.51 / 3.78 / 11.03 Rs/t-km present",
              set(sc.road_class) == set(ROAD_RATES) and {1.51, 3.78, 11.03} <= set(sc.road_rs_tkm.round(2)),
              f"{sc.road_class.nunique()} road sources")

    # revealed-preference test
    cod = pd.read_csv(os.path.join(OUT, "P0_cement_ods.csv")).dropna(subset=["rs_per_t"])
    T = cod.tonnes.sum()
    n_scen = len(SHORT_ANCHORS) * len(X_L_KM) * len(ROAD_RATES) * 2 * 2
    c.assert_("revealed preference: every scenario covers all rate-valid cement ODs and tonnes; shares in [0, 1]",
              len(rp) == n_scen and (rp.ods == len(cod)).all() and np.allclose(rp.tonnes_mt, T / 1e6)
              and rp.rail_cheaper_share.between(0, 1).all(), f"{len(rp)} scenarios x {len(cod)} ODs, {T/1e6:.2f} Mt")
    ref = calibrate_truck(536.0, 3.78, 300.0)
    loc = cod.gc_km.notna() & ~cod.geo_violation.fillna(False).astype(bool)
    n_cheaper, t_cheaper = 0, 0.0
    for o in cod.itertuples():                       # independent per-OD loop, base case, direct road
        road_km = o.gc_km * S["road_over_straight"] if loc[o.Index] else o.km_median * k
        if I["W_a"] + I["W_b"] + o.rs_per_t + 190.0 + ref.cost(40) < ref.cost(road_km):
            n_cheaper, t_cheaper = n_cheaper + 1, t_cheaper + o.tonnes
    c.assert_("revealed preference recomputed OD by OD (base calibration, average truck, direct road)",
              near(t_cheaper / T, S["rp_validation"]["base_R1"], 0.0005),
              f"{n_cheaper} ODs, {t_cheaper / T:.3f} of tonnes vs {S['rp_validation']['base_R1']}")
    p1files = [f for f in os.listdir(OUT) if f.startswith("P1_") and f.endswith(".csv")]
    with_xy = [f for f in p1files if {"lat", "lon"} & set(pd.read_csv(os.path.join(OUT, f), nrows=1).columns)]
    c.assert_("committed P1 outputs carry no coordinates", not with_xy, f"{len(p1files)} files")


def figures(c):
    """Every committed Part II figure is byte-reproducible: no timestamp, no software version."""
    import re
    import struct
    bad = []
    figs = sorted(f for f in os.listdir(OUT) if f.startswith("fig_") and f.endswith((".pdf", ".png")))
    for f in figs:
        b = open(os.path.join(OUT, f), "rb").read()
        if f.endswith(".pdf"):
            if re.search(rb"/(CreationDate|ModDate|Producer|Creator)\b", b):
                bad.append(f)
        else:
            i = 8
            while i < len(b):
                n = struct.unpack(">I", b[i:i + 4])[0]
                if b[i + 4:i + 8] in (b"tIME", b"tEXt", b"iTXt", b"zTXt"):
                    bad.append(f)
                    break
                i += 12 + n
    c.assert_("figure files carry no timestamp or software version (PDF info, PNG text/time chunks)",
              not bad and len(figs) >= 6, f"{len(figs)} files; with metadata: {bad}")


def main():
    ok = True
    if not os.path.exists(os.path.join(OUT, "P0_summary.json")):
        print("results/part2/P0_summary.json missing: run tools/od_table.py first")
        return 1
    c = Check("Part II - P0 data foundation (tools/od_table.py)")
    p0(c)
    ok &= c.report()
    if os.path.exists(os.path.join(OUT, "P1_summary.json")):
        c = Check("Part II - P1 door-to-door cost JBCT -> CED + revealed preference (part2/p1_jbct_ced.py)")
        p1(c)
        ok &= c.report()
    else:
        print("results/part2/P1_summary.json missing: run part2/p1_jbct_ced.py")
        ok = False
    c = Check("Part II - figure files (part2/figures/)")
    figures(c)
    ok &= c.report()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
