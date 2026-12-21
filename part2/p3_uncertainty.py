"""
part2/p3_uncertainty.py  -  Part II layer P3: uncertainty over input ranges, by reporting group.

Design declared before the first run: docs/P3_DESIGN.md (commit 9d4e749) and claim ledger v11. One run; nothing is
tuned afterwards. The cost model is the P2 base (P1 v9; P1 tuning is closed by the stop rule). P3 only moves the
inputs over declared ranges and asks which results survive.

Inputs that vary (independent, uniform; Latin hypercube, 2,000 draws per range, seed 20261219):
  d          last mile, km                         10 - 30        E29 (Ranit)
  s          small-truck share of city tonnes      0.6 - 1.0      ASSUMED from E29 (v9 bounds)
  H          goods-shed / depot transfer, Rs/t     159.5 - 190    CITED, CWC RWC tariff, East RWCs
  det_h      unloading detention, h  -> W_b        14.57 - 18.67  CITED E23 + RULE (graded demurrage, 9 h free)
  lam        long-haul mix, 0 = National, 1 = East 0 - 1          CITED E19 / E24; the mix is ASSUMED
  k_line     road / straight line (located ODs     OSRM p10 - p90 (tonne-weighted, P1 v8)
             without OSRM)
  k_rail     road / rail km (unlocated ODs; the    OSRM p10 - p90 (tonne-weighted, P1 v8)
             break-even curve)
Two ranges: "inner" = the middle half of each full range ("P25-P75"); "full" = min-max.
Fixed: rail freight F (REGISTER), OSRM road km, W_a (RTSIM), T1 = 0, market types, the fleet-average long haul.

Measures per draw and group: C1 share (tonnes with ends >= F), rail-cheaper share, near-parity share (|rail - road| <=
15 % of road), tonne-weighted rail - road, Kendall tau-b of the group's market ranking against P2; break-even leads
(non-metro direct, Kolkata via depot) on the 20-1700 km grid with F = a + b x lead and road km = k_rail x lead.
Per OD: share of draws rail cheaper, share with ends >= F, interval min / max of rail - road.
Decision rules for C1 and C2: docs/P3_DESIGN.md (applied in decide_c1 / decide_c2 below, nothing else).

    python part2/p3_uncertainty.py        (needs the P1 and P2 outputs; ~10 s)

Outputs (results/part2/): P3_draws.csv, P3_groups.csv, P3_markets.csv, P3_od_robustness.csv, P3_c2_seed_check.csv,
P3_summary.json. C2 uses the Monte Carlo 95 % interval rule and both seeds (Ayan, 21-Dec-2026; docs/P3_DESIGN.md).
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import kendalltau, qmc, spearmanr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import part2.p1_jbct_ced as P1  # noqa: E402
from part2.cost import EAST, NATIONAL, UNLOAD_DETENTION_H, UNLOAD_FREE_H, unload_demurrage_per_t  # noqa: E402

OUT = os.path.join(ROOT, "results", "part2")
SEED, N_DRAWS = 20261219, 2000
PARITY_BAND = 0.15                      # same reading aid as P2 (E13 lower bound)
ROBUST = 0.80                           # an OD result is robust if it holds in >= 80 % of draws
GROUPS = P1.GROUPS
LEAD_GRID = np.arange(20, 1701, 1.0)    # same grid as the P1 break-even table
INPUTS = ("d_km", "small_share", "H", "detention_h", "lam", "k_line", "k_rail")


def full_ranges(S1):
    """Full (min-max) range of each varied input; sources in docs/P3_DESIGN.md."""
    hl, osr = S1["handling_levels"], S1["osrm"]["circuity"]
    return {
        "d_km": (10.0, 30.0),
        "small_share": (0.6, 1.0),
        "H": (hl["low"], hl["high"]),
        "detention_h": (UNLOAD_DETENTION_H["low"].value, UNLOAD_DETENTION_H["high"].value),
        "lam": (0.0, 1.0),
        "k_line": (osr["road_over_straight"]["tonne_weighted_quantiles"]["0.1"],
                   osr["road_over_straight"]["tonne_weighted_quantiles"]["0.9"]),
        "k_rail": (osr["road_over_rail"]["tonne_weighted_quantiles"]["0.1"],
                   osr["road_over_rail"]["tonne_weighted_quantiles"]["0.9"]),
    }


def inner_ranges(full):
    """Middle half of each full range."""
    return {k: (lo + 0.25 * (hi - lo), lo + 0.75 * (hi - lo)) for k, (lo, hi) in full.items()}


def design(ranges, seed):
    """Latin hypercube of N_DRAWS points, scaled to the ranges (columns in INPUTS order)."""
    u = qmc.LatinHypercube(d=len(INPUTS), seed=seed).random(N_DRAWS)
    lo = np.array([ranges[k][0] for k in INPUTS])
    hi = np.array([ranges[k][1] for k in INPUTS])
    return pd.DataFrame(qmc.scale(u, lo, hi), columns=INPUTS)


def road_km(od, k_line, k_rail):
    """Road km per OD: OSRM where measured, else straight line x k_line if located, else rail km x k_rail."""
    return np.select([od.road_basis.eq("OSRM"), od.road_basis.str.startswith("straight")],
                     [od.osrm_km, od.gc_km * k_line], od.km_median * k_rail)


def evaluate(p, od, W_a, t_per_wagon):
    """Rail and road cost per OD for one input point p (dict with INPUTS); returns rail, road, ends, W_b."""
    W_b = unload_demurrage_per_t(p["detention_h"], UNLOAD_FREE_H.value, t_per_wagon)
    x = road_km(od, p["k_line"], p["k_rail"])
    mE = P1.Model(W_a + W_b, p["H"], schedule=EAST, d=p["d_km"], small_share=p["small_share"])
    mN = mE.with_(schedule=NATIONAL)
    rail, road_e = mE.costs(od.rs_per_t.values, x, od.market_type.values)
    _, road_n = mN.costs(od.rs_per_t.values, x, od.market_type.values)
    road = p["lam"] * road_e + (1.0 - p["lam"]) * road_n      # depot and city parts are equal in both; only the
    ends = W_a + p["H"] + W_b + mE.city(True)                  # long haul is mixed
    return rail, road, ends, W_b


def break_even(p, fit, W_a, t_per_wagon):
    """Last crossing beyond which rail stays cheaper (non-metro direct; Kolkata via depot), or NaN if road is
    cheaper at 1,700 km. Same interpolation as part2.cost.crossings."""
    W_b = unload_demurrage_per_t(p["detention_h"], UNLOAD_FREE_H.value, t_per_wagon)
    F = fit["a"] + fit["b"] * LEAD_GRID
    out = {}
    for typ, key in (("non-metro", "be_nonmetro_km"), ("metro", "be_kolkata_km")):
        mt = np.array([typ] * len(LEAD_GRID))
        mE = P1.Model(W_a + W_b, p["H"], schedule=EAST, d=p["d_km"], small_share=p["small_share"])
        rail, re_ = mE.costs(F, LEAD_GRID * p["k_rail"], mt)
        _, rn = mE.with_(schedule=NATIONAL).costs(F, LEAD_GRID * p["k_rail"], mt)
        diff = rail - (p["lam"] * re_ + (1 - p["lam"]) * rn)
        pos = diff > 0
        if pos[-1]:
            out[key] = np.nan
            continue
        ch = np.nonzero(pos[1:] != pos[:-1])[0]
        if len(ch) == 0:
            out[key] = float(LEAD_GRID[0])                       # rail cheaper over the whole grid
            continue
        i = ch[-1] + 1
        a, b = diff[i - 1], diff[i]
        out[key] = float(LEAD_GRID[i - 1] + (LEAD_GRID[i] - LEAD_GRID[i - 1]) * a / (a - b))
    return out


def tw(x, w):
    return float(np.average(x, weights=w))


def decide_c1(robust_share, inner_p5, inner_p95):
    """Rule declared in docs/P3_DESIGN.md (C1)."""
    flips = inner_p5 <= 0.5 <= inner_p95
    if robust_share["inner"] < 0.40:
        return "DROPPED", flips
    if robust_share["inner"] >= 0.50 and robust_share["full"] >= 0.50 and not flips:
        return "SUPPORTED", flips
    return "WEAKENED", flips


def c2_shares(be_full):
    """Shares of draws by non-metro break-even band, each with its Monte Carlo 95 % interval
    (binomial approximation p +/- 1.96 sqrt(p (1 - p) / n))."""
    be = np.asarray(be_full, float)
    n = len(be)
    out = {}
    for k, m in (("below_200", be < 200), ("in_250_700", (be >= 250) & (be <= 700)),
                 ("above_1000_or_none", np.isnan(be) | (be > 1000))):
        p = float(m.mean())
        se = float(np.sqrt(p * (1 - p) / n))
        out[k] = dict(share=p, se=se, ci95=[p - 1.96 * se, p + 1.96 * se])
    out["n_draws"], out["median_km"] = n, float(np.nanmedian(be))
    return out


def decide_c2_point(sh, most_tonnes_below_700):
    """Rule declared in docs/P3_DESIGN.md (C2), on the point estimates only (as first run, 19-Dec-2026)."""
    if sh["below_200"]["share"] > 0.5:
        return "DROPPED (rail wins almost everywhere)"
    if sh["above_1000_or_none"]["share"] > 0.5:
        return "DROPPED (road wins almost everywhere)"
    if sh["in_250_700"]["share"] > 0.5 and most_tonnes_below_700:
        return "SUPPORTED"
    return "WEAKENED"


def decide_c2(sh, most_tonnes_below_700):
    """Declared C2 rule with Ayan's correction of 21-Dec-2026: a 50 % line counts as crossed only if the whole Monte
    Carlo 95 % interval of the share lies beyond it; if the interval of a deciding share contains 50 %, the claim is
    BORDERLINE/UNDECIDED. No draws are added to settle it."""
    lo = {k: sh[k]["ci95"][0] for k in ("below_200", "in_250_700", "above_1000_or_none")}
    hi = {k: sh[k]["ci95"][1] for k in ("below_200", "in_250_700", "above_1000_or_none")}
    if lo["below_200"] > 0.5:
        return "DROPPED (rail wins almost everywhere)"
    if lo["above_1000_or_none"] > 0.5:
        return "DROPPED (road wins almost everywhere)"
    if lo["in_250_700"] > 0.5 and most_tonnes_below_700:
        return "SUPPORTED"
    if any(lo[k] <= 0.5 <= hi[k] for k in lo):
        return "BORDERLINE/UNDECIDED"
    return "WEAKENED"


def wq(x, w, q):
    """Tonne-weighted quantile (lower value at the cumulative-weight step)."""
    i = np.argsort(x)
    c = np.cumsum(w[i]) / w.sum()
    return float(np.asarray(x)[i][np.searchsorted(c, q)])


def odr_c1(odr, rng):
    return odr[f"c1_share_draws_{rng}"].values


def label_tau(median_tau):
    return "stable" if median_tau >= 0.7 else "moderate" if median_tau >= 0.5 else "unstable"


def main():
    S1 = json.load(open(os.path.join(OUT, "P1_summary.json")))
    S2 = json.load(open(os.path.join(OUT, "P2_summary.json")))
    od = pd.read_csv(os.path.join(OUT, "P1_v1_road_km.csv"))
    p2 = pd.read_csv(os.path.join(OUT, "P2_od_costs.csv"))
    od = od.merge(p2[["frm", "to", "group", "status", "market", "C_rail", "C_road"]], on=["frm", "to"],
                  how="left", validate="one_to_one")
    mk2 = pd.read_csv(os.path.join(OUT, "P2_markets.csv"))
    W_a, tpw, fit = S1["W_a"], S1["register"]["t_per_wagon"], S1["fit"]
    T, w = od.tonnes.sum(), od.tonnes.values
    F = od.rs_per_t.values

    full = full_ranges(S1)
    base = dict(d_km=P1.D_BASE, small_share=0.8, H=S1["handling_levels"]["base"],
                detention_h=UNLOAD_DETENTION_H["mid"].value, lam=1.0,
                k_line=S1["road_over_straight"], k_rail=S1["road_over_rail"])

    # ---------------------------------------------------------------- base reproduces P2
    rail0, road0, ends0, _ = evaluate(base, od, W_a, tpw)
    base_err = float(max(np.abs(rail0 - od.C_rail).max(), np.abs(road0 - od.C_road).max()))
    # P2 reads W_b rounded to 3 dp from P1_summary.json (17.536); P3 computes it from the detention hours (17.5372),
    # so the base differs from P2 by about 0.001 Rs/t on the rail side; tolerance 0.005 Rs/t
    assert base_err < 0.005, f"base point does not reproduce P2 (max error {base_err})"
    rmr0 = rail0 - road0
    be0 = break_even(base, fit, W_a, tpw)

    # ---------------------------------------------------------------- group and market index
    gmask = {g: (od.group == g).values for g in GROUPS}
    gmask["all"] = np.ones(len(od), bool)
    mk_rows = mk2[["group", "to", "market", "rank_in_group", "status", "tonnes_mt"]].copy()
    Wm = np.zeros((len(mk_rows), len(od)))
    for i, r in enumerate(mk_rows.itertuples()):
        sel = ((od.group == r.group) & (od.to == r.to)).values
        Wm[i, sel] = w[sel] / w[sel].sum()
    base_mk = Wm @ rmr0
    assert np.allclose(base_mk, mk2.rail_minus_road_tw.values, atol=0.005), "market base does not match P2"

    # ---------------------------------------------------------------- draws
    rows, per_od = [], {}
    for rng_name, ranges, seed in (("inner", inner_ranges(full), SEED), ("full", full, SEED + 1)):
        X = design(ranges, seed)
        RMR = np.empty((N_DRAWS, len(od)))
        ENDS = np.empty(N_DRAWS)
        ROAD = np.empty((N_DRAWS, len(od)))
        for k, p in enumerate(X.to_dict("records")):
            rail, road, ends, W_b = evaluate(p, od, W_a, tpw)
            RMR[k], ROAD[k], ENDS[k] = rail - road, road, ends
            be = break_even(p, fit, W_a, tpw)
            M = Wm @ RMR[k]
            for g, m in gmask.items():
                ww = w[m]
                c1 = ENDS[k] >= F[m]
                row = dict(range=rng_name, draw=k + 1, **{c: p[c] for c in INPUTS}, W_b=W_b, ends=ends, group=g,
                           c1_share=float(ww[c1].sum() / ww.sum()),
                           rail_cheaper_share=float(ww[RMR[k][m] < 0].sum() / ww.sum()),
                           near_parity_share=float(ww[np.abs(RMR[k][m]) <= PARITY_BAND * road[m]].sum() / ww.sum()),
                           rail_minus_road_tw=tw(RMR[k][m], ww), **be)
                if g in GROUPS:
                    sel = (mk_rows.group == g).values
                    if sel.sum() >= 3:
                        row["kendall_tau"] = float(kendalltau(base_mk[sel], M[sel]).statistic)
                    row["base_order_kept"] = bool(np.array_equal(np.argsort(base_mk[sel], kind="stable"),
                                                                 np.argsort(M[sel], kind="stable")))
                rows.append(row)
        per_od[rng_name] = dict(RMR=RMR, ENDS=ENDS, MK=RMR @ Wm.T)
    draws = pd.DataFrame(rows)

    # ---------------------------------------------------------------- per OD
    odr = od[["frm", "to", "market", "group", "status", "market_type", "km_median", "road_km", "road_basis",
              "tonnes", "rs_per_t"]].copy()
    odr["rail_minus_road_base"] = rmr0
    odr["rail_cheaper_base"] = rmr0 < 0
    for r in ("inner", "full"):
        R, E = per_od[r]["RMR"], per_od[r]["ENDS"]
        odr[f"rail_cheaper_share_{r}"] = (R < 0).mean(axis=0)
        odr[f"base_verdict_share_{r}"] = ((R < 0) == (rmr0 < 0)).mean(axis=0)
        odr[f"c1_share_draws_{r}"] = (E[:, None] >= F[None, :]).mean(axis=0)
        odr[f"rmr_min_{r}"], odr[f"rmr_max_{r}"] = R.min(axis=0), R.max(axis=0)
    odr["verdict_robust_full"] = odr.base_verdict_share_full >= ROBUST
    odr["interval_crosses_zero_full"] = (odr.rmr_min_full < 0) & (odr.rmr_max_full > 0)

    # ---------------------------------------------------------------- groups
    MEAS = ("c1_share", "rail_cheaper_share", "near_parity_share", "rail_minus_road_tw")
    grows = []
    robust_c1 = {}
    for r in ("inner", "full"):
        dr = draws[draws.range == r]
        for g in GROUPS + ("all",):
            m, q = gmask[g], dr[dr.group == g]
            ww = w[m]
            d = dict(range=r, group=g, status="mixed" if g == "all" else od.status[m].iloc[0], ods=int(m.sum()),
                     tonnes_mt=ww.sum() / 1e6)
            for c in MEAS:
                v0 = (float(ww[ends0 >= F[m]].sum() / ww.sum()) if c == "c1_share" else
                      float(ww[rmr0[m] < 0].sum() / ww.sum()) if c == "rail_cheaper_share" else
                      float(ww[np.abs(rmr0[m]) <= PARITY_BAND * road0[m]].sum() / ww.sum())
                      if c == "near_parity_share" else tw(rmr0[m], ww))
                d.update({f"{c}_base": v0, f"{c}_p5": q[c].quantile(0.05), f"{c}_p50": q[c].median(),
                          f"{c}_p95": q[c].quantile(0.95)})
            d["robust_c1_share"] = float(ww[(odr[f"c1_share_draws_{r}"].values[m] >= ROBUST)].sum() / ww.sum())
            d["verdict_robust_share"] = float(ww[(odr[f"base_verdict_share_{r}"].values[m] >= ROBUST)].sum()
                                              / ww.sum())
            R = per_od[r]["RMR"][:, m]
            d["interval_crosses_zero_share"] = float(ww[(R.min(axis=0) < 0) & (R.max(axis=0) > 0)].sum() / ww.sum())
            if g in GROUPS:
                d["markets"] = int((mk_rows.group == g).sum())
                d["kendall_tau_p50"] = q.kendall_tau.median() if "kendall_tau" in q and q.kendall_tau.notna().any() \
                    else np.nan
                d["kendall_tau_p5"] = q.kendall_tau.quantile(0.05) if q.kendall_tau.notna().any() else np.nan
                d["tau_ge_0_7_share"] = float((q.kendall_tau >= 0.7).mean()) if q.kendall_tau.notna().any() \
                    else np.nan
                d["base_order_kept_share"] = float(q.base_order_kept.mean())
                d["ranking"] = (label_tau(d["kendall_tau_p50"]) if q.kendall_tau.notna().any() else
                                "n/a (2 markets): base order kept in "
                                f"{d['base_order_kept_share']:.0%} of draws")
            be_col = "be_kolkata_km" if g == GROUPS[0] else "be_nonmetro_km"
            if g != "all":
                bq = q[be_col]
                d.update(break_even_base_km=be0[be_col], break_even_p5_km=bq.quantile(0.05),
                         break_even_p50_km=bq.median(), break_even_p95_km=bq.quantile(0.95),
                         break_even_none_share=float(bq.isna().mean()))
            grows.append(d)
        robust_c1[r] = [x for x in grows if x["range"] == r and x["group"] == "all"][0]["robust_c1_share"]
    groups = pd.DataFrame(grows)

    # ---------------------------------------------------------------- markets (full and inner)
    mrows = []
    for i, r0 in enumerate(mk_rows.itertuples()):
        d = dict(group=r0.group, status=r0.status, to=r0.to, market=r0.market, tonnes_mt=r0.tonnes_mt,
                 rank_base=r0.rank_in_group, rail_minus_road_tw_base=base_mk[i])
        sel = (mk_rows.group == r0.group).values
        for r in ("inner", "full"):
            MK = per_od[r]["MK"]
            ranks = (MK[:, sel].argsort(axis=1).argsort(axis=1) + 1)[:, np.nonzero(sel)[0].tolist().index(i)]
            d.update({f"rank_p50_{r}": float(np.median(ranks)), f"rank_min_{r}": int(ranks.min()),
                      f"rank_max_{r}": int(ranks.max()), f"rail_cheaper_share_{r}": float((MK[:, i] < 0).mean()),
                      f"rmr_tw_min_{r}": float(MK[:, i].min()), f"rmr_tw_max_{r}": float(MK[:, i].max())})
        mrows.append(d)
    markets = pd.DataFrame(mrows)

    # ---------------------------------------------------------------- decisions
    allf = groups[(groups.range == "inner") & (groups.group == "all")].iloc[0]
    c1_label, c1_flips = decide_c1(robust_c1, allf.c1_share_p5, allf.c1_share_p95)
    below700 = float(w[od.km_median.values < 700].sum() / T)
    # C2 under both seeds (Ayan, 21-Dec-2026): the full range was run with seed + 1 (a choice made after the
    # declaration); the declared seed is run here for the full range too, for the break-even only
    Xalt = design(full, SEED)
    alt = pd.DataFrame([dict(draw=k + 1, **p, **break_even(p, fit, W_a, tpw)) for k, p in
                        enumerate(Xalt.to_dict("records"))])
    c2_by_seed = {}
    for seed, be_ in ((SEED + 1, draws[(draws.range == "full") & (draws.group == "all")].be_nonmetro_km),
                      (SEED, alt.be_nonmetro_km)):
        sh = c2_shares(be_)
        c2_by_seed[str(seed)] = dict(sh, decision=decide_c2(sh, below700 > 0.5),
                                     decision_point_rule=decide_c2_point(sh, below700 > 0.5))
    labels = {v["decision"] for v in c2_by_seed.values()}
    c2_label = labels.pop() if len(labels) == 1 else "BORDERLINE/UNDECIDED"
    c2_shares_main = c2_by_seed[str(SEED + 1)]
    # C1 in plain terms: ends against the rail freight
    fdr_all = draws[(draws.range == "full") & (draws.group == "all")]
    f_tw = float(np.average(F, weights=w))
    se80 = float(np.sqrt(0.8 * 0.2 / N_DRAWS))
    c1_plain = dict(
        statement="C1 dropped: with a 10-30 km last mile the two ends cost less than the rail freight for most "
                  "tonnes, so rail freight, not the ends, dominates the rail door-to-door cost",
        ends_rs_t_base=round(float(ends0), 2),
        ends_rs_t_full_p5_p50_p95=[round(float(fdr_all.ends.quantile(q)), 2) for q in (0.05, 0.5, 0.95)],
        rail_freight_rs_t_tonne_weighted=round(f_tw, 2),
        rail_freight_rs_t_tonne_weighted_p25_p50_p75=[round(wq(F, w, q), 2) for q in (0.25, 0.5, 0.75)],
        tonnes_freight_above_ends_full_p5_p50_p95=[round(1 - float(fdr_all.c1_share.quantile(q)), 4)
                                                   for q in (0.95, 0.5, 0.05)],
        mc_check=dict(note="robust-C1 share with the 80 % line moved by +/- 1.96 binomial standard errors "
                           f"(+/- {1.96 * se80:.4f}) for each range",
                      inner=[round(float(w[odr_c1(odr, 'inner') >= 0.8 + 1.96 * se80].sum() / T), 4),
                             round(float(w[odr_c1(odr, 'inner') >= 0.8 - 1.96 * se80].sum() / T), 4)],
                      full=[round(float(w[odr_c1(odr, 'full') >= 0.8 + 1.96 * se80].sum() / T), 4),
                            round(float(w[odr_c1(odr, 'full') >= 0.8 - 1.96 * se80].sum() / T), 4)]))
    # ---------------------------------------------------------------- drivers (added after the run: descriptive only)
    fdr = draws[draws.range == "full"]
    drivers = {}
    for g, col in (("all", "be_nonmetro_km"), ("all", "c1_share"), (GROUPS[1], "rail_cheaper_share"),
                   (GROUPS[2], "rail_cheaper_share"), (GROUPS[1], "kendall_tau"), (GROUPS[2], "kendall_tau")):
        q = fdr[fdr.group == g].dropna(subset=[col])
        drivers[f"{g}: {col}"] = {i: round(float(spearmanr(q[i], q[col]).statistic), 3) for i in INPUTS}
    S = dict(
        layer="P3", design="docs/P3_DESIGN.md (declared before running; claim ledger v11)",
        model="P2 base = P1 v9 base (P1 tuning closed); inputs moved over declared ranges",
        sampling=dict(method="Latin hypercube (scipy.stats.qmc)", draws_per_range=N_DRAWS,
                      seeds=dict(inner=SEED, full=SEED + 1)),
        ranges=dict(full={k: [round(v[0], 4), round(v[1], 4)] for k, v in full.items()},
                    inner={k: [round(v[0], 4), round(v[1], 4)] for k, v in inner_ranges(full).items()},
                    base={k: round(float(v), 4) for k, v in base.items()}),
        base_reproduces_p2=dict(max_abs_error_rs_t=base_err, break_even_base=be0),
        c1=dict(decision=c1_label, plain=c1_plain, robust_c1_share=robust_c1, flips_inner=bool(c1_flips),
                inner_c1_share_p5_p95=[round(allf.c1_share_p5, 4), round(allf.c1_share_p95, 4)],
                rule="SUPPORTED if robust-C1 share >= 0.50 in both ranges and no flip; DROPPED if < 0.40 in the inner "
                     "range; else WEAKENED (robust: ends >= F in >= 80 % of draws)",
                by_group={g: {r: round(float(groups[(groups.range == r) & (groups.group == g)].robust_c1_share.iloc[0]),
                                       4) for r in ("inner", "full")} for g in GROUPS}),
        c2=dict(decision=c2_label,
                nonmetro_break_even_full={k: (v["share"] if isinstance(v, dict) else v)
                                          for k, v in c2_shares_main.items() if k in
                                          ("below_200", "in_250_700", "above_1000_or_none")},
                by_seed=c2_by_seed, tonnes_below_700_km=round(below700, 4),
                rule_declared="DROPPED if break-even < 200 km (or > 1,000 km / none) in > 50 % of full-range draws; "
                              "SUPPORTED if 250-700 km in > 50 % and most tonnes below 700 km; else WEAKENED",
                correction_21_dec_2026="Ayan: a 50 % line is crossed only if the whole Monte Carlo 95 % interval "
                                       "(binomial, p +/- 1.96 sqrt(p(1-p)/n), n = 2,000) lies beyond it; an interval "
                                       "containing 50 % gives BORDERLINE/UNDECIDED; reported under both seeds "
                                       "(declared 20261219 and the post-run 20261220); if the seeds disagree the "
                                       "decision is BORDERLINE/UNDECIDED; no draws are added",
                reading="the break-even median sits at the lower edge of the 250-700 km band; report C2 as "
                        "borderline, not as supported"),
        groups={g: {r: dict(status=x.status,
                            rail_cheaper_share_p5_p50_p95=[round(x.rail_cheaper_share_p5, 3),
                                                           round(x.rail_cheaper_share_p50, 3),
                                                           round(x.rail_cheaper_share_p95, 3)],
                            near_parity_share_p50=round(x.near_parity_share_p50, 3),
                            verdict_robust_share=round(x.verdict_robust_share, 3),
                            interval_crosses_zero_share=round(x.interval_crosses_zero_share, 3),
                            ranking=x.ranking if g != "all" else None)
                    for r in ("inner", "full")
                    for x in [groups[(groups.range == r) & (groups.group == g)].iloc[0]]}
                for g in GROUPS + ("all",)},
        drivers_spearman_full=dict(
            note="added after the run, not declared in docs/P3_DESIGN.md: Spearman rank correlation of each input with "
                 "a measure over the full-range draws; descriptive only, no decision uses it",
            rho=drivers),
        p2_status=dict(rule="status per group is P2's: groups whose P1 v9 V1 fails stay 'direction only'",
                       statuses={g: S2["groups"][g]["status"] for g in GROUPS}),
    )
    draws.round(6).to_csv(os.path.join(OUT, "P3_draws.csv"), index=False)
    alt.round(6).to_csv(os.path.join(OUT, "P3_c2_seed_check.csv"), index=False)
    groups.round(6).to_csv(os.path.join(OUT, "P3_groups.csv"), index=False)
    markets.round(6).to_csv(os.path.join(OUT, "P3_markets.csv"), index=False)
    odr.sort_values(["to", "frm"]).round(6).to_csv(os.path.join(OUT, "P3_od_robustness.csv"), index=False)
    json.dump(S, open(os.path.join(OUT, "P3_summary.json"), "w"), indent=1, default=float)

    print(f"P3: {len(od)} ODs, {N_DRAWS} draws x 2 ranges; base reproduces P2 (max error {base_err:.2e} Rs/t)")
    print(f"C1: {c1_label}; robust-C1 share inner {robust_c1['inner']:.3f}, full {robust_c1['full']:.3f}; "
          f"inner p5-p95 {allf.c1_share_p5:.3f}-{allf.c1_share_p95:.3f}")
    for sd, v in c2_by_seed.items():
        print(f"C2 seed {sd}: 250-700 km {v['in_250_700']['share']:.4f} (95 % MC {v['in_250_700']['ci95'][0]:.4f}-"
              f"{v['in_250_700']['ci95'][1]:.4f}); < 200 km {v['below_200']['share']:.4f}; median "
              f"{v['median_km']:.1f} km; corrected rule {v['decision']}; point rule {v['decision_point_rule']}")
    print(f"C2: {c2_label}; tonnes below 700 km {below700:.3f}")
    print(f"C1 plain: ends {c1_plain['ends_rs_t_full_p5_p50_p95']} Rs/t (full P5/P50/P95) vs rail freight "
          f"{c1_plain['rail_freight_rs_t_tonne_weighted']} Rs/t (tonne-weighted); MC check {c1_plain['mc_check']}")
    cols = ["range", "group", "status", "c1_share_p50", "rail_cheaper_share_p5", "rail_cheaper_share_p50",
            "rail_cheaper_share_p95", "near_parity_share_p50", "rail_minus_road_tw_p50", "verdict_robust_share",
            "interval_crosses_zero_share", "kendall_tau_p50", "ranking", "break_even_p5_km", "break_even_p50_km",
            "break_even_p95_km"]
    print(groups[cols].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
