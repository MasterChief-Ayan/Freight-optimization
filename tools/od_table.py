"""
od_table.py  -  Part II, layer P0 (data foundation): OD table, station master, cement goods-shed markets.

    python tools/fetch_external.py     # once: public station / PIN datasets into data/external/ (git-ignored)
    python tools/od_table.py           # -> results/part2/P0_*.csv, P0_summary.json; checks: tools/verify_part2.py

Question of the layer: what flows where on the ER inward register, at what rail cost, and where are the stations?

Inputs (tags as in the roadmap)
  REGISTER  data/raw/RR_base_IN_freight_details  via tools/rr_register.load_register()
  CITED     data/part2/station_supplement.csv    siding/goods-shed names, PINs, serving stations (erail.in, CAG audit)
  CITED     data/part2/consignor_map.csv         consignor code -> firm, graded A/B/C with the basis
  PUBLIC    data/external/datameet_railways/stations.json   station coordinates (datameet, 2016; no licence stated)
  PUBLIC    data/external/pincodes_india/pincode.csv        post-office coordinates (data.gov.in, GODL-India)

Rate definition D1 (used everywhere in Part II)
  Rs/t    = sum(TOTAL FRGT) / sum(tonnes)            over rate-valid RRs of the group (OD pair, market, commodity)
  Rs/t-km = sum(TOTAL FRGT) / sum(tonnes x charged km) over the same RRs
  rate-valid = tonnes, freight and charged km > 0 (P0-C1) and freight >= RATE_MIN Rs/t-km (P0-C2, nominal entries)
  Volumes (RRs, tonnes, total freight) always count every RR. The RR-level median Rs/t-km is kept only as the
  reproduction check of the 27-Nov-2026 commodity figures (summary key rs_tkm_rr_median_27nov).

Location grades (one per register station code)
  A  code found in the public station list (datameet)
  B  siding/goods shed placed at its serving station, which is in the public list (supplement row)
  C  placed at the robust centroid of its PIN (or district) post offices (supplement row)
  X  located, but its OD pairs fail the great-circle check (coordinates not used)
  -  not located
Geography check: the great-circle distance between two stations can never exceed the charged rail distance;
a pair that does (beyond a grade-dependent tolerance) has a wrong coordinate.

Outputs (committed; no coordinates, so nothing from the unlicensed dataset is redistributed)
  P0_od_table.csv         one row per OD pair: flows, rail cost, commodity group, siding type, consignor, geography
  P0_cement_ods.csv       cement OD pairs with firm and grades
  P0_cement_markets.csv   one row per cement destination (the P2 market list)
  P0_station_grades.csv   one row per register station code: grade and basis
  P0_concentration.csv    cumulative tonne share by OD rank (Pareto chart)
  P0_summary.json         key numbers, read by tools/verify_part2.py
Cache (git-ignored): data/processed/part2_station_master.csv (with coordinates)
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.rr_register import load_register  # noqa: E402

from part2.case import CASE, TAG, OUT, path, out, rows  # noqa: E402

EXT = os.path.join(ROOT, "data", "external")
P2DATA = os.path.join(ROOT, "data", "part2")
CACHE = os.path.join(ROOT, "data", "processed", "part2_station_master.csv")

INDIA_BOX = (6.0, 37.5, 68.0, 97.5)          # lat_min, lat_max, lon_min, lon_max
PIN_OUTLIER_KM = 50.0                       # post offices farther than this from the PIN median are dropped
GEO_TOL_KM = {"A": 5.0, "B": 15.0, "C": 30.0}  # allowance per endpoint grade (location error of the method)
RATE_MIN = 0.1                              # Rs/t-km; below this the RR freight is nominal (cleaning rule P0-C2)
CIRC_BAD = 3.0                              # rail km / straight-line km above this is not a real route (see geography)
EARTH_R = 6371.0


# --------------------------------------------------------------------------- helpers
def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_R * np.arcsin(np.sqrt(a))


def in_india(lat, lon):
    return (lat >= INDIA_BOX[0]) & (lat <= INDIA_BOX[1]) & (lon >= INDIA_BOX[2]) & (lon <= INDIA_BOX[3])


def mode_or_none(s):
    s = s.dropna()
    return s.mode().iloc[0] if len(s) else None


# --------------------------------------------------------------------------- register
def clean_register():
    d = load_register()
    d = d.rename(columns={"STATION FROM": "frm", "STATION TO": "to"}).copy()
    d["frm"] = d["frm"].astype(str).str.strip()
    d["to"] = d["to"].astype(str).str.strip()
    d["km"] = pd.to_numeric(d["DISTANCE CHRG"], errors="coerce")
    d["freight"] = d["TOTAL FRGT"]
    d["year"] = d["rr_date"].dt.year
    # RRs usable for rate statistics (volumes always keep every RR):
    #   P0-C1 positive tonnes, freight and distance;
    #   P0-C2 freight not nominal: >= RATE_MIN Rs/t-km (15 RRs carry a few rupees or a fraction of the
    #         tariff on thousands of tonnes; commodity medians are 1.17-6.53 and unchanged by the rule)
    pos = (d.tonnes > 0) & (d.freight > 0) & (d.km > 0)
    raw = np.where(pos, d.freight / (d.tonnes * d.km).where(pos, 1.0), np.nan)
    d["rate_ok"] = pos & (raw >= RATE_MIN)
    d["rs_tkm"] = np.where(d.rate_ok, raw, np.nan)
    return d


def rate_sums(d, keys):
    """Sums over rate-valid RRs for definition D1."""
    v = d[d.rate_ok].assign(tkm=lambda x: x.tonnes * x.km)
    return v.groupby(keys).agg(t_ok=("tonnes", "sum"), f_ok=("freight", "sum"), tkm_ok=("tkm", "sum"))


def od_table(d):
    g = d.groupby(["frm", "to"])
    t = g.agg(rrs=("tonnes", "size"), tonnes=("tonnes", "sum"), freight_rs=("freight", "sum"),
              km_median=("km", "median"), km_min=("km", "min"), km_max=("km", "max"),
              wagons_median=("wagons", "median"),
              first_year=("year", "min"), last_year=("year", "max"), years_active=("year", "nunique"),
              n_consignors=("CNSR CODE", "nunique"))
    ok = rate_sums(d, ["frm", "to"])
    t = t.join(ok)
    t["rs_per_t"] = t.f_ok / t.t_ok
    t["rs_per_tkm"] = t.f_ok / t.tkm_ok
    # dominant commodity group, consignor, consignee by tonnes; siding type (raw field, then back-filled)
    for col, name in (("group", "group"), ("CNSR CODE", "consignor"), ("CNSG CODE", "consignee")):
        w = d.groupby(["frm", "to", col]).tonnes.sum().reset_index()
        w = w.sort_values("tonnes", ascending=False).drop_duplicates(["frm", "to"]).set_index(["frm", "to"])
        t[name] = w[col]
        t[name + "_share"] = w.tonnes / t.tonnes
    t["siding_type_raw"] = g["SIDING TYPE"].agg(mode_or_none)
    t["siding_type_filled"] = g["siding_type_filled"].agg(mode_or_none)
    t = t.drop(columns=["t_ok", "f_ok", "tkm_ok"]).sort_values("tonnes", ascending=False)
    t["rank"] = np.arange(1, len(t) + 1)
    t["cum_share"] = t.tonnes.cumsum() / t.tonnes.sum()
    return t.reset_index()


# --------------------------------------------------------------------------- station master
def load_datameet(path):
    st = json.load(open(path, encoding="utf-8"))
    rows = []
    for f in st["features"]:
        p, geo = f["properties"], f.get("geometry")
        if not geo or not geo.get("coordinates"):
            continue
        lon, lat = geo["coordinates"][:2]
        rows.append(dict(code=str(p.get("code")).strip(), name=p.get("name"), lat=float(lat), lon=float(lon)))
    s = pd.DataFrame(rows).drop_duplicates("code").set_index("code")
    return s[in_india(s.lat, s.lon)]


def robust_centroids(df, key):
    """Median of post-office points per key after dropping points far from the first median."""
    out = {}
    for k, g in df.groupby(key):
        if len(g) == 0:
            continue
        m_lat, m_lon = g.lat.median(), g.lon.median()
        dist = haversine_km(g.lat.values, g.lon.values, m_lat, m_lon)
        keep = g[dist <= PIN_OUTLIER_KM]
        if len(keep) == 0:
            continue
        lat, lon = keep.lat.median(), keep.lon.median()
        spread = haversine_km(keep.lat.values, keep.lon.values, lat, lon).max()
        out[k] = dict(lat=lat, lon=lon, n_used=len(keep), n_all=len(g), spread_km=spread,
                      district=g.District.mode().iloc[0], state=g.StateName.mode().iloc[0])
    return pd.DataFrame.from_dict(out, orient="index")


def load_pins(path):
    p = pd.read_csv(path, dtype=str)
    p["lat"] = pd.to_numeric(p.Latitude, errors="coerce")
    p["lon"] = pd.to_numeric(p.Longitude, errors="coerce")
    p = p.dropna(subset=["lat", "lon"])
    p = p[in_india(p.lat, p.lon)]
    pins = robust_centroids(p, "Pincode")
    p["dkey"] = p.StateName.str.upper().str.strip() + "|" + p.District.str.upper().str.strip()
    districts = robust_centroids(p, "dkey")
    return pins, districts


def station_master(codes, dm, supp, pins, districts):
    rows = []
    for code in codes:
        r = dict(code=code, lat=np.nan, lon=np.nan, grade="-", basis="not located", name=None)
        if code in supp.index:
            s = supp.loc[code]
            r["name"] = s["name"]
            serving, pin = s["serving_code"], s["pin"]
            if isinstance(serving, str) and serving in dm.index:
                r.update(lat=dm.at[serving, "lat"], lon=dm.at[serving, "lon"], grade="B",
                         basis=f"at serving station {serving} ({s['serving_basis']})")
            elif isinstance(pin, str) and pin in pins.index:
                r.update(lat=pins.at[pin, "lat"], lon=pins.at[pin, "lon"], grade="C",
                         basis=f"PIN {pin} centroid of {pins.at[pin, 'n_used']} post offices")
            else:
                key = f"{str(s['state']).upper()}|{str(s['district']).upper()}"
                if key in districts.index:
                    r.update(lat=districts.at[key, "lat"], lon=districts.at[key, "lon"], grade="C",
                             basis=f"district centroid {s['district']}")
            # PIN cross-check where both a serving station and a PIN exist
            if r["grade"] == "B" and isinstance(pin, str) and pin in pins.index:
                r["pin_check_km"] = float(haversine_km(r["lat"], r["lon"], pins.at[pin, "lat"], pins.at[pin, "lon"]))
            if isinstance(pin, str) and pin in pins.index:
                r["pin_district"] = pins.at[pin, "district"]
                a = {w[:5] for w in str(pins.at[pin, "district"]).upper().split() if len(w) >= 4}
                b = {w[:5] for w in str(s["district"]).upper().split() if len(w) >= 4}
                r["pin_district_conflict"] = not (a & b)
        elif code in dm.index:
            r.update(lat=dm.at[code, "lat"], lon=dm.at[code, "lon"], grade="A", basis="code in public station list",
                     name=dm.at[code, "name"])
        rows.append(r)
    return pd.DataFrame(rows).set_index("code")


def geography(od, sm):
    """Great-circle km per pair, and the location check.

    A pair is 'bad' when the straight line is longer than the charged rail distance (beyond the
    grade allowances) or when rail km / straight-line km exceeds CIRC_BAD (placed too close). A station
    whose pairs are mostly bad has a wrong coordinate: grade X, coordinate dropped. Evidence for
    CIRC_BAD: reliably placed (A-A) pairs, by lead band, are written to the summary (circuity_AA_bands).
    """
    o = od.join(sm[["lat", "lon", "grade"]].add_prefix("o_"), on="frm")
    o = o.join(sm[["lat", "lon", "grade"]].add_prefix("d_"), on="to")
    both = o.o_lat.notna() & o.d_lat.notna()
    o["gc_km"] = np.where(both, haversine_km(o.o_lat, o.o_lon, o.d_lat, o.d_lon), np.nan)
    tol = o.o_grade.map(GEO_TOL_KM).fillna(0) + o.d_grade.map(GEO_TOL_KM).fillna(0)
    circ = o.km_median / o.gc_km
    o["bad"] = both & ((o.gc_km > o.km_min + tol) | (circ > CIRC_BAD))
    aa = o[both & (o.o_grade == "A") & (o.d_grade == "A")]
    bands = {}
    for lo, hi in ((0, 60), (60, 100), (100, 150), (150, 1e9)):
        c = (aa.km_median / aa.gc_km)[(aa.km_median >= lo) & (aa.km_median < hi)]
        bands[f"{lo}-{int(hi) if hi < 1e9 else 'max'}"] = [int(len(c)), round(float(c.quantile(0.99)), 2)]
    # iterative attribution: flag the station with the worst share of bad tonnes, drop its pairs, re-test
    suspect, live = [], both.copy()
    while True:
        stats = {}
        for end in ("frm", "to"):
            g = o[live].groupby(end).agg(n=("bad", "size"), nb=("bad", "sum"), t=("tonnes", "sum"))
            g["tb"] = o[live & o.bad].groupby(end).tonnes.sum()
            for code, r in g.fillna(0).iterrows():
                a = stats.get(code, [0, 0, 0.0, 0.0])
                stats[code] = [a[0] + r.n, a[1] + r.nb, a[2] + r.t, a[3] + r.tb]
        cand = {c: (tb / t, nb) for c, (n, nb, t, tb) in stats.items()
                if nb >= 2 and (tb / t >= 0.25 or nb / n >= 0.5)}
        if not cand:
            break
        worst = max(cand, key=lambda c: cand[c])
        suspect.append(worst)
        live &= (o.frm != worst) & (o.to != worst)
    suspect = sorted(suspect)
    sm.attrs["circuity_AA_bands"] = bands
    sm.loc[suspect, ["grade", "basis"]] = ["X", "fails the great-circle / circuity check (coordinate dropped)"]
    sm.loc[suspect, ["lat", "lon"]] = np.nan
    o = o.drop(columns=["o_lat", "o_lon", "d_lat", "d_lon", "bad"])
    o["o_grade"] = o.frm.map(sm.grade)
    o["d_grade"] = o.to.map(sm.grade)
    usable = o.o_grade.isin(["A", "B", "C"]) & o.d_grade.isin(["A", "B", "C"])
    o.loc[~usable, "gc_km"] = np.nan
    o["circuity"] = o.km_median / o.gc_km
    tol = o.o_grade.map(GEO_TOL_KM).fillna(0) + o.d_grade.map(GEO_TOL_KM).fillna(0)
    o["geo_violation"] = usable & ((o.gc_km > o.km_min + tol) | (o.circuity > CIRC_BAD))
    return o, sm, suspect


# --------------------------------------------------------------------------- cement
def cement_tables(d, od, cmap):
    """OD table and destination table of the case (inputs/<case>.json: commodity group and destinations)."""
    c = rows(d)
    cod = od_table(c)
    cod = cod.merge(od[["frm", "to", "gc_km", "circuity", "o_grade", "d_grade", "geo_violation"]], on=["frm", "to"])
    cod["firm"] = cod.consignor.map(cmap.firm)
    cod["firm_grade"] = cod.consignor.map(cmap.grade).fillna("C")
    g = c.groupby("to")
    m = g.agg(rrs=("tonnes", "size"), tonnes=("tonnes", "sum"), n_origins=("frm", "nunique"),
              n_consignors=("CNSR CODE", "nunique"), wagons_median=("wagons", "median"),
              km_median=("km", "median"))
    r = rate_sums(c, "to")
    m["rs_per_t"] = r.f_ok / r.t_ok
    m["rs_per_tkm"] = r.f_ok / r.tkm_ok
    m["siding_type_raw"] = g["SIDING TYPE"].agg(mode_or_none)
    sh = c.groupby(["to", "frm"]).tonnes.sum() / c.groupby("to").tonnes.sum()
    m["n_origins_5pct"] = (sh >= 0.05).groupby(level=0).sum()
    m["top_origin"] = sh.groupby(level=0).idxmax().str[1]
    m["top_origin_share"] = sh.groupby(level=0).max()
    m["origin_hhi"] = (sh ** 2).groupby(level=0).sum()
    csh = c.groupby(["to", "CNSR CODE"]).tonnes.sum() / c.groupby("to").tonnes.sum()
    m["top_consignor"] = csh.groupby(level=0).idxmax().str[1]
    m["top_consignor_share"] = csh.groupby(level=0).max()
    m["multi_origin"] = m.n_origins_5pct >= 2
    m = m.sort_values("tonnes", ascending=False)
    return cod.sort_values("tonnes", ascending=False), m.reset_index()


def tonne_weighted_median(x, w):
    o = np.argsort(x.values)
    xs, ws = x.values[o], w.values[o]
    return float(xs[np.searchsorted(np.cumsum(ws) / ws.sum(), 0.5)])


# --------------------------------------------------------------------------- main
def main():
    os.makedirs(OUT, exist_ok=True)
    d = clean_register()
    od = od_table(d)

    dm = load_datameet(os.path.join(EXT, "datameet_railways", "stations.json"))
    pins, districts = load_pins(os.path.join(EXT, "pincodes_india", "pincode.csv"))
    supp = pd.read_csv(os.path.join(P2DATA, "station_supplement.csv"), dtype=str).set_index("code")
    cmap = pd.read_csv(path(CASE["files"]["consignor_map"]), dtype=str).set_index("code")

    codes = sorted(set(od.frm) | set(od.to))
    sm = station_master(codes, dm, supp, pins, districts)
    od, sm, suspect = geography(od, sm)
    cod, cm = cement_tables(d, od, cmap)

    # ---------------- summary numbers (read by verify_part2.py)
    t_from = d.groupby("frm").tonnes.sum()
    t_to = d.groupby("to").tonnes.sum()
    located = sm.grade.isin(["A", "B", "C"])
    loc_codes = set(sm.index[located])
    c = rows(d)
    corig = c.groupby("frm").tonnes.sum()
    rate = d[d.rate_ok].groupby("group").rs_tkm.median()          # 27-Nov reproduction check only
    rg = rate_sums(d, "group")
    rate_w = rg.f_ok / rg.tkm_ok
    FO = CASE["p0"]["focus"]                            # focus firm and pair (cement: Nuvoco, JBCT -> CED)
    nv = od_table(d[d["CNSR CODE"] == FO["consignor"]])  # every pair the focus firm ships on (its RRs only)
    nv_types = nv.groupby(["group", "siding_type_filled"]).agg(n=("tonnes", "size"), t=("tonnes", "sum"))
    jc = od[(od.frm == FO["origin"]) & (od.to == FO["dest"])].iloc[0]
    craw = c.dropna(subset=["SIDING TYPE"])
    geo = od[od.gc_km.notna()]
    S = {
        "rrs": int(len(d)), "tonnes_mt": round(d.tonnes.sum() / 1e6, 2),
        "freight_rs_cr": round(d.freight.sum() / 1e7, 1),
        "od_pairs": int(len(od)), "origins": int(od.frm.nunique()), "destinations": int(od.to.nunique()),
        "rrs_rate_excluded": int((~d.rate_ok).sum()),
        "rrs_nominal_freight": int(((d.tonnes > 0) & (d.freight > 0) & (d.km > 0) & ~d.rate_ok).sum()),
        "pairs_for_50_80_90": [int((od.cum_share < q).sum() + 1) for q in (0.5, 0.8, 0.9)],
        "top10_50_100_share": [round(float(od.cum_share.iloc[k - 1]) * 100, 1) for k in (10, 50, 100)],
        "rate_definition": "D1: sum(freight)/sum(tonnes) and sum(freight)/sum(tonne-km) over rate-valid RRs",
        "rs_per_tkm": {k: round(float(v), 2) for k, v in rate_w.items()},
        "rs_tkm_rr_median_27nov": {k: round(float(v), 2) for k, v in rate.items()},
        "od_conservation": {"rrs": int(od.rrs.sum()), "tonnes_mt": round(od.tonnes.sum() / 1e6, 2),
                            "freight_rs_cr": round(od.freight_rs.sum() / 1e7, 1)},
        "stations": {"codes": len(codes), "by_grade": sm.grade.value_counts().to_dict(),
                     "suspect_X": sorted(suspect),
                     "origin_tonne_share_located": round(float(t_from[t_from.index.isin(loc_codes)].sum() / t_from.sum()), 3),
                     "dest_tonne_share_located": round(float(t_to[t_to.index.isin(loc_codes)].sum() / t_to.sum()), 3),
                     "all_inside_india": bool(in_india(sm.lat.dropna(), sm.lon.dropna()).all()),
                     "pin_check_km": sorted(round(float(v), 1) for v in sm.get("pin_check_km", pd.Series(dtype=float)).dropna()),
                     "circuity_AA_bands_n_p99": sm.attrs.get("circuity_AA_bands"),
                     "pin_district_conflicts": sorted(sm.index[sm.get("pin_district_conflict", pd.Series(False, index=sm.index)).fillna(False).astype(bool)])},
        "geo_check": {"pairs_geocoded": int(len(geo)), "tonne_share_geocoded": round(float(geo.tonnes.sum() / od.tonnes.sum()), 3),
                      "violations_after_X": int(geo.geo_violation.sum()),
                      "violation_tonne_share": round(float(geo[geo.geo_violation].tonnes.sum() / geo.tonnes.sum()), 4),
                      "circuity_median": round(float(geo.circuity.median()), 2),
                      "circuity_p05_p95": [round(float(geo.circuity.quantile(q)), 2) for q in (0.05, 0.95)]},
        TAG: {"tonnes_mt": round(c.tonnes.sum() / 1e6, 1),
                   "goods_shed_share_filled": round(float(c[c.siding_type_filled == "GOODS SHED"].tonnes.sum() / c.tonnes.sum()), 3),
                   "goods_shed_share_raw": round(float(craw[craw["SIDING TYPE"] == "GOODS SHED"].tonnes.sum() / craw.tonnes.sum()), 3),
                   "raw_field_rr_share": round(len(craw) / len(c), 3),
                   "destinations": int(c.to.nunique()), "multi_origin_destinations": int(cm.multi_origin.sum()),
                   "origins": int(c.frm.nunique()),
                   "destinations_located": int(cm.to.isin(loc_codes).sum()),
                   "origin_tonne_share_located": round(float(corig[corig.index.isin(loc_codes)].sum() / corig.sum()), 3),
                   "wagons_per_rr_median": float(c.wagons.median()),
                   "lead_km_tonne_weighted_median": tonne_weighted_median(c.km, c.tonnes),
                   "share_below_300km": round(float(c[c.km < 300].tonnes.sum() / c.tonnes.sum()), 3),
                   "share_below_700km": round(float(c[c.km < 700].tonnes.sum() / c.tonnes.sum()), 3),
                   "consignors": int(c["CNSR CODE"].nunique()),
                   "consignors_graded": int(c["CNSR CODE"].drop_duplicates().isin(cmap.index).sum()),
                   "consignor_tonnes_grade_A_or_B": round(float(c[c["CNSR CODE"].map(cmap.grade).isin(["A", "B"])].tonnes.sum() / c.tonnes.sum()), 3)},
        FO["key"]: {"rrs": int((d["CNSR CODE"] == FO["consignor"]).sum()),
                    "tonnes_mt": round(d[d["CNSR CODE"] == FO["consignor"]].tonnes.sum() / 1e6, 2),
                   "od_pairs": int(len(nv)),
                   "od_types": {f"{g}|{s}": [int(r.n), round(r.t / 1e6, 2)] for (g, s), r in nv_types.iterrows()},
                   "top_pair_by_tonnes": f"{nv.iloc[0].frm}->{nv.iloc[0].to}",
                   f"{FO['origin']}_{FO['dest']}": {"rrs": int(jc.rrs), "tonnes_mt": round(jc.tonnes / 1e6, 2), "km": float(jc.km_median),
                                "rs_per_t": round(float(jc.rs_per_t), 1), "wagons_median": float(jc.wagons_median),
                                "siding_type_raw": jc.siding_type_raw, "gc_km": None if pd.isna(jc.gc_km) else round(float(jc.gc_km), 1),
                                "grades": f"{jc.o_grade}/{jc.d_grade}"}},
    }

    # ---------------- write outputs
    keep = ["rank", "frm", "to", "rrs", "tonnes", "cum_share", "freight_rs", "rs_per_t", "rs_per_tkm",
            "km_median", "km_min", "km_max", "wagons_median", "group", "group_share", "consignor", "consignor_share",
            "n_consignors", "consignee", "consignee_share", "siding_type_raw", "siding_type_filled",
            "first_year", "last_year", "years_active", "o_grade", "d_grade", "gc_km", "circuity", "geo_violation"]
    od[keep].to_csv(os.path.join(OUT, "P0_od_table.csv"), index=False, float_format="%.4f")
    cod_keep = ["frm", "to", "rrs", "tonnes", "rs_per_t", "rs_per_tkm", "km_median", "wagons_median", "consignor",
                "consignor_share", "firm", "firm_grade", "siding_type_raw", "o_grade", "d_grade", "gc_km", "circuity",
                "geo_violation", "first_year", "last_year"]
    cod[cod_keep].to_csv(out("P0_{tag}_ods.csv"), index=False, float_format="%.4f")
    cm["d_grade"] = cm.to.map(sm.grade)
    cm.to_csv(out("P0_{tag}_markets.csv"), index=False, float_format="%.4f")
    sm[["name", "grade", "basis"]].to_csv(os.path.join(OUT, "P0_station_grades.csv"))
    od[["rank", "tonnes", "cum_share"]].to_csv(os.path.join(OUT, "P0_concentration.csv"), index=False, float_format="%.6f")
    with open(os.path.join(OUT, "P0_summary.json"), "w") as f:
        json.dump(S, f, indent=1, default=str)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    sm.to_csv(CACHE)                                  # with coordinates: cache only, git-ignored

    # ---------------- log
    print(f"RRs {S['rrs']:,}  tonnes {S['tonnes_mt']} Mt  OD pairs {S['od_pairs']:,} "
          f"({S['origins']:,} origins -> {S['destinations']} destinations)")
    print(f"pairs for 50/80/90 % of tonnes: {S['pairs_for_50_80_90']}; top 10/50/100 share {S['top10_50_100_share']} %")
    print(f"rail Rs/t-km (D1, weighted): {S['rs_per_tkm']}")
    print(f"rail Rs/t-km RR medians (27-Nov check): {S['rs_tkm_rr_median_27nov']}")
    st = S["stations"]
    print(f"stations {st['codes']}: grades {st['by_grade']}; suspect {st['suspect_X']}; "
          f"tonnes located: origins {st['origin_tonne_share_located']}, destinations {st['dest_tonne_share_located']}")
    print(f"geo check: {S['geo_check']}")
    print(f"{TAG}: {S[TAG]}")
    print(f"{FO['key']}: {S[FO['key']]}")


if __name__ == "__main__":
    main()
