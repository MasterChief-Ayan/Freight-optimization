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
    """P1: door-to-door cost JBCT -> CED, validation V1/V2, LOMO and stress test (part2/p1_jbct_ced.py)."""
    from part2.cost import (valid_tag, TAGS, BAND_SCHEDULES, TRUCK_CLASS, CITY_TRUCK_RATE, band_rate, long_haul,
                            handling_levels, unload_demurrage_per_t, CWC_FILE, EAST, NATIONAL, SMALL_TRUCK_RATE,
                            MEDIUM_TRUCK_RATE, CITY_SMALL_SHARE)
    import part2.p1_jbct_ced as P1
    S = json.load(open(os.path.join(OUT, "P1_summary.json")))
    rd = lambda f: pd.read_csv(os.path.join(OUT, f))  # noqa: E731
    it, sc, oat, be = rd("P1_cost_items.csv"), rd("P1_scenarios.csv"), rd("P1_oat.csv"), rd("P1_breakeven.csv")
    v1, bands, lomo, st = rd("P1_v1_validation.csv"), rd("P1_v2_bands.csv"), rd("P1_lomo.csv"), rd("P1_stress.csv")
    I = {k: v["value"] for k, v in S["inputs"].items()}
    R = S["register"]

    bad = it[~it.tag.map(valid_tag) | it.source.isna() | (it.source.astype(str).str.len() < 5)]
    c.assert_(f"every cost item carries a source and a tag from {'/'.join(TAGS)}; every stress factor has a source",
              bad.empty and all(valid_tag(v["tag"]) for v in S["inputs"].values())
              and st.source.notna().all(), f"{len(it)} items, {len(st)} stress factors, {len(bad)} without")
    rail = it[it.chain == "rail"]
    c.assert_("base rail total = sum of the rail-chain items; common items (packing, loading, unloading, insurance, "
              "other) are in neither total",
              near(rail.rs_per_t.sum(), S["base"]["C_rail"], 0.01)
              and it[it.chain.str.startswith("common")].shape[0] == 5,
              f"items {rail.rs_per_t.sum():.2f} vs total {S['base']['C_rail']}")

    cwc = pd.read_csv(CWC_FILE)
    HL = handling_levels()
    east = cwc[cwc.region == "East"]
    c.assert_("goods-shed transfer from the CWC tariff: transfer = wagon-to-stack + stack-to-truck for all 16 RWCs; "
              "base = Dankuni 91 + 91, low/high = East min/max",
              len(cwc) == 16 and np.allclose(cwc.transfer_rs_t, cwc.wagon_to_stack_rs_t + cwc.stack_to_truck_rs_t)
              and HL["base"].value == 182 and HL["low"].value == east.transfer_rs_t.min()
              and HL["high"].value == east.transfer_rs_t.max() and near(I["H_gs"], 182, 1e-9),
              f"low {HL['low'].value}, base {HL['base'].value}, high {HL['high'].value}")
    cited = {EAST: [7.14, 6.77, 4.51, 4.35, 4.35, 2.62], NATIONAL: [7.14, 6.77, 4.51, 3.31, 2.95, 3.06, 3.04]}
    cont = all(b[i][1] == b[i + 1][0] and b[0][0] == 0 and np.isinf(b[-1][1])
               for b in BAND_SCHEDULES.values() for i in range(len(b) - 1))
    c.assert_("long-haul band rates as cited (v9: NCAER Fig 4.13 classes 7.14 / 6.77 / 4.51 below 200 km in both "
              "schedules; East 4.35 / 4.35 / 2.62 above; National 3.31 / 2.95 / 3.06 / 3.04 above) and the bands cover "
              "0 km to infinity without gaps",
              cont and all([x[2].value for x in BAND_SCHEDULES[k]] == v for k, v in cited.items()),
              f"{sum(len(b) for b in BAND_SCHEDULES.values())} bands")

    lh = np.array([TRUCK_CLASS[r.truck].value * band_rate(r.road_km, r.schedule) * r.road_km for r in sc.itertuples()])
    rail_sum = sc[["T1", "W_a", "W_b", "F", "H", "C_city"]].sum(axis=1)
    road = np.where(sc.variant == "via depot", lh + sc.H + sc.C_city, lh)
    mix = CITY_SMALL_SHARE.value * SMALL_TRUCK_RATE.value + (1 - CITY_SMALL_SHARE.value) * MEDIUM_TRUCK_RATE.value
    c.assert_("each leg from its own source in every scenario row: city truck = (0.8 x 11.03 + 0.2 x 3.61) x d, last "
              "mile 10 / 20 / 30 km, long haul = class factor x band rate x km, road via depot = long haul + transfer "
              "+ city truck, direct = long haul",
              near(mix, 9.546, 1e-9) and near(CITY_TRUCK_RATE.value, mix, 1e-12) and set(sc.d_km) == {10, 20, 30}
              and np.allclose(sc.C_city, mix * sc.d_km) and np.allclose(lh, sc.long_haul)
              and np.allclose(rail_sum, sc.C_rail) and np.allclose(road, sc.C_road)
              and set(sc.H) == {v.value for v in HL.values()}, f"{len(sc)} rows")

    mt = pd.read_csv(os.path.join(ROOT, "data", "part2", "market_type.csv"))
    cm = pd.read_csv(os.path.join(OUT, "P0_cement_markets.csv"))
    metro = set(mt[mt.market_type == "metro"].code)
    c.assert_("market types: all 27 cement markets classified; metro = the Kolkata Police markets (TP/25), CED among them",
              set(cm.to) == set(mt.code) and metro == {"CED", "NACC"} and S["pair_market_type"] == "metro"
              and mt[mt.market_type == "metro"].basis.str.contains("TP/25").all(),
              f"{len(mt)} markets, metro {sorted(metro)}")

    det = it[it.chain == "rail freight detail"].rs_per_t.sum()
    c.assert_("rail freight = register (D1, Rs 498.65/t, ex-GST) and its charge heads add up to it",
              near(I["F"], 498.65, 0.01) and near(det, I["F"], 0.01) and R["identity_max_err_rs"] < 1.0,
              f"F {I['F']:.2f}, heads {det:.2f}")
    if os.path.isdir(os.path.join(ROOT, "data", "raw", "RR_base_IN_freight_details")):
        from tools.od_table import clean_register
        d = clean_register()
        x = d[(d.frm == "JBCT") & (d.to == "CED") & d.rate_ok]
        f_raw = x.freight.sum() / x.tonnes.sum()
        c.assert_("rail freight recomputed from the raw register (sum freight / sum tonnes)",
                  near(f_raw, I["F"], 0.005) and len(x) == R["rrs_rate_valid"], f"{f_raw:.3f} over {len(x)} RRs")
    else:
        c.skipped("rail freight recomputed from the raw register", "needs data/raw")

    g = sc.sort_values("d_km").groupby(["schedule", "truck", "handling", "variant", "delta_km"]).C_rail
    up_d = g.apply(lambda q: bool(np.all(np.diff(q.values) > 0)) if len(q) > 1 else True)
    dr = sc[(sc.variant == "direct")].sort_values("delta_km").groupby(["schedule", "truck", "handling", "d_km"]).C_road
    up_x = dr.apply(lambda q: bool(np.all(np.diff(q.values) > 0)))
    wb = oat[oat.input.str.startswith("unloading detention")].C_rail.values
    c.assert_("monotone: rail cost rises with last-mile km; direct road cost rises with road km; demurrage rises "
              "with detention", up_d.all() and up_x.all() and np.all(np.diff(wb) > 0),
              f"{up_d.sum()}/{len(up_d)} and {up_x.sum()}/{len(up_x)} groups")

    l6 = pd.read_csv(os.path.join(ROOT, "results", "layer6_C1_commodity_baseline.csv"))
    cem = l6[l6.commodity.str.startswith("CEMENT")].iloc[0]
    e = 16.6166667 - 9.0
    hand_wb = (150 * min(e, 6) + 165 * max(0.0, e - 6)) / R["t_per_wagon"]
    c.assert_("W_a = Part I Layer 6 bagged-cement demurrage per tonne; W_b by hand = rtsim graded demurrage per tonne",
              near(I["W_a"], cem.demurrage_per_rake / cem.t_per_rake, 1e-3) and near(hand_wb, I["W_b"], 0.01)
              and near(unload_demurrage_per_t(16.6166667, 9.0, R["t_per_wagon"]), hand_wb, 0.01),
              f"W_a {I['W_a']:.3f}, W_b {I['W_b']:.3f}")
    hand_rail = 0.0 + I["W_a"] + 498.6513 + 182 + hand_wb + 9.546 * 20
    hand_road = 4.35 * S["road_km"] + 182 + 9.546 * 20
    hand_dir = 4.35 * S["road_km"]
    c.assert_("hand check of the base case: rail = W_a + 498.65 + 182 + W_b + 9.546 x 20; road via depot = "
              "4.35 x 284.9 + 182 + 9.546 x 20; direct = 4.35 x 284.9",
              near(hand_rail, S["base"]["C_rail"], 0.05) and near(hand_road, S["base"]["C_road"], 0.05)
              and near(hand_dir, S["base"]["C_road_direct"], 0.05),
              f"rail {hand_rail:.2f}, via depot {hand_road:.2f}, direct {hand_dir:.2f}")

    fit, k = S["fit"], S["road_over_rail"]
    W, H = S["W_a"] + S["W_b_levels"]["mid"], 182.0
    ok_x, n_x = True, 0
    Lg = np.arange(20, 1701, 1.0)                    # same lead grid as part2/p1_jbct_ced.py section 4
    for r in be.itertuples():
        listed = [float(t.split(" ")[0]) for t in
                  (r.crossings_km.split(";") if isinstance(r.crossings_km, str) and r.crossings_km else [])]
        f_ = np.array([W + fit["a"] + fit["b"] * L + H + mix * r.d_km - (
            TRUCK_CLASS[r.truck].value * band_rate(L * k, r.schedule) * L * k
            + (H + mix * r.d_km if r.market_type == "metro" else 0.0)) for L in Lg])
        sc_i = np.where((f_[:-1] > 0) != (f_[1:] > 0))[0]          # independent sign changes on the grid
        n_x += len(listed)
        ok_x &= len(sc_i) == len(listed) and all(Lg[i] - 0.5 <= x <= Lg[i + 1] + 0.5 for i, x in zip(sc_i, listed))
    c.assert_("break-even leads: the listed crossings are exactly the sign changes of rail - road, recomputed on the "
              "1 km lead grid (count and position)", ok_x and n_x > 0, f"{n_x} crossings in {len(be)} rows")
    c.assert_("cement freight fit F = a + b x km: R2 >= 0.95 and predicts the pair within 5 % of the register",
              fit["r2"] >= 0.95 and abs(fit["pred_at_pair"] / I["F"] - 1) < 0.05,
              f"F = {fit['a']:.1f} + {fit['b']:.3f} x km, R2 {fit['r2']}")
    c.assert_("road km plausible: road / straight line in 1.1-1.5 and road / rail km in 0.9-1.2",
              1.1 <= S["road_over_straight"] <= 1.5 and 0.9 <= k <= 1.2,
              f"{S['road_km']} km road, ratios {S['road_over_straight']:.2f} and {k:.2f}")

    cod = pd.read_csv(os.path.join(OUT, "P0_cement_ods.csv")).dropna(subset=["rs_per_t"])
    T = cod.tonnes.sum()
    c.assert_("V1 scenarios cover all rate-valid cement ODs and tonnes (2 x 3 x 3 x 3 x 3 rules x 2 road-km bases)",
              len(v1) == 324 and (v1.ods == len(cod)).all() and np.allclose(v1.tonnes_mt, T / 1e6)
              and v1.rail_cheaper_share.between(0, 1).all(), f"{len(v1)} scenarios x {len(cod)} ODs")
    typ = dict(zip(mt.code, mt.market_type))
    loc = cod.gc_km.notna() & ~cod.geo_violation.fillna(False).astype(bool)
    osrm = pd.read_csv(os.path.join(ROOT, "data", "part2", "road_km_osrm.csv"))
    okm = {(a, b): x for a, b, x in zip(osrm["from"], osrm["to"], osrm.road_km)}
    scope = np.array([typ[o.to] == "non-metro" and 100 <= o.km_median < 500 for o in cod.itertuples()])
    want = {(a, b) for a, b in zip(cod.frm[scope & loc], cod.to[scope & loc])}
    gc_m = cod.set_index(["frm", "to"]).gc_km
    ratio = np.array([okm[q] / gc_m[q] for q in okm])
    O = S["osrm"]
    c.assert_("OSRM road km (frozen v7 scope): one distance for every located non-metro OD with rail lead 100-500 km "
              "and for no other OD, road >= straight line, coverage as reported, no coordinates in the file",
              set(okm) == want and len(okm) == len(osrm) and ratio.min() >= 1.0
              and O["measured"]["ods"] == len(want) and O["scope"]["ods"] == int(scope.sum())
              and O["fallback"]["no_route"] == 0 and not {"lat", "lon"} & set(osrm.columns),
              f"{len(okm)} of {int(scope.sum())} scope ODs; road / straight line {ratio.min():.2f}-{ratio.max():.2f}")
    t_ok, t_pay = 0.0, 0.0
    for o in cod.itertuples():                       # independent OD-by-OD recomputation, base specification
        q = (o.frm, o.to)
        x = okm[q] if q in want else (o.gc_km * S["road_over_straight"] if loc[o.Index] else o.km_median * k)
        lh_o = long_haul(x)
        road_o = lh_o + H + 9.546 * 20 if typ[o.to] == "metro" else lh_o
        if W + o.rs_per_t + H + 9.546 * 20 < road_o:
            t_ok += o.tonnes
        pay_road = lh_o + H if typ[o.to] == "metro" else lh_o          # payer view: the dealer pays the last mile
        if W + o.rs_per_t + H < pay_road:
            t_pay += o.tonnes
    c.assert_("V1 recomputed OD by OD (base: East rates with NCAER classes below 200 km, fleet average, Dankuni "
              "transfer, truck mix x 20 km, market rule, OSRM road km where measured)",
              near(t_ok / T, S["v1"]["base"], 0.0005), f"{t_ok / T:.3f} vs {S['v1']['base']}")
    pv = S["reported_apart"]["payer view: dealer pays the last mile"]
    c.assert_("payer view recomputed OD by OD: rail delivered at the goods shed (W + F + transfer) against direct long "
              "haul (non-metro) or long haul + depot transfer (metro)",
              near(t_pay / T, pv["v1_in_sample"], 0.0005), f"{t_pay / T:.3f} vs {pv['v1_in_sample']}")
    g9 = rd("P1_v1_groups.csv")
    od = rd("P1_v1_road_km.csv")
    grp_of = np.where(od.market_type == "metro", "Kolkata", np.where(od.km_median >= 300, "non-metro >= 300 km",
                                                                      "non-metro < 300 km"))
    gb = g9[g9.setting == "base (pass rule)"].set_index("group")
    ok_g = all(near(gb.loc[gname, "v1_in_sample"], od.tonnes[(grp_of == gname) & od.rail_cheaper].sum()
                    / od.tonnes[grp_of == gname].sum(), 0.0005)
               and near(gb.loc[gname, "tonnes_mt"], od.tonnes[grp_of == gname].sum() / 1e6, 1e-6)
               for gname in ("Kolkata", "non-metro >= 300 km", "non-metro < 300 km"))
    parts = gb.drop(index="all")
    oos_all = float((parts.v1_out_of_sample * parts.tonnes_mt).sum() / parts.tonnes_mt.sum())
    c.assert_("v9 groups: Kolkata / non-metro >= 300 km / non-metro < 300 km partition the 427 ODs and all tonnes; "
              "in-sample group V1 recomputed from the OD file; group out-of-sample V1 adds up to the LOMO value",
              ok_g and parts.ods.sum() == len(od) == len(cod) and near(parts.tonnes_mt.sum(), T / 1e6, 1e-6)
              and near(oos_all, S["frozen_rule_v9"]["lomo_out_of_sample_v1"], 0.0005)
              and near(gb.loc["all", "v1_out_of_sample"], oos_all, 1e-5),
              " ; ".join(f"{gname} {r_.v1_in_sample:.3f}/{r_.v1_out_of_sample:.3f}" for gname, r_ in parts.iterrows()))

    always_rail, always_road = np.ones(len(P1.GRID)), np.zeros(len(P1.GRID))
    step = (P1.GRID >= 400).astype(float)
    c.assert_("V2 is two-sided: a model that always says rail fails, one that always says road fails, a step at "
              "400 km passes", not P1.v2_test(always_rail)["passes"] and not P1.v2_test(always_road)["passes"]
              and P1.v2_test(step)["passes"], "unit test of the test")
    nb = bands[bands.market_type == "non-metro"]
    flags_ok = all(bool(r.v2_passes) == bool(r["share_50-250"] <= 0.5 and r["share_700-1500"] >= 0.5
                                              and pd.notna(r.l50_km) and 250 <= r.l50_km <= 700)
                   for _, r in nb.iterrows())
    c.assert_("V2 pass flags follow the published thresholds (road below 250 km, rail above 700 km, crossing inside)",
              flags_ok and len(nb) == 18, f"{int(nb.v2_passes.sum())} of {len(nb)} specifications pass")

    per = lomo.groupby("road_km_basis")
    none_ok = lomo[lomo.specs_passing_v2 == 0]
    fallback_ok = ((none_ok.chosen_schedule == P1.SCHEDULE_BASE) & (none_ok.chosen_handling == "base")
                   & (none_ok.chosen_d_km == P1.D_BASE)).all()
    c.assert_("leave-one-market-out: per road-km basis, each of the 27 markets is left out exactly once and all tonnes "
              "are scored; a fold where no specification passes V2 on its training markets uses the documented "
              "fallback (base specification) and is counted in the summary",
              all(len(g) == 27 and g.market_left_out.nunique() == 27 and near(g.tonnes_mt.sum(), T / 1e6, 1e-6)
                  for _, g in per) and fallback_ok and len(none_ok) == S["lomo"]["folds_with_no_v2_spec"],
              f"{len(lomo)} folds, {len(none_ok)} with no V2-passing specification; out-of-sample V1 "
              f"{S['v1']['lomo_out_of_sample']}")
    s0 = st[st.id == "S0"].iloc[0]
    lim = st[st.change == "LIMIT"]
    c.assert_("stress test: S0 reproduces the base (pair and V1); limits carry no numbers",
              near(s0.pair_rail_minus_road, S["base"]["rail_minus_road"], 0.01) and near(s0.v1_share, S["v1"]["base"],
                                                                                          0.0005)
              and lim.v1_share.isna().all() and len(lim) == 2, f"{len(st) - 1} factors, {len(lim)} limits")
    p1files = [f for f in os.listdir(OUT) if f.startswith("P1_") and f.endswith(".csv")]
    with_xy = [f for f in p1files if {"lat", "lon"} & set(pd.read_csv(os.path.join(OUT, f), nrows=1).columns)]
    c.assert_("committed P1 outputs carry no coordinates", not with_xy, f"{len(p1files)} files")


