"""P8 task R2: every number and count word in the reporting documents, checked against results/.

    python3 tools/audit_part2_docs.py            -> results/p8/AUDIT.md (exit 1 if a number is unexplained)

Documents: README.md, docs/PROCEDURE.md, docs/CLAIM_LEDGER.md, docs/RESULTS_AND_LIMITS.md (docs/P8_PREREGISTRATION.md
section 3). Each number token (outside code spans, links, dates, names) must equal, at the precision shown, a fact:
  - harvested: every numeric value in the Part II summaries (cement and coal), with a unit read from its key;
  - curated:   values computed here from result CSVs and logs (Part I and Part II), with their unit;
  - static:    inputs, rules, thresholds and sources, each with where it comes from.
A token matches only a fact of the same unit (%, cr, Rs/t, km, Mt, h, rakes/day ...), or a unit-less fact when it
has no unit. Every count word is listed with its context and the verdict recorded in COUNT_WORDS (or flagged).
"""
import glob
import json
import os
import re
import sys
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R1, RC, RK = (os.path.join(ROOT, "results", d) for d in ("", "part2", "part2_coal_mtps14"))
DOCS = ["README.md", "docs/PROCEDURE.md", "docs/CLAIM_LEDGER.md", "docs/RESULTS_AND_LIMITS.md"]
FACTS = []          # (unit, value, label, kind)


def fact(unit, value, label, kind="curated"):
    FACTS.append((unit, float(value), label, kind))


# ---------------------------------------------------------------- harvested: Part II summaries
UNIT_HINTS = [  # (regex on the key path, unit); first match wins; shares and % also get a x100 copy
    (r"(pct|_percent|mape)", "pct"),
    (r"(rs_per_t|rs_t\b|_rs_t_|rs_per_rake)", "rst"),
    (r"(cr_per_yr|_cr$|_cr_|baseline_cr|optimum_cr|g_cr|cost_cr|saving_cr)", "cr"),
    (r"(share|recovery|_tw$|robust|ratio|fraction|in_sample|out_of_sample|v1|hhi|within$|ci95|\bse\b)", "share"),
    (r"(freight|c_rail|c_road|ends|w_a|w_b|rail_minus_road|v_rs)", "rst"),
    (r"(_km|km$|lead|break_even|l50)", "km"),
    (r"(_mt$|tonnes_mt|_mt\b)", "mt"),
    (r"(_t$|width_t)", "t"),
    (r"(detention|dwell|_h$|wait_h|hours)", "h"),
    (r"(per_day|last_stable|ceiling|lam\b|rakes)", "rpd"),
    (r"(tau)", "bare"),
]


def harvest(path, tag):
    def walk(o, p):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, p + [str(k)])
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, p + [str(i)])
        elif isinstance(o, (int, float)) and not isinstance(o, bool) and o == o:
            named = [k for k in p if not k.isdigit()]
            leaf = "_".join(named[-1:]).lower() if p[-1:] and not p[-1].isdigit() else ".".join(named[-2:]).lower()
            unit = next((u for rx, u in UNIT_HINTS if re.search(rx, leaf)), "any")
            fact(unit, o, f"{tag}:{'.'.join(p)}", "harvested")
            if unit == "share" or (unit == "pct" and abs(o) <= 1):
                fact("pct", o * 100, f"{tag}:{'.'.join(p)} x100", "harvested")
    walk(json.load(open(path)), [])


for d, tag in ((RC, "cement"), (RK, "coal")):
    for f in sorted(glob.glob(os.path.join(d, "*_summary.json"))):
        harvest(f, f"{tag}/{os.path.basename(f)}")


# ---------------------------------------------------------------- curated: Part I (README "What we found")
def c1(name):
    return pd.read_csv(os.path.join(R1, name + ".csv"))


env = c1("layer5_S4_envelope").set_index("case")
fact("h", env.loc["base", "detention"], "Part I base detention (layer5_S4_envelope)")
fact("h", env.loc["base", "detention_ci"], "Part I base detention CI")
fact("h", env.loc["all favourable ends", "detention"], "envelope, all favourable")
fact("h", env.loc["all unfavourable ends", "detention"], "envelope, all unfavourable")
l1 = open(os.path.join(R1, "l1.log")).read()
fact("h", float(re.search(r"physical model only : detention\s+([\d.]+) h", l1).group(1)), "physical only (l1.log)")
d = c1("layer3_E11_decomposition").mean()
for v, lab in ((1 - d.flat / d.full, "admin share of waiting"), (1 - d.nocal / d.full, "office hours share"),
               (1 - d.norw / d.full, "rework share"), ((d.flat - d.bound) / d.full, "sequencing share (<=)"),
               (d.bound / d.full, "irreducible share")):
    fact("pct", v * 100, f"E11 decomposition: {lab}")
