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


def main():
    ok = True
    if not os.path.exists(os.path.join(OUT, "P0_summary.json")):
        print("results/part2/P0_summary.json missing: run tools/od_table.py first")
        return 1
    c = Check("Part II - P0 data foundation (tools/od_table.py)")
    p0(c)
    ok &= c.report()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