def p2(c):
    """P2: door-to-door cost over the 27 cement markets, three groups (part2/p2_cement_markets.py)."""
    from part2.cost import long_haul, CITY_TRUCK_RATE
    S1 = json.load(open(os.path.join(OUT, "P1_summary.json")))
    S = json.load(open(os.path.join(OUT, "P2_summary.json")))
    od = pd.read_csv(os.path.join(OUT, "P2_od_costs.csv"))
    mk = pd.read_csv(os.path.join(OUT, "P2_markets.csv"))
    gr = pd.read_csv(os.path.join(OUT, "P2_groups.csv")).set_index("group")
    p1od = pd.read_csv(os.path.join(OUT, "P1_v1_road_km.csv"))
    cod = pd.read_csv(os.path.join(OUT, "P0_cement_ods.csv")).dropna(subset=["rs_per_t"])
    T = cod.tonnes.sum()
    c.assert_("P2 covers the 427 rate-valid cement ODs, 27 markets and all their tonnes; market-group rows add up",
              len(od) == len(cod) == 427 and od.to.nunique() == 27 and near(od.tonnes.sum(), T, 1e-3)
              and near(mk.tonnes_mt.sum(), T / 1e6, 1e-6) and len(od.merge(cod[["frm", "to"]], on=["frm", "to"])) == 427,
              f"{len(od)} ODs, {od.to.nunique()} markets, {od.tonnes.sum() / 1e6:.3f} Mt, {len(mk)} market-group rows")
    W_a, W_b, H, d = S1["W_a"], S1["W_b_levels"]["mid"], 182.0, 20.0
    city = CITY_TRUCK_RATE.value * d
    rail = W_a + od.rs_per_t + H + W_b + city
    lh = np.array([long_haul(x) for x in od.road_km])
    road = np.where(od.market_type == "metro", lh + H + city, lh)
    c.assert_("P2 costs recomputed per OD: rail = W_a + F + 182 + W_b + 9.546 x 20; road = long haul (direct) or long "
              "haul + 182 + city leg (Kolkata, via depot); ends = W_a + 182 + W_b + city leg",
              np.allclose(rail, od.C_rail, atol=1e-4) and np.allclose(road, od.C_road, atol=1e-4)
              and np.allclose(od.ends, W_a + H + W_b + city, atol=1e-4) and near(S["ends_rs_t"], 421.25, 0.01),
              f"ends {S['ends_rs_t']} Rs/t; city leg {city:.2f}")
    m1 = od.merge(p1od[["frm", "to", "rail_cheaper", "road_km"]], on=["frm", "to"], suffixes=("", "_p1"))
    c.assert_("P2 verdicts equal the P1 v9 base per OD (same road km, same rail-cheaper flag); group shares equal "
              "the P1 v9 in-sample group V1",
              (m1.rail_cheaper_p2 == m1.rail_cheaper).all() and np.allclose(m1.road_km, m1.road_km_p1)
              and all(near(gr.loc[g, "rail_cheaper_share"], S1["frozen_rule_v9"]["groups"][g]["v1_in_sample"], 0.0005)
                      for g in ("Kolkata", "non-metro >= 300 km", "non-metro < 300 km", "all")),
              f"{int(m1.rail_cheaper_p2.sum())} ODs rail-cheaper")
    grp = np.where(od.market_type == "metro", "Kolkata", np.where(od.km_median >= 300, "non-metro >= 300 km",
                                                                   "non-metro < 300 km"))
    want = {g: ("finding" if S1["frozen_rule_v9"]["groups"][g]["passes_v1"] else "direction only")
            for g in ("Kolkata", "non-metro >= 300 km", "non-metro < 300 km")}
    c.assert_("reporting rule: groups as defined in ledger v9; status = finding where the group's P1 V1 passes, "
              "'direction only' where it fails (non-metro < 300 km); market rows carry their group's status",
              (od.group == grp).all() and all(od.status[od.group == g].eq(st).all() for g, st in want.items())
              and all(mk.status[mk.group == g].eq(st).all() for g, st in want.items())
              and want["non-metro < 300 km"] == "direction only",
              str(want))
    c1 = float(od.tonnes[od.ends >= od.rs_per_t].sum() / od.tonnes.sum())
    ok_m = all(near(r.tonnes_mt, od.tonnes[(od.to == r.to) & (od.group == r.group)].sum() / 1e6, 1e-6)
               and near(r.rail_minus_road_tw, np.average(od.rail_minus_road[(od.to == r.to) & (od.group == r.group)],
                                                         weights=od.tonnes[(od.to == r.to) & (od.group == r.group)]),
                        1e-3) for r in mk.itertuples())
    par = np.abs(od.C_rail - od.C_road) <= 0.15 * od.C_road
    ok_p = (par == od.near_parity).all() and all(
        near(S["v1_v2_finding"]["near_parity_share"][g], od.tonnes[par & (od.group == g)].sum()
             / od.tonnes[od.group == g].sum(), 0.0005) for g in ("Kolkata", "non-metro >= 300 km", "non-metro < 300 km"))
    c.assert_("C1 share, near-parity share (|rail - road| <= 15 % of road) and market-group aggregates recomputed from "
              "the OD table (tonnes, tonne-weighted rail - road)",
              near(c1, S["c1"]["share_all"], 0.0005) and ok_m and ok_p,
              f"C1 share {c1:.3f}; near parity {S['v1_v2_finding']['near_parity_share']}; {len(mk)} rows")
    files = [f for f in os.listdir(OUT) if f.startswith("P2_") and f.endswith(".csv")]
    with_xy = [f for f in files if {"lat", "lon"} & set(pd.read_csv(os.path.join(OUT, f), nrows=1).columns)]
    c.assert_("committed P2 outputs carry no coordinates", not with_xy, f"{len(files)} files")