e = c1("layer4_E12_interventions").set_index("scenario").d_mean_detention_hr
fact("h", -e["digitalise all admin"], "E12 digitalise all admin saves")
fact("h", -e["2nd line + 2nd crew"], "E12 2nd line + crew saves")
fact("h", e["2nd loading line"], "E12 2nd line alone (+)")
fact("x", e["digitalise all admin"] / e["2nd line + 2nd crew"], "E12 procedure / capital ratio")
own = c1("layer1_attribution").groupby("owner").share_pct.sum()
for k in ("terminal", "client", "railway"):
    fact("pct", own[k], f"layer1 attribution: {k}")
b = c1("layer5_S1_bounds").set_index("param")
for prm in ("hours_terminal_shift", "load_rate"):
    fact("h", b.loc[prm, "detention_at_low"], f"S1 bounds {prm} low")
    fact("h", b.loc[prm, "detention_at_high"], f"S1 bounds {prm} high")
hs = c1("layer5b_hours_sweep").set_index("terminal_hours_per_day")
fact("h", hs.loc[17, "saving_from_one_more_hour_h"], "hours sweep: 16 -> 17 h saves")
for hh in (8, 16, 24):
    fact("h", hh, f"terminal hours per day {hh} (sweep grid)", "static")
e14 = c1("layer4_E14_pricing")
for v in (e14.demurrage.min(), e14.demurrage.max()):
    fact("rs", v / 1e6, "E14 demurrage range (Rs M)")
b5 = e14[e14.base_free_time_hr == 5].set_index("penal_x").demurrage
fact("rs", b5[1.0] / 1e6, "E14 base free time, penal x1 (Rs M)"); fact("none", b5[2.0] / 1e6, "E14 penal x2 (Rs M)")
fact("h", e14.detention_hr.max() - e14.detention_hr.min(), "E14 detention change")
c2 = c1("layer6_C2_levers")
fact("count", c2.commodity.nunique(), "layer6 materials")
g = c2[c2.lever.str.startswith(("G1", "G2"))].d_detention_h
fact("h", -g.max(), "24/7 + digital release, smallest cut"); fact("h", -g.min(), "24/7 + digital release, largest cut")
bulk = c2[c2.lever.str.startswith(("S2", "S3")) & (c2.d_detention_h < -1)].d_detention_h
fact("h", -bulk.max(), "precise/silo loading, smallest cut (bulk)"); fact("h", -bulk.min(), "largest cut (bulk)")
c4 = c1("layer6_C4_labour_breakeven")
fact("rs", c4.max_spend_cash_only_Rs.min(), "50% faster loading: demurrage worth per rake, min")
fact("rs", c4.max_spend_cash_only_Rs.max(), "max")
c5 = c1("layer6_C5_labour_vs_demurrage")
fact("rst", c5[c5.commodity.str.startswith("COAL")].breakeven_Rs_per_t.mean(), "break-even Rs/t, bulk (coal)")
fact("rst", c5[c5.commodity.str.startswith("CEMENT")].breakeven_Rs_per_t.mean(), "break-even Rs/t, bagged (cement)")
e10 = c1("layer3_E10_fairness").set_index("ageing_weight").worst_wait
fact("h", e10[0.0], "E10 worst wait, no ageing"); fact("h", e10[0.5], "E10 worst wait, ageing 0.5")
fact("pct", (1 - e10[0.5] / e10[0.0]) * 100, "E10 cut")
o2 = c1("layer7_O2_rank_stability")
fact("count", len(o2) - 1, "layer7 stress tests (rows minus the base row)")
fact("none", o2.kendall_tau_vs_built.min(), "layer7 min Kendall tau")
fact("count", 6, "layer7 interventions ranked (E12 minus base and 2nd loco/line rows)", "static")
b2 = c1("layer8_B2_cause_split").set_index("package")
for col in ("detention_h", "loading_physical_h", "paperwork_working_time_h", "rework_h", "waiting_for_office_to_open_h"):
    fact("h", b2.loc["TODAY", col], f"B2 today {col}")
fact("h", b2.loc["A paperwork 24/7 + digital release", "detention_h"], "B2 package A detention")
b3 = c1("layer8_B3_money").set_index("package").demurrage_per_rake
fact("rs", b3["TODAY"], "B3 demurrage per rake today"); fact("rs", b3["A paperwork 24/7 + digital release"], "B3 A")
b7 = c1("layer8_B7_damage")
w = b7.pivot_table(index=["package", "p_defect_per_wagon"], columns="policy", values="wagons_tied_up").dropna()
ratio = w["return_rake"] / w["detach"]
fact("x", ratio.min(), "B7 return / detach wagon time, min"); fact("x", ratio.max(), "B7 max")
k2 = c1("layer9_K2_capacity").set_index("config")
fact("h", k2.loc["TODAY", "wait_h_at_292"], "K2 wait today")
for cfg, lab in (("TODAY", "today"), ("A paperwork 24/7 + digital release", "A"), ("C = B + faster loading", "C"),
                 ("TODAY + 2nd line + 2nd crew", "2nd line + crew"), ("A + 2nd line + 2nd crew", "A + 2nd line")):
    fact("rpy", k2.loc[cfg, "same_service_capacity_rakes_per_yr"], f"K2 same-service capacity {lab}")
    fact("none", k2.loc[cfg, "same_service_capacity_rakes_per_yr"], f"K2 same-service capacity {lab}")
fact("pct", k2.loc["A paperwork 24/7 + digital release", "extra_pct_vs_today"], "K2 A vs today")
fact("pct", k2.crew_util_at_capacity.max() * 100, "K2 crew utilisation, max"); fact("pct", k2.loco_util_at_capacity.max() * 100, "K2 loco, max")
k3 = c1("layer9_K3_queue_check"); k3 = k3[(k3.offices == "all open 24/7") & (k3.line_util < 0.8)]
fact("none", k3.sim_over_PK.min(), "K3 sim / PK, min (offices open, util < 0.8)"); fact("none", k3.sim_over_PK.max(), "K3 max")
sys.path.insert(0, ROOT)
from rtsim.calibration import REGISTRY  # noqa: E402
st = pd.Series([p.status for p in REGISTRY]).value_counts()
fact("count", len(REGISTRY), "rtsim.calibration parameters")
for k, v in st.items():
    fact("none", v, f"calibration parameters {k}")
field = open(os.path.join(R1, "field.log")).read()
p0 = json.load(open(os.path.join(RC, "P0_summary.json")))
for k, v in (("rrs", None), ):
    pass
fact("count", len(glob.glob(os.path.join(ROOT, "data/raw/RR_base_IN_freight_details/*/*.xls*"))), "register files")
fact("none", len(glob.glob(os.path.join(ROOT, "data/raw/RR_base_IN_freight_details/*/*.xls*"))), "register files")

# ---------------------------------------------------------------- curated: Part II (derived values)
def js(d, f):
    return json.load(open(os.path.join(d, f)))


for tag, D in (("cement", RC), ("coal", RK)):
    g = js(D, "P4B_summary.json")["gap_split"] if "gap_split" in js(D, "P4B_summary.json") else None
    s5 = js(D, "P5_summary.json")["part1_link_waiting_cost"]
    fact("cr", s5["system_today_cr_per_yr"] - s5["system_A_cr_per_yr"], f"{tag} package A cut, system view")
    fact("cr", s5["payer_today_cr_per_yr"] - s5["payer_A_cr_per_yr"], f"{tag} package A cut, payer view")
    for k, v in s5.items():
        fact("rs", v, f"{tag} P5 {k} (Rs ... cr/yr written as 'Rs x -> y')")
        fact("none", v, f"{tag} P5 {k} (end of a range)")
for tag, D in (("cement", RC), ("coal", RK)):
    s4b = js(D, "P4B_summary.json")
    def find(o, key, acc):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == key:
                    acc.append(v)
                find(v, key, acc)
        elif isinstance(o, list):
            for v in o:
                find(v, key, acc)
        return acc
    for v in find(s4b, "within_group_share_of_G", []):
        fact("pct", (1 - v) * 100, f"{tag} P4b inter-firm/owner share of the gap (1 - within-group share)")
rec = pd.read_csv(os.path.join(RK, "P7R_receivers.csv")).set_index("receiver")
for r_, row in rec.iterrows():
    fact("pct", row.share_of_tonnes * 100, f"coal receivers: {r_} tonne share")
    fact("mt", row.tonnes_mt, f"coal receivers: {r_} Mt")
    fact("count", row.destinations, f"coal receivers: {r_} destinations"); fact("count", row.ods, f"{r_} ODs")
runs = pd.read_csv(os.path.join(RC, "P4_runs.csv"))
fact("count", len(runs), "cement P4 LPs (rows of P4_runs.csv)"); fact("none", len(runs), "cement P4 LPs")
for D, tag in ((RC, "cement"), (RK, "coal")):
    s3 = js(D, "P3_summary.json")
    for sd, v in s3["c2"].get("by_seed", {}).items() if isinstance(s3["c2"].get("by_seed"), dict) else []:
        pass
fact("mt", pd.read_csv(os.path.join(RC, "P0_od_table.csv")).tonnes.sum() / 1e6, "register tonnes (P0_od_table.csv)")
for D, tag in ((RC, "cement"), (RK, "coal")):
    for r_ in pd.read_csv(os.path.join(D, "P2_groups.csv")).itertuples():
        fact("pct", r_.near_parity_share * 100, f"{tag} P2_groups near-parity share, {r_.group}")