def p3(c):
    """P3: uncertainty over declared input ranges, by group (part2/p3_uncertainty.py; docs/P3_DESIGN.md).
    Recomputed here without the P3 code: scalar long-haul rates, the Part I demurrage function, cost.crossings."""
    from scipy.stats import kendalltau
    from part2.cost import long_haul, crossings, EAST, NATIONAL, UNLOAD_DETENTION_H
    from rtsim.accounting import graded_demurrage
    from rtsim.config import Config
    S1 = json.load(open(os.path.join(OUT, "P1_summary.json")))
    S = json.load(open(os.path.join(OUT, "P3_summary.json")))
    dr = pd.read_csv(os.path.join(OUT, "P3_draws.csv"))
    gr = pd.read_csv(os.path.join(OUT, "P3_groups.csv"))
    odr = pd.read_csv(os.path.join(OUT, "P3_od_robustness.csv"))
    od = pd.read_csv(os.path.join(OUT, "P1_v1_road_km.csv")).merge(
        pd.read_csv(os.path.join(OUT, "P2_od_costs.csv"))[["frm", "to", "group", "C_rail", "C_road"]], on=["frm", "to"])
    mk2 = pd.read_csv(os.path.join(OUT, "P2_markets.csv"))
    INP = ("d_km", "small_share", "H", "detention_h", "lam", "k_line", "k_rail")
    G = ("Kolkata", "non-metro >= 300 km", "non-metro < 300 km")
    hl, cq = S1["handling_levels"], S1["osrm"]["circuity"]
    want_full = {"d_km": (10, 30), "small_share": (0.6, 1.0), "H": (hl["low"], hl["high"]),
                 "detention_h": (UNLOAD_DETENTION_H["low"].value, UNLOAD_DETENTION_H["high"].value), "lam": (0, 1),
                 "k_line": (cq["road_over_straight"]["tonne_weighted_quantiles"]["0.1"],
                            cq["road_over_straight"]["tonne_weighted_quantiles"]["0.9"]),
                 "k_rail": (cq["road_over_rail"]["tonne_weighted_quantiles"]["0.1"],
                            cq["road_over_rail"]["tonne_weighted_quantiles"]["0.9"])}
    from scipy.stats import qmc
    ok, bad = True, []
    for rng in ("inner", "full"):
        q = dr[(dr.range == rng) & (dr.group == "all")]
        ok &= len(q) == 2000 and q.draw.tolist() == list(range(1, 2001))
        u = qmc.LatinHypercube(d=7, seed=S["sampling"]["seeds"][rng]).random(2000)   # regenerated from the seed
        for j, (k, (lo, hi)) in enumerate(want_full.items()):
            if rng == "inner":
                lo, hi = lo + 0.25 * (hi - lo), lo + 0.75 * (hi - lo)
            x = q[k].values
            good = (x >= lo - 1e-6).all() and (x <= hi + 1e-6).all() and np.allclose(lo + u[:, j] * (hi - lo), x,
                                                                                      atol=1e-6)
            good &= len(set(np.floor(u[:, j] * 2000).astype(int))) == 2000          # one draw per stratum
            good &= near(S["ranges"][rng][k][0], lo, 1e-4) and near(S["ranges"][rng][k][1], hi, 1e-4)
            if not good:
                bad.append(f"{rng}:{k}")
            ok &= good
    c.assert_("P3 design as declared (docs/P3_DESIGN.md): 2 ranges x 2,000 draws; each input inside its range (full = "
              "CWC East, E23, OSRM p10-p90 ...; inner = middle half); draws regenerated from the declared seeds; Latin "
              "hypercube: one draw per 1/2,000 stratum of every input",
              ok, f"bad: {bad}" if bad else "7 inputs x 2 ranges")

    def costs(p):
        W_b = graded_demurrage(max(0.0, p["detention_h"] - 9.0), Config()) / S1["register"]["t_per_wagon"]
        city = (p["small_share"] * 11.03 + (1 - p["small_share"]) * 3.61) * p["d_km"]
        x = np.where(od.road_basis == "OSRM", od.osrm_km,
                     np.where(od.road_basis.str.startswith("straight"), od.gc_km * p["k_line"],
                              od.km_median * p["k_rail"]))
        lh = np.array([p["lam"] * long_haul(v, EAST) + (1 - p["lam"]) * long_haul(v, NATIONAL) for v in x])
        metro = (od.market_type == "metro").values
        ends = S1["W_a"] + p["H"] + W_b + city
        return od.rs_per_t.values + ends, np.where(metro, lh + p["H"] + city, lh), ends

    base = dict(d_km=20.0, small_share=0.8, H=182.0, detention_h=UNLOAD_DETENTION_H["mid"].value, lam=1.0,
                k_line=S1["road_over_straight"], k_rail=S1["road_over_rail"])
    r0, d0, _ = costs(base)
    err = max(np.abs(r0 - od.C_rail).max(), np.abs(d0 - od.C_road).max())
    c.assert_("P3 base point reproduces P2 OD by OD (difference only from W_b rounded to 3 dp in P2, < 0.005 Rs/t)",
              err < 0.005 and near(S["base_reproduces_p2"]["max_abs_error_rs_t"], err, 1e-6), f"max {err:.4f} Rs/t")

    w = od.tonnes.values
    base_mk = mk2.set_index(["group", "to"]).rail_minus_road_tw
    ok, worst, tau_ok = True, 0.0, True
    for rng, k in (("inner", 17), ("full", 1234), ("full", 2000)):
        rows = dr[(dr.range == rng) & (dr.draw == k)].set_index("group")
        p = rows.iloc[0][list(INP)].to_dict()
        rail, road, ends = costs(p)
        rmr = rail - road
        for g in G + ("all",):
            m = np.ones(len(od), bool) if g == "all" else (od.group == g).values
            ww = w[m]
            got = [ww[ends >= od.rs_per_t.values[m]].sum() / ww.sum(), ww[rmr[m] < 0].sum() / ww.sum(),
                   ww[np.abs(rmr[m]) <= 0.15 * road[m]].sum() / ww.sum(), np.average(rmr[m], weights=ww)]
            ref = rows.loc[g, ["c1_share", "rail_cheaper_share", "near_parity_share", "rail_minus_road_tw"]].values
            worst = max(worst, max(abs(a - b) for a, b in zip(got[:3], ref[:3])), abs(got[3] - ref[3]) / 100)
            ok &= all(abs(a - b) <= 1e-3 for a, b in zip(got[:3], ref[:3])) and abs(got[3] - ref[3]) <= 0.05
            if g in G[1:]:
                t = od[m].assign(r=rmr[m]).groupby("to").apply(lambda z: np.average(z.r, weights=z.tonnes),
                                                                include_groups=False)
                tau = kendalltau(base_mk.loc[g].loc[t.index].values, t.values).statistic
                tau_ok &= near(tau, rows.loc[g, "kendall_tau"], 1e-6)
    c.assert_("three draws recomputed OD by OD (inner 17, full 1234, full 2000): C1, rail-cheaper and near-parity "
              "shares and tonne-weighted rail - road per group; Kendall tau of each non-metro group's market ranking "
              "against P2 recomputed with scipy",
              ok and tau_ok, f"worst share difference {worst:.2e}; tau {'ok' if tau_ok else 'DIFFERS'}")

    fit, Lg = S1["fit"], np.arange(20, 1701, 1.0)
    ok = True
    for rng, k in (("inner", 17), ("full", 1234), ("full", 2000), ("full", 7)):
        p = dr[(dr.range == rng) & (dr.draw == k) & (dr.group == "all")].iloc[0]
        W_b = graded_demurrage(max(0.0, p.detention_h - 9.0), Config()) / S1["register"]["t_per_wagon"]
        city = (p.small_share * 11.03 + (1 - p.small_share) * 3.61) * p.d_km
        rail = S1["W_a"] + fit["a"] + fit["b"] * Lg + p.H + W_b + city
        lh = np.array([p.lam * long_haul(v, EAST) + (1 - p.lam) * long_haul(v, NATIONAL) for v in Lg * p.k_rail])
        for road, col in ((lh, "be_nonmetro_km"), (lh + p.H + city, "be_kolkata_km")):
            diff = rail - road
            cx = crossings(Lg, diff)
            be = np.nan if diff[-1] > 0 else (cx[-1][0] if cx else 20.0)
            ok &= (np.isnan(be) and np.isnan(p[col])) or near(be, p[col], 0.01)
    c.assert_("break-even leads recomputed for four draws with cost.crossings (last crossing beyond which rail stays "
              "cheaper; road km = k_rail x lead; F from the register fit)", ok, "non-metro and Kolkata")

    ok = True
    for rng in ("inner", "full"):
        e = dr[(dr.range == rng) & (dr.group == "all")].ends.values
        sh = (e[:, None] >= odr.rs_per_t.values[None, :]).mean(axis=0)
        ok &= np.allclose(sh, odr[f"c1_share_draws_{rng}"], atol=1e-6)
        for g in G + ("all",):
            m = (odr.group == g) if g != "all" else np.ones(len(odr), bool)
            t = odr.tonnes[m]
            row = gr[(gr.range == rng) & (gr.group == g)].iloc[0]
            ok &= near(row.robust_c1_share, t[odr[f"c1_share_draws_{rng}"][m] >= 0.8].sum() / t.sum(), 1e-5)
            ok &= near(row.verdict_robust_share, t[odr[f"base_verdict_share_{rng}"][m] >= 0.8].sum() / t.sum(), 1e-5)
            ok &= near(row.tonnes_mt, t.sum() / 1e6, 1e-5)
            q = dr[(dr.range == rng) & (dr.group == g)]
            ok &= near(row.c1_share_p50, q.c1_share.median(), 1e-5) and near(
                row.rail_cheaper_share_p5, q.rail_cheaper_share.quantile(0.05), 1e-5)
    full_od = odr[["rmr_min_full", "rmr_max_full"]]
    ok &= near(gr[(gr.range == "full") & (gr.group == "all")].interval_crosses_zero_share.iloc[0],
               odr.tonnes[(full_od.rmr_min_full < 0) & (full_od.rmr_max_full > 0)].sum() / odr.tonnes.sum(), 1e-5)
    c.assert_("per-OD share of draws with ends >= F recomputed from the draws' ends; group robust-C1, verdict-robust "
              "and interval-crosses-0 shares and draw quantiles recomputed from the OD and draw tables", ok,
              f"{len(odr)} ODs")

    rc = {r: gr[(gr.range == r) & (gr.group == "all")].robust_c1_share.iloc[0] for r in ("inner", "full")}
    qi = dr[(dr.range == "inner") & (dr.group == "all")].c1_share
    flips = qi.quantile(0.05) <= 0.5 <= qi.quantile(0.95)
    c1 = ("DROPPED" if rc["inner"] < 0.40 else
          "SUPPORTED" if rc["inner"] >= 0.5 and rc["full"] >= 0.5 and not flips else "WEAKENED")
    below700 = od.tonnes[od.km_median < 700].sum() / od.tonnes.sum()
    alt = pd.read_csv(os.path.join(OUT, "P3_c2_seed_check.csv"))

    def c2_rule(be):
        """C2 with Ayan's correction of 21-Dec-2026: a 50 % line is crossed only if the whole binomial 95 % interval
        lies beyond it; an interval containing 50 % gives BORDERLINE/UNDECIDED."""
        n = len(be)
        sh = {k: m.mean() for k, m in (("lo", be < 200), ("mid", (be >= 250) & (be <= 700)),
                                       ("hi", be.isna() | (be > 1000)))}
        ci = {k: (p - 1.96 * np.sqrt(p * (1 - p) / n), p + 1.96 * np.sqrt(p * (1 - p) / n)) for k, p in sh.items()}
        lab = ("DROPPED (rail wins almost everywhere)" if ci["lo"][0] > 0.5 else
               "DROPPED (road wins almost everywhere)" if ci["hi"][0] > 0.5 else
               "SUPPORTED" if ci["mid"][0] > 0.5 and below700 > 0.5 else
               "BORDERLINE/UNDECIDED" if any(a <= 0.5 <= b for a, b in ci.values()) else "WEAKENED")
        return lab, sh, ci

    by_seed = {str(S["sampling"]["seeds"]["full"]): c2_rule(dr[(dr.range == "full") & (dr.group == "all")]
                                                           .be_nonmetro_km.reset_index(drop=True)),
               str(S["sampling"]["seeds"]["inner"]): c2_rule(alt.be_nonmetro_km)}
    labs = {v[0] for v in by_seed.values()}
    c2 = labs.pop() if len(labs) == 1 else "BORDERLINE/UNDECIDED"
    ok_seed = all(S["c2"]["by_seed"][sd]["decision"] == v[0]
                  and near(S["c2"]["by_seed"][sd]["in_250_700"]["share"], v[1]["mid"], 1e-9)
                  and near(S["c2"]["by_seed"][sd]["in_250_700"]["ci95"][0], v[2]["mid"][0], 1e-9)
                  for sd, v in by_seed.items())
    taus = {g: gr[(gr.range == "full") & (gr.group == g)].kendall_tau_p50.iloc[0] for g in G[1:]}
    lab = {g: "stable" if t >= 0.7 else "moderate" if t >= 0.5 else "unstable" for g, t in taus.items()}
    ok = (c1 == S["c1"]["decision"] and c2 == S["c2"]["decision"] and ok_seed
          and bool(flips) == S["c1"]["flips_inner"]
          and all(S["groups"][g]["full"]["ranking"] == lab[g] for g in G[1:])
          and all(gr[gr.group == g].status.eq(st).all() for g, st in S["p2_status"]["statuses"].items()))
    mid = {sd: f"{v[1]['mid']:.4f} ({v[2]['mid'][0]:.4f}-{v[2]['mid'][1]:.4f})" for sd, v in by_seed.items()}
    c.assert_("decision labels follow the rules: C1 from the robust-C1 shares and the inner-range flip test; C2 from "
              "the full-range non-metro break-evens under both seeds, with the Monte Carlo 95 % interval rule "
              "(Ayan, 21-Dec-2026); ranking labels from the median tau; groups keep P2 status",
              ok, f"C1 {c1}; C2 {c2}; 250-700 km share by seed {mid}; ranking {lab}")

    from scipy.stats import qmc as _qmc
    u = _qmc.LatinHypercube(d=7, seed=S["sampling"]["seeds"]["inner"]).random(2000)
    ok = len(alt) == 2000 and all(np.allclose(want_full[k][0] + u[:, j] * (want_full[k][1] - want_full[k][0]),
                                              alt[k], atol=1e-6) for j, k in enumerate(want_full))
    for k in (1, 999, 2000):
        p = alt.iloc[k - 1]
        W_b = graded_demurrage(max(0.0, p.detention_h - 9.0), Config()) / S1["register"]["t_per_wagon"]
        city = (p.small_share * 11.03 + (1 - p.small_share) * 3.61) * p.d_km
        rail = S1["W_a"] + fit["a"] + fit["b"] * Lg + p.H + W_b + city
        lh = np.array([p.lam * long_haul(v, EAST) + (1 - p.lam) * long_haul(v, NATIONAL) for v in Lg * p.k_rail])
        diff = rail - lh
        cx = crossings(Lg, diff)
        be = np.nan if diff[-1] > 0 else (cx[-1][0] if cx else 20.0)
        ok &= (np.isnan(be) and np.isnan(p.be_nonmetro_km)) or near(be, p.be_nonmetro_km, 0.01)
    c.assert_("C2 seed check: full-range draws regenerated from the declared seed 20261219, and three of their "
              "non-metro break-evens recomputed with cost.crossings", ok, "P3_c2_seed_check.csv")

    files = [f for f in os.listdir(OUT) if f.startswith("P3_") and f.endswith(".csv")]
    with_xy = [f for f in files if {"lat", "lon"} & set(pd.read_csv(os.path.join(OUT, f), nrows=1).columns)]
    c.assert_("committed P3 outputs carry no coordinates", not with_xy, f"{len(files)} files")