sm = os.path.join(ROOT, "data/processed/part2_station_master.csv")   # git-ignored cache rebuilt by P0
if os.path.exists(sm):
    import numpy as np
    m = pd.read_csv(sm).set_index("code")
    la1, lo1, la2, lo2 = (np.radians(m.loc[c_, x_]) for c_ in ("DKAE", "SPGJ") for x_ in ("lat", "lon"))
    fact("km", 2 * 6371.0088 * np.arcsin(np.sqrt(np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2)
                                                 * np.sin((lo2 - lo1) / 2) ** 2)), "DKAE-SPGJ straight line (station master)")

s3c = js(RC, "P3_summary.json")["c1"]["robust_c1_share"]
fact("pct", s3c["inner"] * 100, "cement P3 robust-C1 share, inner"); fact("pct", s3c["full"] * 100, "robust-C1 share, full")
for r_ in js(RC, "P5_summary.json")["part1_link"]:
    if r_["lines"] == 1:
        fact("none", r_["last_stable"], f"cement P5 one line, {r_['package']}: last stable rate (rakes/day)")
f2 = pd.read_csv(os.path.join(RC, "P5_f2_switched_flows.csv"))
for r_ in f2[(f2.m == "DKAE") & f2.o.isin(["JBCT", "ACCJ"])].itertuples():
    fact("pct", r_.route_s_o_om * 100, f"cement F2: other charges / basic on {r_.o} -> DKAE (register)")
rob = pd.read_csv(os.path.join(RC, "P3_od_robustness.csv"))
for g_, d_ in rob.groupby("group"):
    fact("pct", (d_.tonnes * (d_.rail_cheaper_share_full >= 0.8)).sum() / d_.tonnes.sum() * 100,
         f"cement P3: rail cheaper in >= 80 % of full-range draws, {g_} (P3_od_robustness.csv)")
dec = js(RC, "P4B_summary.json")["groups"]["decomposition"]["R"]
fact("pct", dec["inter_firm_cr_per_yr"] / dec["S_cr_per_yr"] * 100, "cement P4b: inter-group share of the system-wide saving")
vr = pd.DataFrame(js(RC, "P6_summary.json")["post_run_labels"]["value_range"])
for col in ("low_term_share_d2d_tw", "low_recovery_tw"):
    fact("pct", vr[col].min() * 100, f"cement P6 value range {col}, min"); fact("pct", vr[col].max() * 100, f"{col}, max")


# ---------------------------------------------------------------- static: inputs, rules, thresholds, sources
STATIC = [
    ("km", 300, "lead-group boundary (inputs/cement_er.json p1.groups; coal p1.groups)"),
    ("km", 250, "C2 band lower edge (docs/P3_DESIGN.md)"), ("km", 700, "C2 band upper edge"),
    ("km", 200, "C2 reporting edge (docs/P3_DESIGN.md)"), ("km", 1000, "C2 reporting edge"),
    ("km", 1700, "lead grid end (inputs p3.lead_grid)"), ("km", 10, "last mile 10/20/30 km (E29)"),
    ("km", 20, "last mile"), ("km", 30, "last mile; P5 switching radius (D1)"), ("km", 50, "last mile 30-50 km (C2 wording); P5 radius range"),
    ("km", 90, "short-lead rebate distance (P6 T2)"), ("km", 400, "V2 unit-test step (P1)"),
    ("pct", 80, "robustness line (docs/P3_DESIGN.md)"), ("pct", 40, "C1 drop line"), ("pct", 50, "decision lines"),
    ("pct", 1, "materiality threshold (P4, P5)"), ("pct", 0.25, "drop threshold (P4, P5)"), ("pct", 5, "P5 / P6 thresholds; 5 % supplements (RULE)"),
    ("pct", 95, "confidence level"), ("pct", 15, "near-parity band (P1)"), ("pct", 10, "holding rate 10/15/20 % (P6 D1)"), ("pct", 20, "holding rate"),
    ("pct", 100, "share"), ("pct", 0, "zero"),
    ("none", 0.7, "Kendall tau threshold (P4)"), ("none", 0.5, "tau drop threshold"),
    ("rs_per_h", 3000, "ASSUMED rake idle cost (inputs p5)"), ("h_rate", 3000, "idle cost"),
    ("rs_per_bag", 357, "E39"), ("rs_per_bag", 385, "E40"), ("rs_per_bag", 395, "E40"),
    ("h", 14, "TERI detention benchmark 14-17 h"), ("h", 17, "TERI benchmark"), ("h", 10, "P5 10 h measure"),
    ("count", 2000, "draws per design (P3)"), ("none", 2000, "draws"), ("count", 27, "cement markets"), ("count", 14, "coal plants"),
    ("count", 6454, "OD pairs (P0)"), ("count", 220395, "register receipts (P0)"), ("count", 85, "cement outputs at step A (P7 section 8)"),
    ("none", 85, "cement outputs at step A"), ("count", 70, "Part I model checks (18 + 13 + 12 + 14 + 13)"), ("none", 70, "Part I checks"),
    ("count", 37, "Part I extension checks"), ("count", 107, "Part I checks in all"), ("none", 107, "Part I checks"),
    ("count", 109, "Part II checks on cement (28 + 24 + 7 + 9 + 14 + 7 + 11 + 8 + 1)"), ("none", 109, "Part II checks"),
    ("none", 18, "rtsim.verify checks"), ("none", 13, "verify_admin / verify_damage checks"), ("none", 12, "verify_trucks checks"),
    ("none", 14, "verify_optimiser checks"), ("count", 56, "register months / files"), ("none", 56, "register files"),
    ("count", 3, "three declared fixes (P7R)"), ("count", 4, "four declared files (P7R)"),
    ("t", 35, "truck load for the road side (rtsim TruckConfig)"),
    ("none", 42, "P5 profile: 42 BCN wagons per rake (inputs/cement_er.json p5)"),
]
for u, v, lab in STATIC:
    fact(u, v, lab, "static")


# ---------------------------------------------------------------- scanner
NUM = re.compile(r"(?<![\w.#/\-–])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?([kM]?)(?![\w])")
UNIT_AFTER = [  # regex at the start of the text after a token (after skipping a range's other ends)
    (r"\s*%", "pct"), (r"\s*cr(/yr|\b)|\s*crore", "cr"), (r"/t-km|\s*Rs/t-km", "rstkm"), (r"\s*Rs/t\b|/t\b", "rst"),
    (r"\s*km\b", "km"), (r"\s*Mt\b", "mt"), (r"\s*kt\b", "kt"), (r"\s*t/h\b", "tph"), (r"\s*t\b(?!-)", "t"),
    (r"\s*(rakes?|rake-equivalents?)( a |/| per )?(day|d)\b", "rpd"), (r"\s*rakes?/yr|\s*rakes a year", "rpy"),
    (r"\s*h\b|\s*h/", "h"), (r"\s*(x|×)(?!\w)", "x"), (r"/h\b|\s*per (rake-)?hour", "rs_per_h"),
    (r"/bag|\s*per (50-kg )?bag", "rs_per_bag"), (r"\s*(lakh)", "lakh"), (r"\s*MW\b", "mw"),
    (r"\s*(ODs?|OD pairs|pairs|markets?|origins?|cells?|plants?|(goods )?sheds?|destinations?|firms?|groups?|codes?|"
     r"consignor codes|receipts|RRs|consignments|LPs|draws|checks|files|wagons|lines|players|coalitions|parameters|"
     r"materials|interventions|stress tests|factors|layers|months|years|steps|arcs|runs|claims|consignors|subsidiaries|"
     r"numbers|replications|rakes\b|slabs?|companies|trucks?|crossings|intervals|routes|seeds|days|sidings|pages|"
     r"rows|series|cases)\b", "count"),
]
SKIP_RANGE = re.compile(r"^(\s*(to|-|–|->|→|/|and|,|or|vs|\+/-|±)\s*(Rs\s*)?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?)+")
STRIP = [
    (r"`[^`]*`", " "), (r"\]\([^)]*\)", "]"), (r"https?://\S+", " "),
    (r"\b\d{1,2}[- ](Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[- ]\d{4}\b", " DATE "),
    (r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.? \d{4}\b", " DATE "),
    (r"\b\d{2}\.\d{2}\.\d{4}\b", " DATE "), (r"\b\d{1,2}:\d{2}\b", " TIME "),
    (r"\b\d+(\.\d+)?e-?\d+\b", " SCI "), (r"\b[0-9a-f]{7}\b", " SHA "),
]
STRUCT = [  # (regex on the text just before the token, label): structural numbers, not results
    (r"(section|sections|step|steps|Step|§|item|row|Layer|layer|version|versions|Corrigendum|No\.|Corr\.|"
     r"Fig|Figure|chapter|Table|round|PR|claims|run|runs|package|seed|seeds|E|L|C|K|Q|R|G|F|S|T|DV|v|p)\s*$",
     "structural (name or number of a section, step, run, rule or item)"),
    (r"^\s*$", "list number"),
]


def strip(text):
    for rx, rep in STRIP:
        text = re.sub(rx, rep, text)
    return text


def unit_of(after, before):
    after = SKIP_RANGE.sub("", after)
    for rx, u in UNIT_AFTER:
        if re.match(rx, after):
            if u == "rs_per_h" and not re.search(r"Rs\s*$", before):
                return "h_rate"
            return u
    if re.search(r"(Rs|₹)\s*$", before):
        return "rs"
    return "none"


def words(x):
    return {w for w in re.findall(r"[a-z]{3,}", x.lower().replace("_", " "))} - {"the", "and", "per", "json", "summary"}


def matches(tok, dec, unit, mult):
    """Facts that equal the token at its precision; unit-matched first."""
    t = Decimal(tok.replace(",", "") + (dec or ""))
    q = Decimal(1).scaleb(-len(dec) + 1) if dec else Decimal(1)
    mul = {"k": 1e3, "M": 1e6, "": 1}[mult]
    out = []
    for u, v, lab, kind in FACTS:
        ok_unit = (u == unit) or (u == "any" and unit in ("none", "count", "x", "rs")) or \
                  (unit == "none" and u in ("share", "bare", "x")) or (unit == "count" and u == "count")
        weak = not ok_unit and unit in ("none", "rs")         # unit not written next to the number: review
        if not ok_unit and not weak:
            continue
        v = v / mul
        dv = Decimal(repr(v))
        if any(dv.quantize(q, rounding=r) == t for r in (ROUND_HALF_UP, ROUND_HALF_EVEN)):
            out.append(("weak" if weak else kind, lab))
    order = {"curated": 0, "static": 1, "harvested": 2, "weak": 3}
    return sorted(out, key=lambda x: (order[x[0]], x[1]))


METHOD = "method or rule statement (true by construction: code, pre-registrations, docs/CODEBASE.md)"
COUNT_VERDICTS = [   # (doc, regex on the context, verdict): each occurrence read (P8 R2)
    ("*", r"(levers|fix) (pays|matter) most|matter most\?", "question wording"),
    ("*", r"every layer is checked|each writes its CSVs|every output, committed|every parameter as frozen|"
          r"single source of truth for every|each parameter's value|every hour and rupee|every file in detail|"
          r"each candidate factor|every length of the terminal day|ALL IDENTICAL|each leg|Each leg|every step, with|"
          r"each OD|each verdict|each firm \(or group\)|every optimal solution|each firm-market cell|each with its "
          r"supplement|each coalition|Every number is regenerated|Every decision rule|Every input carries|"
          r"Every test written|every claim \(versions|each firm loaded at each origin|Each of 39 parameters|"
          r"every finding with|every claim with|named next to each number|every number and count word|"
          r"each firm's own origins|each firm's / owner's|each firm: Rs|each corporate group|each owner Rs|"
          r"in every optimal|re-assigning each firm|Re-assigning each firm", METHOD),
    ("*", r"Single biggest factor", "layer5_S3_morris / S1 bounds: terminal hours has the largest swing (21.2 h)"),
    ("*", r"each hour from today", "layer5b_hours_sweep.csv: 16 -> 17 h saves 1.2 h"),
    ("*", r"all factors together", "layer5_S4_envelope.csv: all favourable / unfavourable ends"),
    ("*", r"all 10 materials|10 materials", "layer6_C2_levers.csv: 10 commodities"),
    ("*", r"all together\)|all 6 interventions", "layer7: 8 stress tests incl. 'all together'; 6 interventions, Kendall tau 1.0"),
    ("*", r"all 29 parameters", "rtsim.calibration REGISTRY: 29"),
    ("*", r"Nine interventions", "layer4_E12_interventions.csv: 10 rows minus the base row"),
    ("*", r"Ten supervisor figures", "results/prof/Fig1-Fig10: 10 files"),
    ("*", r"all 27 ER cement markets|all 427 cement ODs|three groups", "P2_summary: 427 ODs, 27 markets, 3 groups"),
    ("*", r"two-sided|all-India|two-point|Two-point|two-thirds of that", "name of a test or rake type; two-thirds = G/S 25.45 / 37.94 = 0.67"),
    ("*", r"seven inputs", "P3 ranges: d_km, small_share, H, detention_h, lam, k_line, k_rail (cement) = 7"),
    ("*", r"for most tonnes|recover most of it|blocks most of the saving", "claim wording / supplements: recovery 21.6 % with vs 49.3 % without"),
    ("*", r"charged rate of every rate-valid|every rate-valid cement", "P4B_summary tariff V-T1 = 1.0 (rate-valid tonnes)"),
    ("*", r"top five groups|five largest groups", "P6 players: top 5 groups + all others"),
    ("*", r"both stable", "P6_summary: Shapley in the core and EPM inside the core"),
    ("*", r"Step A: the case values|the case values in an input file", "P7 section 8; P7R moved the loco count and the check tolerance"),
    ("*", r"all 85 cement outputs", "P7 section 8 record (85 files byte-identical at step A)"),
    ("*", r"Across both commodities|in both commodities|of both cases|\(both cases\)|ran two cases", "cement and coal cases (results/part2, results/part2_coal_mtps14)"),
    ("*", r"every check passes|every generic check|all conditions met", "P7R section 6: coal checks all pass"),
    ("*", r"three declared fixes", "P7R section 1: R1-R3"),
    ("*", r"the two curves|no single break-even|the two ends|the two seeds", "definition (rail vs road curves; loading and receiving ends; run and declared seed)"),
    ("*", r"the four DVC and NTPC", "P7R_receivers.csv: 4 destinations (DGTP DSTP FSTP MTPS)"),
    ("*", r"four of the five common|from all five|all five common", "P5_f2_dkae_spgj_register.csv: 5 origins; SPGJ +7/+8 km from 4, -3 km from 1; dearer from all 5"),
    ("*", r"road at all", "wording ('do not compare with road at all')"),
    ("*", r"most of what is left|Most of what is left|most of the system-wide gap", "P4b: inter-firm share of the gap 89.6 % (cement), 82.7 % (coal)"),
    ("*", r"half of the low-volume|rule of half", "P6 rule wording (>= half); 'rule of half' is a method name"),
    ("*", r"Limits across the results", "heading"),
    ("*", r"every test written down", METHOD),
    ("*", r"Two cases, same code", "cement and coal cases"),
    ("*", r"two that P7 found still in the code", "P7 section 10: G-2 (check constant) and G-3 (loco count)"),
]
SMALL_VERDICTS = [   # (doc, regex on the context, verdict) for integers <= 12 written without a unit
    ("README.md", r"^\| ?\d+ ?\| [A-Z]", "row number of the findings table"),
    ("README.md", r"all 10 materials", "layer6_C2_levers.csv: 10 commodities; 24/7 + digital release cut 3.65-6.09 h -> 4 to 6"),
    ("README.md", r"≈ 0 cost to the mean", "layer3_E10_fairness.csv: mean wait 44.222 -> 44.367 h (inside the CI)"),
    ("README.md", r"8 omitted-factor stress", "layer7_O2_rank_stability.csv: 9 rows minus the base row"),
    ("README.md", r"errors ×2", "scenario name (doubled error rates), an input"),
    ("README.md", r"all 6 interventions", "layer7_O1_sufficiency.csv: 6 interventions"),
    ("README.md", r"29 parameters \(18 cited, 1 derived, 10 assumed\)", "rtsim.calibration REGISTRY: 18 CITED, 1 DERIVED, 10 ASSUMED"),
    ("README.md", r"^\|\s+\| (0|0/3|1|2|3) \|", "layer number of the module (rtsim table)"),
    ("README.md", r"\(5 files\)|18 \+ 13 \+ 12 \+ 14 \+ 13", "rtsim/verify*.py: 5 suites, 18 + 13 + 12 + 14 + 13 = 70 checks"),
    ("README.md", r"Fig\. 7|Layers 5–9|Layers 0–4|Layers 5–6", "figure or layer number"),
    ("README.md", r"10 materials from field data", "layer6: 10 commodities"),
    ("README.md", r"for layer P\d", "results/part2/verify_part2.log (cement, P7R run): 28, 24, 7, 9, 14, 7, 11, 8, 1 = 109"),
    ("README.md", r"2 x 2,000 Latin-hypercube", "P3: inner and full designs, 2,000 draws each (docs/P3_DESIGN.md)"),
    ("docs/PROCEDURE.md", r"steps (1-6|7), 8 and 9|Steps 1-8", "step numbers of this document"),
    ("docs/PROCEDURE.md", r"\(1 \+ other-charges ratio\)|\(2 x yearly demand\)", "formula constant"),
    ("docs/PROCEDURE.md", r"2 shunting locos ASSUMED", "inputs/coal_mtps14.json p5.shunting_locos = 2"),
    ("docs/CLAIM_LEDGER.md", r"P5 10/10 \+ 1 skipped", "results/part2_coal_mtps14/verify_part2.log"),
    ("docs/CLAIM_LEDGER.md", r"above 1 because some markets lose", "P4_markets.csv: markets with negative saving make the top-5 share 2.45"),
    ("docs/CLAIM_LEDGER.md", r"9 of 14 destinations validated", "results/part2_coal_mtps14/P5_summary.json validation: 9 within of 14"),
]


def verdict(r):
    for doc, rx, v in COUNT_VERDICTS:
        if (doc == "*" or doc == r.doc) and re.search(rx, r.context):
            return v
    return "TO CHECK"


COUNT_WORDS = re.compile(r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|all|every|each|most|half|"
                         r"majority|both|two-thirds|none|single)\b", re.I)


def audit():
    rows, cw = [], []
    for doc in DOCS:
        text = open(os.path.join(ROOT, doc)).read()
        # scan paragraph by paragraph (a unit can sit on the next line); report the line of each token
        lines = text.split("\n")
        paras, cur, start = [], [], 1
        for i, line in enumerate(lines, 1):
            if line.strip() == "" or line.lstrip().startswith(("|", "#", "- ", "* ", "1.", "2.", "3.", "4.", "5.",
                                                                   "6.", "7.", "8.", "9.")):
                if cur:
                    paras.append((start, cur))
                cur, start = ([line], i) if line.strip() else ([], i + 1)
            else:
                if not cur:
                    start = i
                cur.append(line)
        if cur:
            paras.append((start, cur))
        for start, block in paras:
            joined = " ".join(x.strip() for x in block)
            offs, o = [], 0
            for k, x in enumerate(block):
                offs.append(o)
                o += len(x.strip()) + 1
            ln, line = start, joined
            s = strip(line)
            for m in NUM.finditer(s):
                tok, dec, mult = m.group(1), m.group(2), m.group(3)
                before, after = s[:m.start()], s[m.end():]
                val = float(tok.replace(",", "") + (dec or ""))
                struct = next((lab for rx, lab in STRUCT if re.search(rx, before[-14:])), None)
                if struct == "list number" and not re.match(r"[.)]\s", after):
                    struct = None
                unit = unit_of(after, before)
                if struct is None and unit == "none" and not dec and 1990 <= val <= 2035:
                    struct = "year"
                small = not dec and not mult and val <= 12 and unit in ("none", "count", "x") and struct is None
                if small:
                    struct = "SMALL"                      # small integers are reviewed by hand (SMALL_VERDICTS)
                hit = [] if struct else matches(tok, dec, unit, mult)
                if hit:                                   # best = kind first, then words shared with the context
                    ctx = words(s[max(0, m.start() - 80):m.end() + 40])
                    order = {"curated": 0, "static": 1, "harvested": 2, "weak": 3}
                    hit = sorted(hit, key=lambda h: (order[h[0]], -len(words(h[1]) & ctx)))
                rows.append(dict(doc=doc, line=ln, token=m.group(0), unit=unit, struct=struct,
                                 match=hit[0] if hit else None, n_match=len(hit),
                                 context=s[max(0, m.start() - 50):m.end() + 30].strip()))
            for m in COUNT_WORDS.finditer(line):
                cw.append(dict(doc=doc, line=ln, word=m.group(0),
                               context=line[max(0, m.start() - 60):m.end() + 60].strip()))
    return pd.DataFrame(rows), pd.DataFrame(cw)


def report(t, cw):
    os.makedirs(os.path.join(R1, "p8"), exist_ok=True)
    kind = t.match.map(lambda m: m[0] if isinstance(m, tuple) else None)
    lines = ["# P8 audit of numbers and count words (generated by tools/audit_part2_docs.py; do not edit)", "",
             f"Documents: {', '.join(DOCS)}. Facts in the registry: {len(FACTS)}.", "",
             "| Result | Tokens |", "|---|---|",
             f"| structural (section, step, year, list number) | {t.struct.notna().sum()} |"]
    for k_ in ("curated", "static", "harvested", "weak"):
        lines.append(f"| matched: {k_} | {(kind == k_).sum()} |")
    lines += [f"| **unexplained** | **{(t.struct.isna() & t.match.isna()).sum()}** |", "",
              "Weak = the unit is not written next to the number; each was reviewed by hand (P8 section 6).", "",
              "## Every number token", "", "| Doc | Para line | Token | Unit | Explained by |", "|---|---|---|---|---|"]
    for r in t.itertuples():
        why = r.struct if isinstance(r.struct, str) else (f"{r.match[0]}: {r.match[1]}" if isinstance(r.match, tuple) else "**UNEXPLAINED**")
        lines.append(f"| {r.doc} | {r.line} | {r.token} | {r.unit} | {why.replace('|', '/')} |")
    lines += ["", "## Count words", "", "| Doc | Line | Word | Context | Verdict |", "|---|---|---|---|---|"]
    for r in cw.itertuples():
        ctx = r.context.replace("|", "/")
        lines.append(f"| {r.doc} | {r.line} | {r.word} | {ctx} | {r.verdict} |")
    open(os.path.join(R1, "p8", "AUDIT.md"), "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    t, cw = audit()
    for i, r in t[t.struct == "SMALL"].iterrows():
        v = next((v for doc, rx, v in SMALL_VERDICTS if (doc == "*" or doc == r.doc) and re.search(rx, r.context)), None)
        t.at[i, "struct"] = ("small integer: " + v) if v else "SMALL TO CHECK"
    small_todo = t[t.struct == "SMALL TO CHECK"]
    bad = t[t.struct.isna() & t.match.isna()]
    print(f"tokens {len(t)}; structural {t.struct.notna().sum()}; matched {t.match.notna().sum()}; "
          f"unexplained {len(bad)}")
    for r in bad.itertuples():
        print(f"  {r.doc}:{r.line} [{r.unit}] {r.token} | {r.context}")
    cw["verdict"] = [verdict(r) for r in cw.itertuples()]
    report(t, cw)
    todo = cw[cw.verdict.str.startswith("TO CHECK")]
    print(f"count words {len(cw)}; to check {len(todo)}; small integers to check {len(small_todo)}")
    if "--list" in sys.argv:
        for r in small_todo.itertuples():
            print(f"  SMALL {r.doc}:{r.line} {r.token} | {r.context}")
        for r in todo.itertuples():
            print(f"  WORD {r.doc}:{r.line} {r.word} | {r.context}")
    sys.exit(1 if len(bad) or len(todo) or len(small_todo) else 0)