def p4(c):
    """P4: re-assignment LPs (part2/p4_reassignment.py; docs/P4_PREREGISTRATION.md). Recomputed here from the output
    tables, the P2 costs and the station master, without the P4 code (except the hand-solved case, which runs its
    solver on a 2 x 2 problem whose answer is known)."""
    from scipy.stats import kendalltau
    from part2.p4_reassignment import tiny_case
    import part2.p1_jbct_ced as P1
    from part2.cost import NATIONAL
    from tools.od_table import haversine_km
    S1 = json.load(open(os.path.join(OUT, "P1_summary.json")))
    S = json.load(open(os.path.join(OUT, "P4_summary.json")))
    runs = pd.read_csv(os.path.join(OUT, "P4_runs.csv"))
    mk = pd.read_csv(os.path.join(OUT, "P4_markets.csv"))
    fl = pd.read_csv(os.path.join(OUT, "P4_flows.csv"))
    arcs = pd.read_csv(os.path.join(OUT, "P4_arcs.csv"))
    p2 = pd.read_csv(os.path.join(OUT, "P2_od_costs.csv"))
    p0 = pd.read_csv(os.path.join(OUT, "P0_cement_ods.csv"))
    YRS = 56 / 12

    # 1 arc counts and k_r as pre-registered
    v = p0.dropna(subset=["circuity"])
    v = v[~v.geo_violation.astype(bool)]
    i = np.argsort(v.circuity.values)
    cw = np.cumsum(v.tonnes.values[i]) / v.tonnes.sum()
    kr = {q: float(v.circuity.values[i][np.searchsorted(cw, p)]) for q, p in (("p10", .1), ("p50", .5), ("p90", .9))}
    a = S["data"]["arcs"]
    ok = (a["OBS"]["within_firm"] == 505 and a["OBS"]["system"] == 427 and a["EST-p50"]["within_firm_est"] == 309
          and a["EST-p50"]["system"] - a["OBS"]["system"] == 592 and len(runs) == 72
          and all(near(S["data"]["k_r"][q], kr[q], 1e-4) for q in kr)
          and S["data"]["firms"] == 24 and S["data"]["origins"] == 66 and S["data"]["cells"] == 195)
    c.assert_("P4 arcs and runs as pre-registered: within-firm 505 OBS + 309 EST, system 427 + 592; 72 LPs; k_r "
              "recomputed from the P0 cement ODs; 24 firms, 66 origins, 195 cells", ok,
              f"k_r {', '.join(f'{k} {v:.3f}' for k, v in kr.items())}")

    # 2 hand-solved case
    x, fun = tiny_case()
    c.assert_("hand-solved 2 x 2 transport case: the LP returns the swap o1->m1, o2->m2 at cost 40 (today 60)",
              near(fun, 40.0, 1e-9) and np.allclose(x, [10, 0, 0, 10]), f"optimum {fun:.1f}")

    # 3 baseline = today's flows at P2 rail cost
    base = float((p2.tonnes * p2.C_rail).sum()) / 1e7
    bill = float((p2.tonnes * p2.rs_per_t).sum()) / 1e7
    c.assert_("baseline = today's tonnes x P2 rail cost per OD, the same in all 72 runs; today's freight bill "
              "recomputed", np.allclose(runs.today_cost_cr, base, atol=1e-3)
              and near(S["data"]["today_bill_cr"], round(bill, 1), 0.051),
              f"baseline Rs {base:,.1f} cr; bill Rs {bill:,.1f} cr ({bill / YRS:.1f} cr/yr)")

    # 4 orderings that hold by construction
    k = ["cost", "arcs", "headroom"]
    w = runs[runs.scope == "W"].set_index(k).saving_cr
    s_ = runs[runs.scope == "S"].set_index(k).saving_cr
    r_ = runs.set_index(["scope", "arcs", "headroom", "cost"]).saving_cr
    ok = ((runs.saving_cr >= -1e-6).all() and (s_ - w >= -1e-6).all()
          and all(r_[(sc, ar, h, m)] >= r_[(sc, ar, h, "R")] - 1e-6 for sc, ar, h, m in r_.index if m != "R")
          and all((g.sort_values("headroom").saving_cr.diff().dropna() >= -1e-6).all()
                  for _, g in runs.groupby(["scope", "cost", "arcs"]))
          and (runs.dual_gap_rs < 1e-3 * runs.optimal_cost_cr * 1e7 * 1e-6).all() and (runs.lp_status == 0).all())
    c.assert_("every LP optimal; saving >= 0; S >= W; M >= R; saving non-decreasing in headroom; strong duality "
              "(primal = dual objective)", ok, f"max dual gap Rs {runs.dual_gap_rs.max():.2e}")

    # 5 main flows: demand met, caps respected, objective and arc costs recomputed from P2
    m0 = fl[fl.run == "W R OBS h=0"]
    today = fl.groupby(["firm", "o", "m"]).tonnes_today.max().reset_index()
    dem = today.groupby(["firm", "m"]).tonnes_today.sum()
    cap = today.groupby(["firm", "o"]).tonnes_today.sum()
    got_d = m0.groupby(["firm", "m"]).tonnes_opt.sum().reindex(dem.index, fill_value=0)
    got_c = m0.groupby(["firm", "o"]).tonnes_opt.sum().reindex(cap.index, fill_value=0)
    cr = p2.set_index(["frm", "to"]).C_rail
    arc_c = np.array([cr[(o, m)] for o, m in zip(m0.o, m0.m)])
    obj = float((m0.tonnes_opt * arc_c).sum()) / 1e7
    main = runs[(runs.scope == "W") & (runs.cost == "R") & (runs.arcs == "OBS") & (runs.headroom == 0)].iloc[0]
    ok = (np.allclose(got_d, dem, atol=1e-3) and (got_c <= cap + 1e-3).all() and np.allclose(m0.cost_rs_t, arc_c,
                                                                                               atol=1e-4)
          and near(obj, main.optimal_cost_cr, 1e-4) and near(S["main"]["saving_cr"], round(base - obj, 2), 0.006))
    c.assert_("main run (W, R, OBS, h = 0): every cell's demand met, every firm-origin cap respected, arc costs = P2 "
              "rail cost, objective and saving recomputed from the flows", ok,
              f"saving Rs {base - obj:,.2f} cr = Rs {(base - obj) / YRS:.2f} cr/yr = {100 * (base - obj) / bill:.2f} % "
              f"of the bill")

    # 6 R is schedule-free; M arc costs = min(rail, road) from P2 / P1 models
    mE = P1.Model(S1["W_a"] + S1["W_b_levels"]["mid"], S1["handling_levels"]["base"])
    railN, roadN = mE.with_(schedule=NATIONAL).costs(arcs.F.values, arcs.road_km.values, arcs.market_type.values)
    railE, roadE = mE.costs(arcs.F.values, arcs.road_km.values, arcs.market_type.values)
    obs = arcs[arcs.basis == "OBS"].merge(p2[["frm", "to", "C_rail", "C_road"]], left_on=["o", "m"],
                                          right_on=["frm", "to"])
    me = fl[fl.run == "W M-East OBS h=0"]
    me_c = np.array([min(cr[(o, m)], p2.set_index(["frm", "to"]).C_road[(o, m)]) for o, m in zip(me.o, me.m)])
    ok = (np.abs(railE - railN).max() == 0 and np.allclose(arcs.c_R, railE, atol=1e-4)
          and np.allclose(arcs.road_N, roadN, atol=1e-4) and np.allclose(obs.c_R, obs.C_rail, atol=1e-4)
          and np.allclose(obs.road_E, obs.C_road, atol=1e-4) and np.allclose(me.cost_rs_t, me_c, atol=1e-4))
    c.assert_("R does not depend on the truck schedule (rail cost identical under East and National on all 1,019 "
              "arcs); M arc cost = min(rail, road) with P2's rail and road costs on observed arcs", ok,
              f"max rail difference {np.abs(railE - railN).max():.1e} Rs/t")

    # 7 one EST arc recomputed from the station master
    sm = pd.read_csv(os.path.join(ROOT, "data", "processed", "part2_station_master.csv")).set_index("code")
    e = arcs[arcs.basis == "EST"].iloc[[0, len(arcs[arcs.basis == "EST"]) // 2, -1]]
    ok = True
    for _, r in e.iterrows():
        gc = float(haversine_km(sm.lat[r.o], sm.lon[r.o], sm.lat[r.m], sm.lon[r.m]))
        ok &= near(r.gc_km, gc, 1e-3) and near(r.F, S1["fit"]["a"] + S1["fit"]["b"] * gc * kr["p50"], 1e-2) \
            and near(r.road_km, gc * S1["road_over_straight"], 1e-3)
    c.assert_("three EST arcs recomputed from the station master: straight-line km, freight from the register fit at "
              "k_r p50, road km = straight line x 1.28", ok, "EST-p50")

    # 8 C3 decision, gap, and robust re-assignment recomputed
    def msav(sc, cv, ar):
        return mk[(mk.scope == sc) & (mk.cost == cv) & (mk.arcs == ar)].set_index("market").saving_cr
    mains = msav("W", "R", "OBS")
    taus = {ar: kendalltau(mains.sort_index().values, msav("W", "R", ar).reindex(mains.sort_index().index).values)
            .statistic for ar in ("EST-p10", "EST-p50", "EST-p90")}
    pct = 100 * (base - obj) / bill
    pct50 = runs[(runs.scope == "W") & (runs.cost == "R") & (runs.arcs == "EST-p50") & (runs.headroom == 0)
                 ].saving_pct_of_bill.iloc[0]
    top5 = mains.sort_values(ascending=False).head(5).sum() / mains.sum()
    sS = runs[(runs.scope == "S") & (runs.cost == "R") & (runs.arcs == "OBS") & (runs.headroom == 0)].iloc[0]
    gap = sS.saving_pct_of_bill - pct
    lab = ("WEAKENED (the saving lies in cooperation; the finding moves to C5)" if pct < 1 and gap >= 1 else
           "DROPPED" if (pct < .25 and pct50 < .25) or min(taus.values()) < .5 else
           "SUPPORTED" if pct >= 1 and top5 >= .5 and min(taus.values()) >= .7 else "WEAKENED")
    key = ["firm", "o", "m", "mode"]
    t0 = today.assign(mode="rail").set_index(key).tonnes_today
    xs = {r: fl[fl.run == f"W M-{r} OBS h=0"].groupby(key).tonnes_opt.sum() for r in ("East", "National")}
    allk = xs["East"].index.union(xs["National"].index).union(t0.index)
    inc = {r: (x.reindex(allk, fill_value=0) - t0.reindex(allk, fill_value=0)).clip(lower=0) for r, x in xs.items()}
    both = (inc["East"] > 1e-6) & (inc["National"] > 1e-6)
    rob = float(np.minimum(inc["East"], inc["National"])[both].sum()) / 1e6
    ok = (lab == S["c3"]["decision"] and all(near(S["c3"]["kendall_tau_vs_obs"][k_], t, 1e-9) for k_, t in taus.items())
          and near(S["gap"]["G_pct_of_bill"], round(gap, 3), 1e-3)
          and near(S["mode_choice"]["robust_reassigned_mt_one_solution"], round(rob, 3), 1e-3))
    c.assert_("C3 decision recomputed with the pre-registered rule (saving % of bill, top-5 share, min Kendall tau "
              "over EST p10/p50/p90, gap); robust M re-assignment as declared (one solution per schedule) recomputed "
              "from the flows", ok, f"C3 {lab}; saving {pct:.2f} %, top-5 {top5:.2f}, min tau {min(taus.values()):.3f}; "
              f"G {gap:.2f} %; robust {rob:.3f} Mt")

    # ---- post-run additions of 21-Dec-2026 (docs/P4_PREREGISTRATION.md section 12)
    # 10 saving per tonne and as % of door-to-door cost
    t_all = float(p2.tonnes.sum())
    ok = (np.allclose(runs.saving_pct_of_door_to_door, 100 * runs.saving_cr / runs.today_cost_cr, atol=1e-6)
          and np.allclose(runs.saving_rs_per_t, runs.saving_cr * 1e7 / t_all, atol=1e-6)
          and near(S["main"]["saving_pct_of_door_to_door"], round(100 * (base - obj) / base, 3), 1e-3))
    c.assert_("addition 1: every saving also in Rs/t and as % of door-to-door cost (today's tonnes x P2 rail "
              "door-to-door cost), recomputed for all 72 runs", ok,
              f"main Rs {(base - obj) * 1e7 / t_all:.2f}/t = {100 * (base - obj) / base:.2f} % of door-to-door")

    # 11 flows over all optimal solutions: order, labels, totals, and two forcing tests with an LP built here
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix
    fr = pd.read_csv(os.path.join(OUT, "P4_flow_ranges.csv"))
    pr = S["post_run_additions"]["robust_moves"]["by_run"]
    ok = bool(((fr.x_min <= fr.x_opt + 1) & (fr.x_opt <= fr.x_max + 1)).all())
    inc, dec = (fr.x_min - fr.x0).clip(lower=0), (fr.x0 - fr.x_max).clip(lower=0)
    lab = np.where(inc > 1, "increase", np.where(dec > 1, "decrease", "none"))
    ok &= bool((lab == fr.robust).all())
    for run, g in fr.groupby("run"):
        ok &= near(pr[run]["robust_increase_mt"], round(g.robust_change_t[g.robust == "increase"].sum() / 1e6, 3),
                   1e-3)
    obs_c = arcs[arcs.basis == "OBS"].set_index(["o", "m"]).c_R
    w_arcs = []
    for f_, g in today.groupby("firm"):
        for o in g.o.unique():
            for m_ in g.m.unique():
                if (o, m_) in obs_c.index:
                    w_arcs.append((f_, o, m_, obs_c[(o, m_)]))
    wa = pd.DataFrame(w_arcs, columns=["firm", "o", "m", "c"])
    di = {k: i for i, k in enumerate(dem.index)}
    si = {k: i for i, k in enumerate(cap.index)}
    n = len(wa)
    Aeq = coo_matrix((np.ones(n), ([di[(f_, m_)] for f_, m_ in zip(wa.firm, wa.m)], range(n))), (len(di), n))
    Aub = coo_matrix((np.ones(n), ([si[(f_, o)] for f_, o in zip(wa.firm, wa.o)], range(n))), (len(si), n))
    x0a = wa.merge(today, on=["firm", "o", "m"], how="left").tonnes_today.fillna(0).values

    def solve(ub=None, lb=None):
        bnd = [(0, None)] * n
        if ub:
            j, u = ub
            bnd[j] = (0, u)
        if lb:
            j, lo_ = lb
            bnd[j] = (lo_, None)
        rr = linprog(wa.c.values, A_ub=Aub, b_ub=cap.values, A_eq=Aeq, b_eq=dem.values, bounds=bnd, method="highs")
        return rr.fun / 1e7
    z0 = solve()
    ok &= near(z0, main.optimal_cost_cr, 1e-4) and n == 505
    g = fr[fr.run == "W R OBS h=0"].set_index(["firm", "o", "m"])
    top = g[g.robust == "increase"].robust_change_t.idxmax()
    j = int(np.nonzero((wa.firm == top[0]).values & (wa.o == top[1]).values & (wa.m == top[2]).values)[0][0])
    forced = solve((j, x0a[j])) - z0
    wid = g.x_max - g.x_min
    k = wid.idxmax()
    jj = int(np.nonzero((wa.firm == k[0]).values & (wa.o == k[1]).values & (wa.m == k[2]).values)[0][0])
    free_gap = solve(lb=(jj, float(g.x_max[k]))) - z0
    ok &= (forced > 1e-6 and 0 <= free_gap * 1e7 < 100 and (fr.x_max - fr.x_min).max() < 1e3
           and all(near(pr[r_]["max_range_width_t"], round(float((d.x_max - d.x_min).max()), 1), 0.11)
                   for r_, d in fr.groupby("run")))
    c.assert_("addition 2: flow ranges over all optimal solutions are ordered (min <= reported <= max); robust labels "
              "and totals recomputed; LP rebuilt here (505 within-firm arcs) gives the same optimum; blocking the "
              "largest forced increase raises the cost; the widest range is < 1 kt and pushing that arc to its maximum "
              "costs < Rs 100 (tolerance): the optimum is unique in practice", ok,
              f"forced arc {top}: +Rs {forced:.2f} cr when blocked; widest range {wid.max():.0f} t, at its max "
              f"+Rs {free_gap * 1e7:.0f}")

    # 12 freight basis tags
    fb = S["post_run_additions"]["freight_basis"]["arcs"]["EST-p50"]
    ok = (arcs.freight_basis.eq(np.where(arcs.basis == "OBS", "REGISTER", "DERIVED")).all()
          and fb == {"DERIVED": int((arcs.basis == "EST").sum()), "REGISTER": int((arcs.basis == "OBS").sum())})
    c.assert_("addition 3: freight on observed arcs tagged REGISTER and on estimated arcs DERIVED (no RULE tariff "
              "used)", ok, f"{fb}")

    # 13 destination caps from the register: recomputed, non-binding
    from tools.od_table import clean_register
    rg = clean_register()
    rg = rg[(rg.group == "CEMENT") & rg.to.isin(p2.to.unique())]
    mo = rg.rr_date.dt.to_period("M")
    pk = rg.groupby([rg.to, mo]).tonnes.sum().groupby(level=0).max() * mo.nunique()
    dmd = rg.groupby("to").tonnes.sum()
    dc = pd.read_csv(os.path.join(OUT, "P4_dest_cap.csv"))
    dsum = S["post_run_additions"]["destination_caps"]
    ok = (near(dsum["min_cap_over_demand"], round(float((pk / dmd).min()), 3), 1e-3) and mo.nunique() == 56
          and len(dc) == 18 and (dc.diff_cr.abs() < 1e-6).all() and (dc.max_cap_use <= 1 + 1e-9).all()
          and (dc.markets_binding == 0).all())
    c.assert_("addition 5: destination goods-shed caps (peak monthly tonnes x 56 months, recomputed from the "
              "register) leave all 18 OBS runs unchanged and bind nowhere", ok,
              f"smallest cap / demand {float((pk / dmd).min()):.2f}; max use {dc.max_cap_use.max():.2f}")

    # 14 robust moves under both schedules from the all-optima ranges
    ge = fr[fr.run == "W M-East OBS h=0"].set_index(key)
    gn = fr[fr.run == "W M-National OBS h=0"].set_index(key)
    ie = ge.robust_change_t.where(ge.robust == "increase", 0.0)
    i_n = gn.robust_change_t.where(gn.robust == "increase", 0.0)
    kk = ie.index.union(i_n.index)
    ie, i_n = ie.reindex(kk, fill_value=0.0), i_n.reindex(kk, fill_value=0.0)
    rb = float(np.minimum(ie, i_n)[(ie > 1) & (i_n > 1)].sum()) / 1e6
    c.assert_("addition 2 (M): moves forced in every optimal solution under BOTH schedules recomputed from the ranges",
              near(S["mode_choice"]["robust_moves_all_optima_mt"], round(rb, 3), 1e-3), f"{rb:.3f} Mt")

    files = [f for f in os.listdir(OUT) if f.startswith("P4_") and f.endswith(".csv")]
    with_xy = [f for f in files if {"lat", "lon"} & set(pd.read_csv(os.path.join(OUT, f), nrows=1).columns)]
    c.assert_("committed P4 outputs carry no coordinates", not with_xy, f"{len(files)} files")


def p4b(c):
    """P4b: corporate groups (date-aware) and the IR class 140A tariff (part2/p4b_groups_tariff.py;
    docs/P4B_PREREGISTRATION.md). Recomputed here from the register, the group map and an LP built here."""
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix
    from scipy.stats import kendalltau
    from tools.od_table import clean_register
    from part2.p4b_groups_tariff import synthetic_periods
    S = json.load(open(os.path.join(OUT, "P4B_summary.json")))
    S4 = json.load(open(os.path.join(OUT, "P4_summary.json")))
    runs4 = pd.read_csv(os.path.join(OUT, "P4_runs.csv"))
    gm = pd.read_csv(os.path.join(ROOT, "data", "part2", "group_ownership.csv"))
    gr = pd.read_csv(os.path.join(OUT, "P4B_group_runs.csv"))
    rg = clean_register()
    p2 = pd.read_csv(os.path.join(OUT, "P2_od_costs.csv"))
    cem = rg[(rg.group == "CEMENT") & rg.to.isin(p2.to.unique())]
    codes = set(cem["CNSR CODE"])
    multi = gm.groupby("group").code.nunique()
    merged = gm[gm.group.isin(multi[multi > 1].index)]
    src = gm.drop_duplicates("code").set_index("code").basis
    sourced = all(len(b) > 20 or (b.startswith("as ") and len(src.get(b[3:], "")) > 20) for b in merged.basis)
    ok = (codes <= set(gm.code) and len(codes) == 24 and sourced
          and set(merged.code) == {"ACC", "AMBC", "ACCS", "NVCL", "EMAC", "DALM", "DCNL"})
    c.assert_("P4b group map covers all 24 cement consignor codes; only ACC/AMBC/ACCS, NVCL/EMAC and DALM/DCNL are "
              "merged, each with a recorded source", ok, f"{len(codes)} codes; {multi[multi > 1].to_dict()}")

    # date-aware split: synthetic two-period case; this window: every merged code's spell covers its RRs
    lo, hi = cem.rr_date.min(), cem.rr_date.max()
    spl = True
    for code in set(merged.code):
        dts = cem.rr_date[cem["CNSR CODE"] == code]
        if dts.empty:
            continue
        sp = gm[gm.code == code]
        grp = [sp[(sp.member_from <= str(t.date())) & (sp.member_to >= str(t.date()))].group.iloc[0]
               for t in (dts.min(), dts.max())]
        spl &= grp[0] == grp[1]
    ok = len(synthetic_periods()) == 2 and len(S["groups"]["periods"]) == 1 and spl
    c.assert_("date-aware rule: a synthetic code that changes group mid-window gives two periods; in this window no "
              "merged code changes group between its first and last RR, so one period", ok,
              f"window {lo.date()} to {hi.date()}")

    # decomposition and consistency with P4
    ok = True
    for cv, g in gr.groupby("cost"):
        d = S["groups"]["decomposition"][cv]
        wf, wg, s_ = g.W_firm_cr.sum(), g.W_group_cr.sum(), g.S_cr.sum()
        p4w = runs4[(runs4.scope == "W") & (runs4.cost == cv) & (runs4.arcs == "OBS") & (runs4.headroom == 0)]
        p4s = runs4[(runs4.scope == "S") & (runs4.cost == cv) & (runs4.arcs == "OBS") & (runs4.headroom == 0)]
        ok &= (wf <= wg + 1e-6 <= s_ + 2e-6 and near(wf, p4w.saving_cr.iloc[0], 1e-4) and near(s_, p4s.saving_cr.iloc[0],
                                                                                              1e-4)
               and near(d["within_group_cr_per_yr"] + d["inter_firm_cr_per_yr"], d["G_cr_per_yr"], 1e-3))
    c.assert_("W-firm <= W-group <= S for R, M-East and M-National; W-firm and S equal P4; within-group + inter-firm "
              "= G", ok, f"R: G {S['groups']['decomposition']['R']['G_cr_per_yr']:.2f} = "
              f"{S['groups']['decomposition']['R']['within_group_cr_per_yr']:.2f} + "
              f"{S['groups']['decomposition']['R']['inter_firm_cr_per_yr']:.2f} Rs cr/yr")

    # W-group (R) rebuilt here
    arcs = pd.read_csv(os.path.join(OUT, "P4_arcs.csv"))
    cr = arcs[arcs.basis == "OBS"].set_index(["o", "m"]).c_R
    gof = gm.drop_duplicates("code", keep="first").set_index("code").group
    t0 = cem.groupby(["CNSR CODE", "frm", "to"]).tonnes.sum().reset_index()
    t0["g"] = t0["CNSR CODE"].map(lambda k: gm[(gm.code == k) & (gm.member_to >= "2026-08-31")].group.iloc[0])
    tg = t0.groupby(["g", "frm", "to"]).tonnes.sum().reset_index()
    rows = [(g_, o, m_, cr[(o, m_)]) for g_, gg in tg.groupby("g") for o in gg.frm.unique() for m_ in gg.to.unique()
            if (o, m_) in cr.index]
    wa = pd.DataFrame(rows, columns=["g", "o", "m", "c"])
    dem = tg.groupby(["g", "to"]).tonnes.sum()
    cap = tg.groupby(["g", "frm"]).tonnes.sum()
    di = {k: i for i, k in enumerate(dem.index)}
    si = {k: i for i, k in enumerate(cap.index)}
    n = len(wa)
    Aeq = coo_matrix((np.ones(n), ([di[(a, b)] for a, b in zip(wa.g, wa.m)], range(n))), (len(di), n))
    Aub = coo_matrix((np.ones(n), ([si[(a, b)] for a, b in zip(wa.g, wa.o)], range(n))), (len(si), n))
    r = linprog(wa.c.values, A_ub=Aub, b_ub=cap.values, A_eq=Aeq, b_eq=dem.values, bounds=(0, None), method="highs")
    base = float((tg.tonnes * [cr[(o, m_)] for o, m_ in zip(tg.frm, tg.to)]).sum())
    wg_here = (base - r.fun) / 1e7 / (56 / 12)
    c.assert_("W-group (R, observed arcs, no headroom) recomputed with an LP built here from the register and the "
              "group map", near(wg_here, S["groups"]["decomposition"]["R"]["W_group_cr_per_yr"], 1e-3),
              f"Rs {wg_here:.3f} cr/yr")

    # tariff: V-T1, FOIS vs register, ratios and MAPEs from the register
    sl = pd.read_csv(os.path.join(OUT, "P4B_tariff_slabs.csv"))

    def trate(km):
        km = np.ceil(np.asarray(km, float))
        out = np.full(km.shape, np.nan)
        for q in sl.itertuples():
            out[(km >= q.km_from) & (km <= q.km_to)] = q.rate_rs_per_t
        return out
    a140 = rg[rg["CHBL CLASS"] == "140A"]
    reg = a140.groupby(pd.to_numeric(a140["DISTANCE CHRG"])).apply(
        lambda z: pd.to_numeric(z["RATE /T"]).unique(), include_groups=False)
    one = reg.map(len).eq(1).all()
    fo = sl[sl.source.str.startswith("FOIS")]
    regv = reg.map(lambda x: x[0])
    fk = regv[regv.index <= 1400]
    fois_ok = np.allclose(trate(fk.index.values), fk.values, atol=0.05) and len(fo) == 31
    cc = cem[(cem["CHBL CLASS"] == "140A") & cem.rate_ok]
    vt1 = cc.tonnes[np.abs(trate(pd.to_numeric(cc["DISTANCE CHRG"])) - pd.to_numeric(cc["RATE /T"])) <= 0.05].sum() \
        / cc.tonnes.sum()
    nm = lambda s_: pd.to_numeric(cc[s_], errors="coerce").fillna(0)  # noqa: E731
    m_w = nm("WEIGHT CHRG").sum() / cc.tonnes.sum()
    s_o = (nm("OTHER CHARGE TOTAL") - nm("REBATE TOTAL")).sum() / nm("BASIC FRGT").sum()
    v = pd.read_csv(os.path.join(OUT, "P4B_tariff_validation.csv"))
    tv = trate(v.km_median) * m_w * (1 + s_o)
    w = v.tonnes.values
    mape = {k_: float(np.sum(w * np.abs(p_ - v.rs_per_t) / v.rs_per_t) / w.sum())
            for k_, p_ in (("fit", v.fit.values), ("tariff", tv))}
    T = S["tariff"]
    ok = (one and fois_ok and near(T["V_T1_share_tonnes_charged_at_slab_rate"], round(vt1, 5), 1e-5)
          and near(T["m_w"], round(m_w, 5), 1e-5) and near(T["s_o"], round(s_o, 5), 1e-5)
          and all(near(T["V_T2"][k_]["mape"], round(v_, 4), 1e-4) for k_, v_ in mape.items())
          and T["reliable"] == (vt1 >= 0.99 and mape["tariff"] <= mape["fit"]))
    c.assert_("tariff: the class-140A rate applied in the register depends on distance only (2022-26); the 31 FOIS slabs "
              "(1-1,400 km) equal the applied rates; V-T1, weight and surcharge ratios and both MAPEs recomputed; "
              "reliability label follows the rule", ok,
              f"V-T1 {vt1:.4f}; MAPE fit {mape['fit']:.4f}, tariff {mape['tariff']:.4f}")

    # re-run: taus and C3 label
    tm = pd.read_csv(os.path.join(OUT, "P4B_tariff_markets.csv"))
    trn = pd.read_csv(os.path.join(OUT, "P4B_tariff_runs.csv"))
    base_m = tm[tm.arcs == "OBS"].set_index("market").saving_cr.sort_index()
    taus = {a_: kendalltau(base_m.values, tm[tm.arcs == a_].set_index("market").saving_cr.reindex(base_m.index)
                           .values).statistic for a_ in ("EST-p10", "EST-p50", "EST-p90")}
    pct = trn[trn.arcs == "OBS"].saving_pct_of_bill.iloc[0]
    p50 = trn[trn.arcs == "EST-p50"].saving_pct_of_bill.iloc[0]
    top5 = trn[trn.arcs == "OBS"].top5_share.iloc[0]
    gap = S4["gap"]["G_pct_of_bill"]
    mt = min(taus.values())
    lab = ("WEAKENED (the saving lies in cooperation; the finding moves to C5)" if pct < 1 and gap >= 1 else
           "DROPPED" if (pct < .25 and p50 < .25) or mt < .5 else
           "SUPPORTED" if pct >= 1 and top5 >= .5 and mt >= .7 else "WEAKENED")
    ok = (S["rerun"]["c3_decision"] == lab and all(near(S["rerun"]["kendall_tau_vs_obs"][k_], round(t_, 4), 1e-4)
                                                   for k_, t_ in taus.items())
          and len(base_m) == 27)
    c.assert_("tariff re-run: Kendall taus (OBS vs OBS + tariff-priced EST at k_r p10/p50/p90) and the C3 label "
              "recomputed with the frozen P4 thresholds", ok, f"min tau {mt:.3f}; C3 {lab}")
    files = [f for f in os.listdir(OUT) if f.startswith("P4B_") and f.endswith(".csv")]
    with_xy = [f for f in files if {"lat", "lon"} & set(pd.read_csv(os.path.join(OUT, f), nrows=1).columns)]
    c.assert_("committed P4b outputs carry no coordinates", not with_xy, f"{len(files)} files")


def p5(c):
    """P5: goods-shed congestion and shed switching (part2/p5_goods_shed.py; docs/P5_PREREGISTRATION.md)."""
    import subprocess
    import part2.p5_goods_shed as P5
    from part2.cost import CITY_TRUCK_RATE
    from tools.od_table import haversine_km
    S = json.load(open(os.path.join(OUT, "P5_summary.json")))
    R = pd.read_csv(os.path.join(OUT, "P5_runs.csv")).set_index("run")
    diff = subprocess.run(["git", "diff", "--stat", "origin/main", "--", "rtsim/"], cwd=ROOT, capture_output=True,
                          text=True).stdout.strip()
    c.assert_("rtsim/ unchanged against main (P5 uses its public API only)", diff == "", diff or "no changes")

    cal = pd.read_csv(os.path.join(OUT, "P5_calibration.csv"))
    best = int(cal.assign(d=(cal.detention_h - P5.E23_MID).abs()).sort_values(["d", "rate"]).rate.iloc[0])
    det = float(cal[cal.rate == best].detention_h.iloc[0])
    c.assert_("calibration: the unloading rate in 300-350 t/h closest to E23's 16:37 h midpoint is the one used; its "
              "detention lies in E23's 14:34-18:40 h band (calibration, not validation)",
              best == S["calibration"]["rate_t_per_h"] and P5.E23_LO <= det <= P5.E23_HI
              and set(cal.rate) == set(P5.RATE_GRID), f"{best} t/h -> {det:.2f} h")

    sw = pd.read_csv(os.path.join(OUT, "P5_sweep.csv"))
    cu = pd.read_csv(os.path.join(OUT, "P5_curves.csv"))
    ok, n_in, n_all = True, 0, 0
    for (L, pkg), t in sw.groupby(["lines", "package"]):
        xs, ys = P5.envelope(t)
        sl = np.diff(ys) / np.diff(xs)
        ok &= bool(np.all(np.diff(ys) > 0) and np.all(np.diff(sl) > -1e-9) and np.all(np.diff(ys[1:] / xs[1:]) > -1e-9))
        st = t[t.stable]
        fit = np.interp(st.lam, xs, ys) / st.lam
        n_in += int(((fit - st.cost_per_rake).abs() <= st.cost_ci95).sum())
        n_all += len(st)
        for s in [k for k, v in S["lines_per_shed"].items() if v == L]:
            g = cu[(cu.shed == s) & (cu.package == pkg)].sort_values("k")
            ok &= np.allclose(g.lam.values, xs, atol=1e-6) and np.allclose(g.F_rs_per_day.values, ys, rtol=1e-6)
    c.assert_("W(lambda): every fitted curve (lower convex envelope recomputed from the sweep) is increasing and "
              "convex, cost per rake non-decreasing; curves file matches; >= 95 % of stable sweep points within their "
              "replications' 95 % interval (with 95 % intervals about 5 % fall outside by chance)",
              ok and n_in / n_all >= 0.95, f"{n_in}/{n_all} sweep points within")

    peak = pd.read_csv(os.path.join(OUT, "P5_sheds.csv")).set_index("shed")
    ok = True
    for s, L in S["lines_per_shed"].items():
        for LL in range(1, L + 1):
            t = sw[(sw.lines == LL) & (sw.package == "today")].sort_values("lam")
            nxt = t[t.lam >= peak.lam_peak[s] - 1e-12]
            st = len(nxt) > 0 and bool(nxt.stable.iloc[0])
            ok &= st if LL == L else not st
    c.assert_("lines per shed = the fewest whose sweep is stable at the shed's busiest-month rate (D3)", ok,
              f"{sum(v == 2 for v in S['lines_per_shed'].values())} sheds need 2 lines, the rest 1")

    p4r = pd.read_csv(os.path.join(OUT, "P4_runs.csv"))
    p4m = float(p4r[(p4r.scope == "W") & (p4r.cost == "R") & (p4r.arcs == "OBS") & (p4r.headroom == 0)].saving_cr.iloc[0])
    r1, r2, r3, r4 = (R.loc[k] for k in ("1 no switching, no congestion", "2 switching, no congestion",
                                          "3 congestion, no switching", "4 MAIN switching + congestion"))
    ok = (near(r1.saving_cr, p4m, 1e-3) and near(r3.saving_cr, p4m, 1e-3) and r2.optimum_cr <= r1.optimum_cr + 1e-6
          and r4.optimum_cr <= r3.optimum_cr + 1e-6 and (R.saving_cr >= -1e-6).all()
          and R.loc["R radius 50 km"].optimum_cr <= r4.optimum_cr + 1e-6)
    c.assert_("run 1 (no switching, no congestion) = P4 main; run 3 (congestion, no switching) saves the same; "
              "switching and a wider radius never raise the optimum; every saving >= 0", ok,
              f"run 1 Rs {r1.saving_cr:.3f} cr vs P4 {p4m:.3f} cr")

    # hand-solved two-shed case: TPR = 1 / DAYS makes lambda = tonnes
    old = P5.TPR
    P5.TPR = 1.0 / P5.DAYS
    x0 = pd.DataFrame(dict(firm=["F"], o=["O"], m=["A"], x0=[2.0]))
    arcs = pd.DataFrame(dict(o=["O", "O"], m=["A", "B"], c_R=[10.0, 8.0]))
    nb = {"A": ["A", "B"], "B": ["B"]}
    swc = {("A", "A"): 0.0, ("B", "A"): 1.0, ("B", "B"): 0.0, ("A", "B"): 1.0}
    cv = {"A": (np.array([0.0, 10.0]), np.array([0.0, 0.0])),
          "B": (np.array([0.0, 1.0, 10.0]), np.array([0.0, 0.0, 9 * 2.0 / P5.DAYS]))}
    z_off = P5.solve(P5.build_lp(x0, arcs, nb, swc, cv, congestion=False)).fun
    z_on = P5.solve(P5.build_lp(x0, arcs, nb, swc, cv, congestion=True)).fun
    P5.TPR = old
    c.assert_("hand-solved two-shed case: no congestion -> both tonnes switch to shed B (2 x 9 = 18); with congestion "
              "beyond 1 t at B (+2 per t) -> 1 t to B, 1 t to A (9 + 10 = 19)", near(z_off, 18, 1e-6) and near(z_on, 19, 1e-6),
              f"{z_off:.3f}, {z_on:.3f}")

    # main plan rebuilt: feasibility, switching cost and objective from the flows and curves
    fl = pd.read_csv(os.path.join(OUT, "P5_flows.csv"))
    X = fl[fl.run == "4 MAIN switching + congestion"]
    sm = pd.read_csv(os.path.join(ROOT, "data", "processed", "part2_station_master.csv")).drop_duplicates("code") \
        .set_index("code")
    gc = haversine_km(sm.lat.reindex(X.s).values, sm.lon.reindex(X.s).values, sm.lat.reindex(X.m).values,
                      sm.lon.reindex(X.m).values)
    swk = np.where(X.s.values == X.m.values, 0.0, CITY_TRUCK_RATE.value * gc * S["road_factor"])
    TPR = S["t_per_rake_equivalent"]
    cong = 0.0
    for s, g in X.groupby("s"):
        cc = cu[(cu.shed == s) & (cu.package == "today")].sort_values("k")
        cong += P5.DAYS * float(np.interp(g.x.sum() / TPR / P5.DAYS, cc.lam, cc.F_rs_per_day))
    obj = float((X.x * X.c).sum()) + cong
    dem = X.groupby(["firm", "m"]).x.sum()
    dem1 = fl[fl.run == "1 no switching, no congestion"].groupby(["firm", "m"]).x.sum()
    lam = X.groupby("s").x.sum() / TPR / P5.DAYS
    lmax = cu[cu.package == "today"].groupby("shed").lam.max().reindex(lam.index)
    ok = (near(obj / 1e7, r4.optimum_cr, 1e-3) and bool((lam <= lmax + 1e-9).all())
          and np.allclose(dem.reindex(dem1.index).values, dem1.values, rtol=1e-6)
          and np.all(gc[X.s.values != X.m.values] <= P5.RADIUS + 1e-9)
          and near(float((X.x * swk).sum()) / 1e7, r4.switch_cost_cr, 1e-3)
          and near(dem.sum(), float(fl[fl.run == "1 no switching, no congestion"].x.sum()), 1e-3))
    c.assert_("main plan rebuilt from the flows: objective = rail + switching + congestion recomputed; every switch "
              "within 30 km; switching cost recomputed from the station master; every shed within its stable range; "
              "all demand delivered", ok, f"Rs {obj / 1e7:.3f} cr vs {r4.optimum_cr:.3f} cr")

    # C4 measures and label
    f2 = fl[fl.run == "2 switching, no congestion"].groupby(["firm", "m", "s"]).x.sum()
    f4 = X.groupby(["firm", "m", "s"]).x.sum()
    j = pd.concat([f2.rename("x2"), f4.rename("x4")], axis=1).fillna(0.0)
    T = float(fl[fl.run == "1 no switching, no congestion"].x.sum())
    moved = float(np.clip(j.x4 - j.x2, 0, None).sum() / T)
    C4 = S["c4"]
    lab = ("SUPPORTED" if moved >= 0.05 and C4["gap_pct_of_bill"] >= 1.0 else
           "DROPPED" if moved < 0.01 and C4["gap_pct_of_bill"] < 0.25 else "WEAKENED")
    c.assert_("C4: tonnes whose shed changes with congestion recomputed; label follows the frozen rule",
              near(moved, C4["moved_share"], 1e-5) and lab == C4["decision"],
              f"moved {moved:.4%}, gap {C4['gap_pct_of_bill']:.3f} % of bill -> {lab}")

    v = pd.read_csv(os.path.join(OUT, "P5_validation.csv"))
    w = (v.fitted_cost_per_rake - v.sim_cost_per_rake).abs() <= v.ci95
    c.assert_("validation at the main optimum recomputed and reported shed by shed (a failure is reported, not tuned)",
              (w == v.within).all() and int(w.sum()) == S["validation"]["within"] and len(v) == S["validation"]["sheds"],
              f"{int(w.sum())}/{len(v)} sheds within; outside: {', '.join(v.shed[~w]) or 'none'}")
    # post-run addition: F2 explained (where the shed-switching gain comes from)
    from part2.p4b_groups_tariff import tariff_rate
    from tools.od_table import clean_register
    F2 = S["f2"]
    gt = (R.loc["3 congestion, no switching"].optimum_cr - r4.optimum_cr) / (56 / 12)
    go = (R.loc["3 congestion, no switching"].optimum_cr - R.loc["R observed arcs only"].optimum_cr) / (56 / 12)
    f2 = pd.read_csv(os.path.join(OUT, "P5_f2_switched_flows.csv"))
    S4b = json.load(open(os.path.join(OUT, "P4B_summary.json")))
    sl = pd.read_csv(os.path.join(OUT, "P4B_tariff_slabs.csv"))
    pooled = S4b["tariff"]["m_w"] * (1 + S4b["tariff"]["s_o"])
    fx = f2.dropna(subset=["F_om"])
    t_os = tariff_rate(sl, fx.km_os.values) * pooled
    t_om = tariff_rate(sl, fx.km_om.values) * pooled
    slab = float((fx.x * (t_om - t_os)).sum()) / 1e7 / (56 / 12)
    chg = float((fx.x * ((fx.F_om - t_om) - (fx.F_os - t_os))).sum()) / 1e7 / (56 / 12)
    sw4 = X[(X.s != X.m)].x.sum()
    rg = clean_register()
    q = rg[(rg.group == "CEMENT") & rg.rate_ok & rg.to.isin(["DKAE", "SPGJ"])]
    b = q.groupby(["frm", "to"]).agg(t=("tonnes", "sum"), km=("km", "median"), fr=("freight", "sum")).unstack("to")
    b = b.dropna()
    dkm = (b["km"]["SPGJ"] - b["km"]["DKAE"]).round(1).tolist()
    drs = ((b["fr"]["SPGJ"] / b["t"]["SPGJ"]) - (b["fr"]["DKAE"] / b["t"]["DKAE"])).round(1).tolist()
    ok = (near(gt, F2["switching_gain_cr_per_yr"], 1e-3) and near(go, F2["observed_routes_only_cr_per_yr"], 1e-3)
          and near(slab, F2["gross_freight_gap_cr_per_yr_same_origin"]["slab_and_distance"], 1e-3)
          and near(chg, F2["gross_freight_gap_cr_per_yr_same_origin"]["route_specific_charges"], 1e-3)
          and near(f2.x.sum(), sw4, 1.0) and dkm == F2["register_dkae_vs_spgj"]["spgj_minus_dkae_km"]
          and drs == F2["register_dkae_vs_spgj"]["spgj_minus_dkae_rs_per_t"]
          and (f2[f2["class"].str.startswith("estimated")].basis_os == "EST").all())
    c.assert_("F2 (post-run): switching gain and its observed-routes part recomputed from the runs; per-flow freight "
              "gap split into slab/distance and route-specific charges recomputed from the tariff table; the "
              "register's DKAE vs SPGJ charged km and Rs/t for common origins recomputed", ok,
              f"gain {gt:.3f} cr/yr, {1 - go / gt:.1%} on estimated routes; slab {slab:.3f}, charges {chg:.3f}")
    files = [f for f in os.listdir(OUT) if f.startswith("P5_") and f.endswith(".csv")]
    with_xy = [f for f in files if {"lat", "lon"} & set(pd.read_csv(os.path.join(OUT, f), nrows=1).columns)]
    c.assert_("committed P5 outputs carry no coordinates", not with_xy, f"{len(files)} files")


def p6(c):
    """P6: levers for C5 (part2/p6_levers.py; docs/P6_PREREGISTRATION.md). Recomputed independently here."""
    import itertools
    import subprocess
    from scipy.optimize import linprog as _lp
    import part2.p6_levers as P6
    import part2.p4_reassignment as P4
    from tools.od_table import clean_register
    S = json.load(open(os.path.join(OUT, "P6_summary.json")))
    cells = pd.read_csv(os.path.join(OUT, "P6_cells.csv"))
    game = pd.read_csv(os.path.join(OUT, "P6_game.csv"))
    al = pd.read_csv(os.path.join(OUT, "P6_allocation.csv"))
    tar = pd.read_csv(os.path.join(OUT, "P6_tariffs.csv")).set_index("scenario")
    diff = subprocess.run(["git", "diff", "--stat", "origin/main", "--", "rtsim/"], cwd=ROOT, capture_output=True,
                          text=True).stdout.strip()

    rg = clean_register()
    p2 = pd.read_csv(os.path.join(OUT, "P2_od_costs.csv"))
    cc = rg[(rg.group == "CEMENT") & rg.to.isin(p2.to.unique())]
    g = cc.groupby(["frm", "to", "rr_date", "rake_type_filled"]).tonnes.sum().reset_index()
    qF = float(g[g.rake_type_filled == "RAKE"].tonnes.median())
    qM = float(g[g.rake_type_filled == "MINI RAKE"].tonnes.median())
    D = (cc.groupby(["CNSR CODE", "to"]).tonnes.sum() / 56 * 12)
    ok = (near(qF, S["lot_sizes_t"]["full_rake"], 1e-6) and near(qM, S["lot_sizes_t"]["mini_rake"], 1e-6)
          and np.allclose(cells.set_index(["cons", "to"]).D.reindex(D.index).values, D.values, rtol=1e-6)
          and int((D / 12 < 42 * 65.66).sum()) == S["lever_a"]["main"]["low_cells"] + int(
              cells[cells.low_volume & cells.d2d.isna()].shape[0]) and diff == "")
    c.assert_("lot sizes (full rake, mini rake) and the demand of every firm-market cell recomputed from the register; "
              "low-volume count; rtsim/ unchanged", ok, f"qF {qF:.0f} t, qM {qM:.0f} t, {len(D)} cells")

    rows_ok = True
    for i in (0, len(cells) // 2, len(cells) - 1):
        r = cells.iloc[i]
        v, rr = 357 * 20.0, 0.15
        IF = v * rr * min(qF, r.D) / (2 * r.D)
        IM = v * rr * min(qM, r.D) / (2 * r.D) + 0.05 * (0 if pd.isna(r.basic_pt) else r.basic_pt)
        rows_ok &= near(IF, r.I_full, 1e-3) and near(IM, r.I_mini, 1e-3)
        best = np.nanmin([r.I_full, r.I_mini, r.I_two_point, r.I_shared])
        rows_ok &= near((r.I_full - best) / r.I_full, r.recovery, 1e-6)
    low = cells[cells.low_volume & cells.d2d.notna()]
    sh = float(low.tonnes[low.I_full / low.d2d >= 0.05].sum() / low.tonnes.sum())
    rec = float(np.average(low.recovery, weights=low.tonnes))
    rows_ok &= near(sh, S["lever_a"]["main"]["low_share_term_ge_5pct"], 1e-6) and near(
        rec, S["lever_a"]["main"]["low_recovery_tw"], 1e-6)
    c.assert_("inventory term v r min(q, D) / (2 D) recomputed by hand for three cells (full and mini rake, best "
              "option, recovery); low-volume shares recomputed", rows_ok,
              f"term >= 5 % of d2d for {sh:.1%} of low-volume t; recovery {rec:.1%}")

    # game: costs, v(N), singletons rebuilt with an LP here, Shapley by permutations, EPM in the core
    players = S["lever_b"]["players"]
    cost = {frozenset(k.split(" + ")): v * 1e7 for k, v in zip(game.coalition, game.cost_cr)}
    p4r = pd.read_csv(os.path.join(OUT, "P4_runs.csv"))
    s_run = float(p4r[(p4r.scope == "S") & (p4r.cost == "R") & (p4r.arcs == "OBS") & (p4r.headroom == 0)]
                  .saving_cr_per_yr.iloc[0])
    phi = {p: 0.0 for p in players}
    perms = list(itertools.permutations(players))
    for order in perms:
        done = frozenset()
        for p in order:
            phi[p] += (cost[done | {p}] - (cost[done] if done else 0.0)) / len(perms)
            done = done | {p}
    sh_ok = np.allclose([phi[p] / 1e7 for p in players], al.set_index("player").shapley_cost_cr.reindex(players), atol=1e-4)
    core_ok = all(al.set_index("player").epm_cost_cr.reindex(list(Sx)).sum() <= cost[Sx] / 1e7 + 1e-4
                  for Sx in cost if len(Sx) < len(players))
    rel = 1 - al.epm_cost_cr / al.cost_alone_cr
    f_ok = near(float(rel.max() - rel.min()), S["lever_b"]["epm_max_rel_gap"], 1e-6)
    x0, obs, sm, k_r, mtype, od, *_ = P4.load(json.load(open(os.path.join(OUT, "P1_summary.json"))))
    gm = pd.read_csv(os.path.join(ROOT, "data", "part2", "group_ownership.csv"))
    gnow = gm[gm.member_to >= "2026-08-31"].set_index("code").group
    arcs = pd.read_csv(os.path.join(OUT, "P4_arcs.csv"))
    cR = arcs[arcs.basis == "OBS"].set_index(["o", "m"]).c_R
    one_ok = True
    for pl in ("UTCL", players[4]):
        xs = x0[x0.firm.map(gnow) == pl]
        dem = xs.groupby("m").x0.sum()
        cap = xs.groupby("o").x0.sum()
        A = [(o, m) for o in cap.index for m in dem.index if (o, m) in cR.index]
        n = len(A)
        Aeq = np.zeros((len(dem), n))
        Aub = np.zeros((len(cap), n))
        for j, (o, m) in enumerate(A):
            Aeq[list(dem.index).index(m), j] = 1
            Aub[list(cap.index).index(o), j] = 1
        r = _lp([cR[k] for k in A], A_ub=Aub, b_ub=cap.values, A_eq=Aeq, b_eq=dem.values, bounds=(0, None),
                method="highs")
        one_ok &= near(r.fun / 1e7, cost[frozenset([pl])] / 1e7, 1e-4)
    vN = float(game[game["size"] == len(players)].saving_cr_per_yr.iloc[0])
    ok = sh_ok and core_ok and f_ok and one_ok and near(vN, s_run, 1e-3) and near(
        sum(phi.values()), cost[frozenset(players)], 1.0)
    c.assert_("game: v(all players) = the P4 system-wide saving; two stand-alone costs rebuilt with an LP here; Shapley "
              "recomputed over all 720 orders and summing to c(N); EPM split inside the core with its largest "
              "relative-saving gap recomputed", ok, f"v(N) {vN:.3f} cr/yr; EPM gap {S['lever_b']['epm_max_rel_gap']:.4f}")

    # hand-solved 3-player game: c(1)=c(2)=c(3)=10, c(12)=c(13)=c(23)=16, c(123)=21
    hc = {frozenset(k): v for k, v in [((1,), 10), ((2,), 10), ((3,), 10), ((1, 2), 16), ((1, 3), 16), ((2, 3), 16),
                                        ((1, 2, 3), 21)]}
    ph = P6.shapley([1, 2, 3], hc)
    ep, f = P6.epm([1, 2, 3], {k: v * 1e7 for k, v in hc.items()})
    c.assert_("hand-solved symmetric 3-player game: Shapley = EPM = 7 each, gap 0", all(near(ph[i], 7, 1e-9) for i in
                                                                                      (1, 2, 3))
              and all(near(ep[i] / 1e7, 7, 1e-6) for i in (1, 2, 3)) and near(f, 0, 1e-9), f"{ph}")

    # tariffs: base reproduces P2/P3/P4; T1 recomputed from the busy-season head
    p3 = json.load(open(os.path.join(OUT, "P3_summary.json")))["base_reproduces_p2"]["break_even_base"]["be_nonmetro_km"]
    p4m = float(p4r[(p4r.scope == "W") & (p4r.cost == "R") & (p4r.arcs == "OBS") & (p4r.headroom == 0)].saving_cr_per_yr.iloc[0])
    cv = cc[cc.rate_ok]
    dpo = pd.to_numeric(cv["OTHER CHARGE DPO"], errors="coerce").fillna(0)
    o2 = cv.assign(dpo=dpo).groupby(["frm", "to"]).agg(t=("tonnes", "sum"), dpo=("dpo", "sum"))
    t1 = -float((p2.set_index(["frm", "to"]).tonnes * (o2.dpo / o2.t).reindex(
        p2.set_index(["frm", "to"]).index).fillna(0)).sum()) / 1e7 / (56 / 12)
    base_cheaper = float(p2.tonnes[p2.C_rail < p2.C_road].sum() / p2.tonnes.sum())
    near90 = p2[p2.km_median <= 90]
    reb = pd.to_numeric(cv["REBATE TOTAL"], errors="coerce").fillna(0).groupby([cv.frm, cv.to]).sum()
    t2_zero = bool((reb.reindex(list(zip(near90.frm, near90.to))).fillna(0) > 0).all())
    ok = (near(tar.loc["base"].break_even_nonmetro_km, p3, 1e-6) and near(tar.loc["base"].p4_saving_cr_per_yr, p4m, 1e-4)
          and near(tar.loc["base"].rail_cheaper_share, base_cheaper, 1e-6)
          and near(tar.loc["T1 busy-season charge off"].bill_change_cr_per_yr, t1, 1e-4)
          and (t2_zero == near(tar.loc["T2 short-lead concession (context)"].bill_change_cr_per_yr, 0, 1e-9)))
    c.assert_("tariffs: the base row reproduces the P3 break-even, the P4 main saving and the P2 rail-cheaper share; "
              "T1 recomputed from the busy-season head; T2 is zero exactly when every OD within 90 km already "
              "carries a rebate", ok, f"T1 {t1:.3f} cr/yr; ODs <= 90 km: {len(near90)}, all with a rebate: {t2_zero}")

    a, b_ = S["lever_a"]["main"], S["lever_b"]
    lab = ("DROPPED" if (not a["any_cell_term_ge_5pct"] or b_["coalitions_beating_members"] == 0) else
           "SUPPORTED" if (a["low_share_term_ge_5pct"] >= 0.5 and a["low_recovery_tw"] >= 0.5
                           and b_["v_N_cr_per_yr"] > b_["alone_cr_per_yr"] and b_["core_nonempty"]) else "WEAKENED")
    c.assert_("C5 label follows the frozen rule", lab == S["c5"]["decision"], lab)
    # post-run labels: transfers vs real, value range
    pr = S["post_run_labels"]
    tvr = pd.read_csv(os.path.join(OUT, "P6_transfers_vs_real.csv")).set_index("scenario")
    vrr = pd.read_csv(os.path.join(OUT, "P6_value_range.csv"))
    q_yr = float(p2.tonnes.sum()) / (56 / 12)
    ok = True
    for nm in tvr.index:
        trn = -tar.loc[nm].bill_change_cr_per_yr
        dq = 0.416 * abs(tar.loc[nm].freight_change_pct) / 100 * q_yr
        roh = 0.5 * dq * (trn * 1e7 / q_yr) / 1e7
        ok &= near(tvr.loc[nm].transfer_ir_to_shippers_cr_per_yr, trn, 1e-5) and near(
            tvr.loc[nm].real_mode_shift_rule_of_half_cr_per_yr, roh, 1e-5)
    base_vr = 357 * 20.0 * 0.15
    cl = cells.copy()
    supp_m = 0.05 * cl.basic_pt.fillna(0)
    inv_m = cl.I_mini - supp_m
    inv_tp = cl.I_two_point - supp_m
    lowm = (cl.low_volume & cl.d2d.notna()).values
    for r in vrr.itertuples():
        k = r.v_rs_t * r.holding_rate / base_vr
        IF = cl.I_full * k
        best = np.nanmin(np.vstack([IF, inv_m * k + supp_m, inv_tp * k + supp_m, cl.I_shared * k]), axis=0)
        rec_ = (IF - best) / IF
        t_ = cl.tonnes.values
        ok &= near(float(np.average(rec_[lowm], weights=t_[lowm])), r.low_recovery_tw, 1e-6)
        ok &= near(float(t_[lowm & ((IF / cl.d2d).values >= 0.05)].sum() / t_[lowm].sum()), r.low_share_term_ge_5pct,
                   1e-6)
    ok &= near(pr["value_basis_rs_t"]["ex_plant_ex_gst"], 4900 - 1409, 1e-9) and near(
        pr["value_basis_rs_t"]["retail_ex_gst"], 357 / 1.28 * 20, 1e-9)
    c.assert_("post-run labels: each tariff transfer and its rule-of-half mode-shift saving recomputed; the 9 value x "
              "holding-rate rows of the inventory test recomputed by rescaling the cell table", ok,
              f"T1 transfer {tvr.iloc[0].transfer_ir_to_shippers_cr_per_yr:.2f}, real "
              f"{tvr.iloc[0].real_total_cr_per_yr:.2f} cr/yr")
    files = [f for f in os.listdir(OUT) if f.startswith("P6_") and f.endswith(".csv")]
    with_xy = [f for f in files if {"lat", "lon"} & set(pd.read_csv(os.path.join(OUT, f), nrows=1).columns)]
    c.assert_("committed P6 outputs carry no coordinates", not with_xy, f"{len(files)} files")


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
        c = Check("Part II - P1 door-to-door cost JBCT -> CED, validation V1/V2, LOMO, stress (part2/p1_jbct_ced.py)")
        p1(c)
        ok &= c.report()
    else:
        print("results/part2/P1_summary.json missing: run part2/p1_jbct_ced.py")
        ok = False
    if os.path.exists(os.path.join(OUT, "P2_summary.json")):
        c = Check("Part II - P2 door-to-door cost over the 27 cement markets, three groups (part2/p2_cement_markets.py)")
        p2(c)
        ok &= c.report()
    else:
        print("results/part2/P2_summary.json missing: run part2/p2_cement_markets.py")
        ok = False
    if os.path.exists(os.path.join(OUT, "P3_summary.json")):
        c = Check("Part II - P3 uncertainty over input ranges, three groups (part2/p3_uncertainty.py)")
        p3(c)
        ok &= c.report()
    if os.path.exists(os.path.join(OUT, "P4_summary.json")):
        c = Check("Part II - P4 re-assignment LPs, claim C3 (part2/p4_reassignment.py)")
        p4(c)
        ok &= c.report()
    if os.path.exists(os.path.join(OUT, "P4B_summary.json")):
        c = Check("Part II - P4b corporate groups and the class 140A tariff (part2/p4b_groups_tariff.py)")
        p4b(c)
        ok &= c.report()
    if os.path.exists(os.path.join(OUT, "P5_summary.json")):
        c = Check("Part II - P5 goods-shed congestion and shed switching, claim C4 (part2/p5_goods_shed.py)")
        p5(c)
        ok &= c.report()
    if os.path.exists(os.path.join(OUT, "P6_summary.json")):
        c = Check("Part II - P6 levers: rake size and inventory, shared rakes and cost split, tariffs; claim C5")
        p6(c)
        ok &= c.report()
    c = Check("Part II - figure files (part2/figures/)")
    figures(c)
    ok &= c.report()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
