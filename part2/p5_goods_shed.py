"""
part2/p5_goods_shed.py  -  Part II layer P5: goods-shed congestion and shed switching (claim C4).

Frozen before any code: docs/P5_PREREGISTRATION.md (sections 7-9). One run; rtsim/ is used through its public API only.

A. Goods-shed unloading profile (rtsim): 42 BCN wagons, manual unloading, 9 h free time, Part I admin chain without the
   loading-only steps (M1, M2, M3, M5). Calibrate the unloading rate (300-350 t/h) to E23's 16:37 h midpoint; sweep
   rakes/day per line count L and package (today; Part I package A); cost per rake c = demurrage + idle cost x hours
   from arrival to removal; F(lambda) = lambda c(lambda) as a lower convex envelope; lines per shed = fewest that keep
   the busiest month stable.
B. LP: the P4 main setting (within-firm, rail only, h = 0) plus shed choice within 30 km (extra city-truck km) and
   convex congestion cost per shed. Runs 1-5, ranges, C4 measures and decision, flow ranges, validation runs.

    python part2/p5_goods_shed.py      (needs P0-P4b outputs and the git-ignored station master; ~15-30 min, 2 cores)

Outputs (results/part2/): P5_calibration.csv, P5_sweep.csv, P5_curves.csv, P5_sheds.csv, P5_runs.csv, P5_flows.csv,
P5_flow_ranges.csv, P5_validation.csv,
P5_f2_switched_flows.csv, P5_f2_dkae_spgj_register.csv (post-run addition), P5_summary.json, p5.log
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, hstack, vstack

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from rtsim import policies  # noqa: E402
from rtsim.accounting import rake_table  # noqa: E402
from rtsim.admin import CAL_24_7, ablate, digitalise  # noqa: E402
from rtsim.config import default_config  # noqa: E402
from rtsim.distributions import Dist  # noqa: E402
from rtsim.terminal import simulate  # noqa: E402
import part2.p1_jbct_ced as P1  # noqa: E402
import part2.p4_reassignment as P4  # noqa: E402
from part2.cost import CITY_TRUCK_RATE  # noqa: E402
from part2.p4b_groups_tariff import tariff_rate  # noqa: E402
from tools.od_table import haversine_km  # noqa: E402
from part2.case import CASE, out, rows  # noqa: E402
from part2.cost import UNLOAD_DETENTION_H  # noqa: E402

P5C = CASE["p5"]
CR, YEARS, DAYS = 1e7, CASE["months"] / 12, CASE["days"]
WORKERS = max(1, min(4, os.cpu_count() or 1))

# ---- profile inputs (cement: frozen section 8), from the input file
N_RAKES, WARMUP, N_REPS = P5C["n_rakes"], P5C["warmup"], P5C["n_reps"]
WAGONS, TPW = P5C["wagons"], P5C["t_per_wagon"]          # cement: Part I Layer 6 bagged-cement BCN profile
FREE_H = P5C["free_h"]                     # cement: RULE, Corrigendum 47
RATE_GRID = list(range(*P5C["rate_grid"]))  # cement: ASSUMED manual unloading range, t/h
CAL_LAMBDA = P5C["cal_lambda"]             # ASSUMED calibration point, rakes/day, L = 1
E23_MID = UNLOAD_DETENTION_H["mid"].value
E23_LO, E23_HI = UNLOAD_DETENTION_H["low"].value, UNLOAD_DETENTION_H["high"].value
STEP = P5C["step"]
L_MAX = P5C["l_max"]
IDLE = default_config().charges.idle_cost_per_hr      # Rs 3,000 per rake-hour, ASSUMED in Part I
IDLE_RANGE = tuple(P5C["idle_range"])
RADIUS, RADIUS_RANGE = P5C["radius_km"], P5C["radius_range_km"]   # None = no shed switching (plants)
F2_PAIR = P5C["f2_pair"]                   # cement post-run F2 check (DKAE, SPGJ); None = not run


# =============================================================== A. profile
def profile(L, lam, rate, pkg):
    c = default_config()
    c = replace(c,
                rake=replace(c.rake, wagons=WAGONS, tonnes_per_wagon=TPW, arrival_gap=Dist("exp", mean=24.0 / lam),
                             load_rate_tph=Dist("logn", mean=rate, sd=rate * 250.0 / 900.0),
                             load_rate_floor=0.8 * rate),
                resources=replace(c.resources, loading_lines=L, crews=L, crew_shifts_enabled=True),
                charges=replace(c.charges, base_free_time_hr=FREE_H, siding_additional_free_time_hr=0.0,
                                tarpaulin_applies=False),
                run=replace(c.run, n_rakes=N_RAKES, warmup_rakes=WARMUP, n_reps=N_REPS))
    s = ablate(P5C["admin_ablate"])
    if pkg == "A":           # Part I package A (Layer 8 levers "HD"): 24/7 paperwork + digital release
        s = {**s, **{k: replace(s[k], calendar=CAL_24_7) for k in ("M4", "M6")}}
        s = digitalise(["M6"], s)
    return c, s


def evaluate(point):
    """One (L, lambda, rate, package): per-replication means."""
    L, lam, rate, pkg = point
    c, s = profile(L, lam, rate, pkg)
    rows = []
    for rep in range(c.run.n_reps):
        log, _, _ = simulate(c, policies.build("FCFS", c), c.run.base_seed + rep, admin_steps=s)
        rt = rake_table(log, c)
        rt = rt[rt.rake > c.run.warmup_rakes].sort_values("removed")
        span = rt.removed.iloc[-1] - rt.removed.iloc[0]
        rows.append(dict(dwell=rt.dwell_hr.mean(), wait=rt.wait_hr.mean(), detention=rt.detention_hr.mean(),
                         demurrage=rt.demurrage.mean(), hold=(rt.removed - rt.placement_start).mean(),
                         throughput=(len(rt) - 1) / span * 24.0 if span > 0 else np.nan))
    return pd.DataFrame(rows)


def summarise(point, df):
    L, lam, rate, pkg = point
    m, sd, n = df.mean(), df.std(ddof=1), len(df)
    cost = df.demurrage + IDLE * df.dwell
    return dict(lines=L, lam=lam, rate=rate, package=pkg, dwell_h=m.dwell, wait_h=m.wait, detention_h=m.detention,
                demurrage=m.demurrage, hold_h=m.hold, throughput=m.throughput,
                cost_per_rake=cost.mean(), cost_ci95=1.96 * cost.std(ddof=1) / np.sqrt(n),
                stable=bool(m.wait < 24.0 and abs(m.throughput / lam - 1) <= 0.05))


def run_points(pts):
    if WORKERS == 1:
        return [evaluate(p) for p in pts]
    with ProcessPoolExecutor(WORKERS) as ex:
        return list(ex.map(evaluate, pts, chunksize=1))


def sweep(L, rate, pkg):
    """lambda = 0.05, 0.10, ... until the first unstable point (kept), in batches."""
    rows, k = [], 1
    while True:
        lams = [round(STEP * (k + i), 4) for i in range(2 * WORKERS)]
        pts = [(L, lam, rate, pkg) for lam in lams]
        for p, df in zip(pts, run_points(pts)):
            r = summarise(p, df)
            rows.append(r)
            if not r["stable"]:
                return pd.DataFrame(rows)
        k += len(lams)


def envelope(sw, idle=IDLE):
    """Lower convex envelope of (0, 0) and (lambda, lambda c) over the stable points: breakpoints and slopes."""
    st = sw[sw.stable].sort_values("lam")
    c = st.demurrage + idle * st.dwell_h
    pts = [(0.0, 0.0)] + list(zip(st.lam, st.lam * c))
    hull = []
    for p in pts:
        while len(hull) >= 2:
            (x1, y1), (x2, y2) = hull[-2], hull[-1]
            if (y2 - y1) * (p[0] - x1) >= (p[1] - y1) * (x2 - x1):   # hull[-1] above the chord: drop it
                hull.pop()
            else:
                break
        hull.append(p)
    xs = np.array([h[0] for h in hull])
    ys = np.array([h[1] for h in hull])
    return xs, ys


def F_eval(xs, ys, lam):
    """F at lam; beyond the last breakpoint, the last segment's slope (flagged by the caller)."""
    if lam <= xs[-1]:
        return float(np.interp(lam, xs, ys))
    sl = (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
    return float(ys[-1] + sl * (lam - xs[-1]))


# =============================================================== B. LP
def tonne_cost_arcs(pairs, obs, sm, k_r, mtype, S1, S4b, model, with_est):
    """Rail cost per tonne for (origin, shed) pairs: register freight where observed; else the P4b tariff at
    straight-line km x k_r p50 (RULE at DERIVED distance)."""
    a = P4.arc_table(pairs, obs, sm, k_r, mtype, S1, "EST-p50" if with_est else "OBS")
    if with_est:
        slabs = pd.read_csv(out("P4B_tariff_slabs.csv"))
        e = a.basis == "EST"
        ft = tariff_rate(slabs, a.rail_km[e]) * S4b["tariff"]["m_w"] * (1 + S4b["tariff"]["s_o"])
        a.loc[e, "F"] = np.where(np.isnan(ft), a.F[e], ft)
        a.loc[e, "freight_basis"] = np.where(np.isnan(ft), "DERIVED (fit; beyond slab table)",
                                             f"RULE (class {CASE['p4b']['tariff_class']} slab) at DERIVED distance")
    a["c_R"], _, _, _ = P4.costs(a, model)
    return a


def build_lp(x0, arcs, nb, sw_cost, curves, scope="W", congestion=True, scale=None):
    """Variables x (firm, origin, shed, market) and, with congestion, segment variables y (shed, k) in rakes/day.
    nb: market -> list of sheds (itself first). curves: shed -> (xs, ys). scale: shed -> r (busiest-month range)."""
    if scope == "W":
        cells = x0.groupby(["firm", "m"]).x0.sum()
        sup = x0.groupby(["firm", "o"]).x0.sum()
        orig = x0.groupby("firm").o.unique()
    else:
        cells = x0.groupby("m").x0.sum()
        cells.index = pd.MultiIndex.from_tuples([("ALL", m) for m in cells.index])
        sup = x0.groupby("o").x0.sum()
        sup.index = pd.MultiIndex.from_tuples([("ALL", o) for o in sup.index])
        orig = pd.Series({"ALL": x0.o.unique()})
    ac = arcs.set_index(["o", "m"]).c_R
    rows = []
    for (f, m), _ in cells.items():
        for s in nb[m]:
            for o in orig[f]:
                if (o, s) in ac.index:
                    rows.append((f, o, s, m, ac[(o, s)] + sw_cost[(s, m)]))
    X = pd.DataFrame(rows, columns=["firm", "o", "s", "m", "c"])
    n = len(X)
    dk = {k: i for i, k in enumerate(cells.index)}
    sk = {k: i for i, k in enumerate(sup.index)}
    A_eq = coo_matrix((np.ones(n), ([dk[(f, m)] for f, m in zip(X.firm, X.m)], range(n))), (len(dk), n))
    A_ub = coo_matrix((np.ones(n), ([sk[(f, o)] for f, o in zip(X.firm, X.o)], range(n))), (len(sk), n))
    b_eq, b_ub = cells.values.astype(float), sup.values.astype(float)
    cost = X.c.values.astype(float)
    bounds = [(0, None)] * n
    Y = pd.DataFrame(columns=["s", "k", "width", "slope"])
    if congestion:
        yr = []
        for s, (xs, ys) in curves.items():
            r = 1.0 if scale is None else scale[s]
            for k in range(1, len(xs)):
                yr.append((s, k, (xs[k] - xs[k - 1]) / r, (ys[k] - ys[k - 1]) / (xs[k] - xs[k - 1])))
        Y = pd.DataFrame(yr, columns=["s", "k", "width", "slope"])
        ny = len(Y)
        shed = {s: i for i, s in enumerate(curves)}
        # shed balance: sum x into s - TPR * DAYS * sum_k y_sk = 0
        Bx = coo_matrix((np.ones(n), ([shed[s] for s in X.s], range(n))), (len(shed), n))
        By = coo_matrix((-TPR * DAYS * np.ones(ny), ([shed[s] for s in Y.s], range(ny))), (len(shed), ny))
        A_eq = vstack([hstack([A_eq, coo_matrix((len(dk), ny))]), hstack([Bx, By])])
        b_eq = np.concatenate([b_eq, np.zeros(len(shed))])
        A_ub = hstack([A_ub, coo_matrix((len(sk), ny))])
        cost = np.concatenate([cost, DAYS * Y.slope.values])
        bounds += [(0, w) for w in Y.width.values]
    return dict(X=X, Y=Y, c=cost, A_eq=A_eq.tocsr(), b_eq=b_eq, A_ub=A_ub.tocsr(), b_ub=b_ub, bounds=bounds)


def solve(lp):
    r = linprog(lp["c"], A_ub=lp["A_ub"], b_ub=lp["b_ub"], A_eq=lp["A_eq"], b_eq=lp["b_eq"],
                bounds=lp["bounds"], method="highs")
    assert r.status == 0, r.message
    return r


def shed_loads(X, x):
    return pd.Series(x[:len(X)], index=X.index).groupby(X.s.values).sum()


def congestion_cost(loads, curves, scale=None):
    """DAYS x sum_s F_s(lambda_s) and the sheds above their last stable point."""
    tot, over = 0.0, []
    for s, (xs, ys) in curves.items():
        lam = loads.get(s, 0.0) / TPR / DAYS
        r = 1.0 if scale is None else scale[s]
        if r * lam > xs[-1] + 1e-9:
            over.append(s)
        tot += DAYS * F_eval(xs, ys, r * lam) / r
    return tot, over


def agg_ranges(lp, z, keys, rel_eps=1e-9):
    """Min and max of the delivered tonnes per (firm, market, shed) over all optimal solutions."""
    X = lp["X"]
    nvar = len(lp["c"])
    A_ub = vstack([lp["A_ub"], coo_matrix(lp["c"].reshape(1, -1))]).tocsr()
    b_ub = np.concatenate([lp["b_ub"], [z * (1 + rel_eps)]])
    key = list(zip(X.firm, X.m, X.s))
    out = []

    def bound(g):
        """DV-P7-1: widen the cost tolerance tenfold (up to 1e-5) when the LP is infeasible at 1e-9."""
        eps = rel_eps
        r = linprog(g, A_ub=A_ub, b_ub=b_ub, A_eq=lp["A_eq"], b_eq=lp["b_eq"], bounds=lp["bounds"], method="highs")
        while r.status == 2 and eps < 1e-5:
            eps *= 10
            b_ub[-1] = z * (1 + eps)
            r = linprog(g, A_ub=A_ub, b_ub=b_ub, A_eq=lp["A_eq"], b_eq=lp["b_eq"], bounds=lp["bounds"],
                        method="highs")
        b_ub[-1] = z * (1 + rel_eps)
        assert r.status == 0, r.message
        return r.fun
    for k in keys:
        idx = [i for i, kk in enumerate(key) if kk == k]
        g = np.zeros(nvar)
        g[idx] = 1.0
        out.append(dict(firm=k[0], m=k[1], s=k[2], lo=bound(g), hi=-bound(-g)))
    return pd.DataFrame(out)


def hhi(loads):
    sh = loads / loads.sum()
    return float((sh ** 2).sum())


def explain_f2(R, run, nb30, arcs_est, c, S4b, flows, sw_cost, sheds):
    """Post-run F2 check (cement, Ayan 21-Dec 12:40): switching gain split into observed and estimated routes, the
    named shed pair, and the same-origin freight gap (slab and distance vs route-specific charges)."""
    a0, b0 = F2_PAIR
    obj = R.set_index("run").optimum_cr
    g_total = (obj["3 congestion, no switching"] - obj["4 MAIN switching + congestion"]) / YEARS
    g_obs = (obj["3 congestion, no switching"] - obj["R observed arcs only"]) / YEARS
    nb_np = {m: [s for s in nb30[m] if {s, m} != set(F2_PAIR)] for m in sheds}
    row_np, _, _, _, _ = run(f"F2 main without {a0}-{b0} switching", nb_np, arcs_est, True)
    g_pair = (row_np["optimum_cr"] - obj["4 MAIN switching + congestion"]) / YEARS
    cc = c[c.rate_ok].copy()
    for col in ("BASIC FRGT", "OTHER CHARGE TOTAL", "REBATE TOTAL"):
        cc[col] = pd.to_numeric(cc[col], errors="coerce").fillna(0.0)
    rso = cc.groupby(["frm", "to"]).apply(lambda q: (q["OTHER CHARGE TOTAL"] - q["REBATE TOTAL"]).sum()
                                          / q["BASIC FRGT"].sum(), include_groups=False)
    A_ = arcs_est.set_index(["o", "m"])
    slabs = pd.read_csv(out("P4B_tariff_slabs.csv"))
    pooled = S4b["tariff"]["m_w"] * (1 + S4b["tariff"]["s_o"])
    X4 = flows["4 MAIN switching + congestion"]
    f2 = X4[(X4.s != X4.m) & (X4.x > 1e-6)].groupby(["o", "s", "m"]).x.sum().reset_index()
    for side, col in (("os", "s"), ("om", "m")):
        key = list(zip(f2.o, f2[col]))
        f2["basis_" + side] = [A_.basis.get(k, "none") for k in key]
        f2["km_" + side] = [A_.rail_km.get(k, np.nan) for k in key]
        f2["F_" + side] = [A_.F.get(k, np.nan) for k in key]
        f2["T_" + side] = [float(tariff_rate(slabs, [km])[0]) * pooled if pd.notna(km) else np.nan
                           for km in f2["km_" + side]]
        f2["route_s_o_" + side] = [rso.get(k, np.nan) for k in key]
    f2["slab_part"] = f2.T_om - f2.T_os                       # pooled tariff gap: charged distance and slab
    f2["charge_part"] = (f2.F_om - f2.T_om) - (f2.F_os - f2.T_os)   # route-specific charges vs pooled ratios
    f2["switch_cost"] = [sw_cost[(a_, b_)] for a_, b_ in zip(f2.s, f2.m)]
    f2["class"] = np.where(f2.basis_om == "none", "origin change too (no same-origin comparison)",
                           np.where(f2.basis_os == "EST", "estimated route (tariff at DERIVED distance)",
                                    "observed routes: register charges differ"))
    both = cc[cc.to.isin(F2_PAIR)].groupby(["frm", "to"]).agg(t=("tonnes", "sum"), km=("km", "median"),
                                                                     fr=("freight", "sum"))
    both["rs_per_t"] = both.fr / both.t
    pv = both.drop(columns="fr").unstack("to").dropna()
    pv.columns = [f"{a_}_{b_}" for a_, b_ in pv.columns]
    pv = pv.reset_index().rename(columns={"frm": "origin"})
    fx = f2.dropna(subset=["F_om"])
    F2 = dict(
        switching_gain_cr_per_yr=round(g_total, 4), observed_routes_only_cr_per_yr=round(g_obs, 4),
        resting_on_estimated_routes_cr_per_yr=round(g_total - g_obs, 4),
        estimated_share=round((g_total - g_obs) / g_total, 4) if g_total > 0 else None,
        **{f"{a0.lower()}_{b0.lower()}_pair_gain_cr_per_yr": round(g_pair, 4)},
        pair_share=round(g_pair / g_total, 4) if g_total > 0 else None,
        switched_t_by_class={k: round(float(v), 1) for k, v in f2.groupby("class").x.sum().items()},
        gross_freight_gap_cr_per_yr_same_origin=dict(
            slab_and_distance=round(float((fx.x * fx.slab_part).sum()) / CR / YEARS, 4),
            route_specific_charges=round(float((fx.x * fx.charge_part).sum()) / CR / YEARS, 4)),
        **{f"register_{a0.lower()}_vs_{b0.lower()}": {
            "common_origins": int(len(pv)),
            f"{b0.lower()}_minus_{a0.lower()}_km": [round(float(v), 1) for v in pv[f"km_{b0}"] - pv[f"km_{a0}"]],
            f"{b0.lower()}_minus_{a0.lower()}_rs_per_t": [round(float(v), 1) for v in
                                                          pv[f"rs_per_t_{b0}"] - pv[f"rs_per_t_{a0}"]]}},
        pooled_other_charge_ratio=S4b["tariff"]["s_o"],
        note="post-run descriptive addition (docs/P5_PREREGISTRATION.md section 12); no frozen result changed")
    print(f"F2: gain {g_total:.3f} cr/yr; observed routes only {g_obs:.3f}; {a0}-{b0} pair {g_pair:.3f}; "
          f"same-origin gap: slab {F2['gross_freight_gap_cr_per_yr_same_origin']['slab_and_distance']}, "
          f"charges {F2['gross_freight_gap_cr_per_yr_same_origin']['route_specific_charges']}")
    return F2, f2, pv


TPR = None   # t per rake-equivalent, set in main from the register


def main():
    global TPR
    S1 = json.load(open(out("P1_summary.json")))
    p4r = pd.read_csv(out("P4_runs.csv"))
    p4r = p4r[(p4r.scope == "W") & (p4r.cost == "R") & (p4r.arcs == "OBS") & (p4r.headroom == 0)]
    S4b = json.load(open(out("P4B_summary.json")))
    x0, obs, sm, k_r, mtype, od, peak, n_months = P4.load(S1)
    from tools.od_table import clean_register
    d = clean_register()
    c = rows(d)
    c = c[c.to.isin(od.to.unique())].copy()
    c["re"] = c.wagons / float(WAGONS)
    TPR = float(c.tonnes.sum() / c.re.sum())
    c["month"] = c.rr_date.dt.to_period("M")
    lam_avg = c.groupby("to").re.sum() / DAYS
    lam_peak = c.groupby(["to", "month"]).re.sum().groupby(level=0).max() / 30.4
    sheds = sorted(lam_avg.index)
    bill = float((od.tonnes * od.rs_per_t).sum())

    # ------------------------------------------------ A1 calibration
    pts = [(1, CAL_LAMBDA, r, "today") for r in RATE_GRID]
    cal = pd.DataFrame([summarise(p, df) for p, df in zip(pts, run_points(pts))])
    cal["dist_to_mid"] = (cal.detention_h - E23_MID).abs()
    RATE = int(cal.sort_values(["dist_to_mid", "rate"]).rate.iloc[0])
    det_cal = float(cal[cal.rate == RATE].detention_h.iloc[0])
    cal_in_band = bool(E23_LO <= det_cal <= E23_HI)
    print(f"P5 calibration: rate {RATE} t/h -> detention {det_cal:.2f} h (E23 {E23_LO:.2f}-{E23_HI:.2f}); "
          f"in band {cal_in_band}")

    # ------------------------------------------------ A2 sweeps and lines per shed
    sw = {}
    L = 1
    while True:
        sw[(L, "today")] = sweep(L, RATE, "today")
        last = sw[(L, "today")][sw[(L, "today")].stable].lam.max()
        print(f"  sweep L={L} today: last stable {last}")
        if last >= lam_peak.max() or L == L_MAX:
            break
        L += 1
    lines = {}
    for s in sheds:
        for L in sorted({k[0] for k in sw}):
            t = sw[(L, "today")]
            nxt = t[t.lam >= lam_peak[s] - 1e-12].sort_values("lam")
            if len(nxt) and bool(nxt.stable.iloc[0]):
                lines[s] = L
                break
        assert s in lines, f"no line count up to {L_MAX} keeps {s} stable"
    for L in sorted(set(lines.values())):
        sw[(L, "A")] = sweep(L, RATE, "A")
        print(f"  sweep L={L} package A: last stable {sw[(L, 'A')][sw[(L, 'A')].stable].lam.max()}")
    sweep_df = pd.concat(sw.values(), ignore_index=True)

    def curves_for(pkg, idle=IDLE):
        cv = {}
        for s in sheds:
            cv[s] = envelope(sw[(lines[s], pkg)], idle)
        return cv

    # ------------------------------------------------ B inputs: neighbours, switching cost, arcs
    city = float(CITY_TRUCK_RATE.value)
    nb0 = {m: [m] for m in sheds}
    if RADIUS is not None:                       # shed switching: customers can take delivery at a nearby shed
        loc = sm.reindex(sheds)
        assert loc.lat.notna().all()
        D = pd.DataFrame(haversine_km(loc.lat.values[:, None], loc.lon.values[:, None],
                                      loc.lat.values[None, :], loc.lon.values[None, :]), index=sheds, columns=sheds)
        osr = pd.read_csv(os.path.join(ROOT, CASE["p1"]["road_km"]["osrm_file"]))
        osr = osr[osr["from"].isin(sm.index) & osr.to.isin(sm.index)]
        gc = haversine_km(sm.lat.reindex(osr["from"]).values, sm.lon.reindex(osr["from"]).values,
                          sm.lat.reindex(osr.to).values, sm.lon.reindex(osr.to).values)
        road_factor = float(np.median(osr.road_km.values / gc))
        sw_cost = {(s, m): (0.0 if s == m else city * D.loc[s, m] * road_factor) for s in sheds for m in sheds}

        def neighbours(radius):
            return {m: [m] + [s for s in sheds if s != m and D.loc[s, m] <= radius] for m in sheds}
        nb30, nb50 = neighbours(RADIUS), neighbours(RADIUS_RANGE)
    else:                                        # no switching (plants are not interchangeable): runs 2, 4, 5 and
        road_factor = None                       # the radius range keep every delivery at its own terminal
        sw_cost = {(s, s): 0.0 for s in sheds}
        nb30 = nb50 = nb0

    model = P1.Model(S1["W_a"] + S1["W_b_levels"]["mid"], S1["handling_levels"]["base"])
    pairs = [(o, s) for o in sorted(x0.o.unique()) for s in sheds]
    arcs_obs = tonne_cost_arcs(pairs, obs, sm, k_r, mtype, S1, S4b, model, with_est=False)
    arcs_est = tonne_cost_arcs(pairs, obs, sm, k_r, mtype, S1, S4b, model, with_est=True)
    base_rail = float((x0.merge(arcs_obs[["o", "m", "c_R"]], on=["o", "m"], how="left", validate="many_to_one")
                       .eval("x0 * c_R")).sum())
    today_loads = x0.groupby("m").x0.sum()
    cur_today = curves_for("today")
    base_cong, base_over = congestion_cost(today_loads, cur_today)
    assert not base_over, f"today's rate above the last stable point at {base_over}"

    def run(name, nb, arcs, congestion, pkg="today", scope="W", idle=IDLE, scale=None):
        cv = curves_for(pkg, idle)
        lp = build_lp(x0, arcs, nb, sw_cost, cv, scope=scope, congestion=congestion, scale=scale)
        r = solve(lp)
        X = lp["X"].assign(x=r.x[:len(lp["X"])])
        loads = X.groupby("s").x.sum()
        bcong = congestion_cost(today_loads, cv, scale)[0] if congestion else 0.0
        base = base_rail + bcong
        rail_part = float((X.x * X.c).sum())
        cong_part, over = congestion_cost(loads, cv, scale)
        row = dict(run=name, scope=scope, package=pkg, congestion=congestion,
                   radius_km=0.0 if nb is nb0 else (RADIUS if nb is nb30 else RADIUS_RANGE),
                   arcs="OBS+tariff" if arcs is arcs_est else "OBS", idle_rs_per_rake_h=idle,
                   n_x=len(X), n_y=len(lp["Y"]), baseline_cr=base / CR, optimum_cr=r.fun / CR,
                   saving_cr=(base - r.fun) / CR, saving_cr_per_yr=(base - r.fun) / CR / YEARS,
                   saving_pct_of_bill=100 * (base - r.fun) / bill, saving_rs_per_t=(base - r.fun) / x0.x0.sum(),
                   switched_share=float(X.x[X.s != X.m].sum() / X.x.sum()),
                   switch_cost_cr=float((X.x * [sw_cost[(s, m)] for s, m in zip(X.s, X.m)]).sum()) / CR,
                   congestion_cost_cr=(cong_part if congestion else 0.0) / CR, hhi=hhi(loads),
                   n_sheds_used=int((loads > 1).sum()), over_capacity=",".join(over) if congestion else "")
        return row, X, lp, r, cv

    runs, flows = [], {}
    specs = [("1 no switching, no congestion", nb0, arcs_obs, False, "today"),
             ("2 switching, no congestion", nb30, arcs_est, False, "today"),
             ("3 congestion, no switching", nb0, arcs_obs, True, "today"),
             ("4 MAIN switching + congestion", nb30, arcs_est, True, "today"),
             ("5 main with package A", nb30, arcs_est, True, "A")]
    keep = {}
    for name, nb, arcs, cong, pkg in specs:
        row, X, lp, r, cv = run(name, nb, arcs, cong, pkg)
        runs.append(row)
        flows[name] = X
        keep[name] = (lp, r, cv)
    ranges = [("R radius 50 km", nb50, arcs_est, True, "today", "W", IDLE, None),
              ("R busiest-month rate", nb30, arcs_est, True, "today", "W", IDLE,
               {s: float(lam_peak[s] / lam_avg[s]) for s in sheds}),
              ("R idle cost 0 (payer view)", nb30, arcs_est, True, "today", "W", IDLE_RANGE[0], None),
              ("R idle cost Rs 6,000", nb30, arcs_est, True, "today", "W", IDLE_RANGE[1], None),
              ("R observed arcs only", nb30, arcs_obs, True, "today", "W", IDLE, None),
              ("C system-wide S, main", nb30, arcs_est, True, "today", "S", IDLE, None),
              ("C system-wide S, no switching, no congestion", nb0, arcs_obs, False, "today", "S", IDLE, None)]
    for name, nb, arcs, cong, pkg, scope, idle, scale in ranges:
        row, X, lp, r, cv = run(name, nb, arcs, cong, pkg, scope, idle, scale)
        runs.append(row)
        flows[name] = X
    R = pd.DataFrame(runs)
    print(R[["run", "saving_cr_per_yr", "saving_pct_of_bill", "switched_share", "hhi", "over_capacity"]]
          .round(4).to_string(index=False))

    # ------------------------------------------------ C4 measures (main vs run 2)
    f2 = flows["2 switching, no congestion"].groupby(["firm", "m", "s"]).x.sum()
    f4 = flows["4 MAIN switching + congestion"].groupby(["firm", "m", "s"]).x.sum()
    j = pd.concat([f2.rename("x2"), f4.rename("x4")], axis=1).fillna(0.0)
    T = float(x0.x0.sum())
    moved = float(np.clip(j.x4 - j.x2, 0, None).sum() / T)
    lp2, r2, _ = keep["2 switching, no congestion"]
    lp4, r4, cv4 = keep["4 MAIN switching + congestion"]
    X2 = flows["2 switching, no congestion"]
    cong2, over2 = congestion_cost(X2.groupby("s").x.sum(), cv4)
    cost2 = float((X2.x * X2.c).sum()) + cong2
    gap = cost2 - r4.fun
    gap_pct = 100 * gap / bill
    keys = sorted(set(j.index))
    fr2 = agg_ranges(lp2, r2.fun, keys)
    fr4 = agg_ranges(lp4, r4.fun, keys)
    fr = fr2.merge(fr4, on=["firm", "m", "s"], suffixes=("_2", "_4"))
    forced_moved = float(np.clip(fr.lo_4 - fr.hi_2, 0, None).sum() / T)
    if moved >= 0.05 and gap_pct >= 1.0:
        c4 = "SUPPORTED"
    elif moved < 0.01 and gap_pct < 0.25:
        c4 = "DROPPED"
    else:
        c4 = "WEAKENED"
    print(f"C4: moved {moved:.4f} (forced {forced_moved:.4f}); gap Rs {gap / CR / YEARS:.3f} cr/yr = {gap_pct:.3f} % "
          f"of bill (run-2 sheds over capacity: {over2}); HHI run2 {R.hhi[1]:.4f} main {R.hhi[3]:.4f} -> {c4}")

    # ------------------------------------------------ Part I link
    link = []
    for (L, pkg), t in sw.items():
        st = t[t.stable].sort_values("lam")
        above = t[t.dwell_h >= FREE_H + 1.0].sort_values("lam")
        first = t.sort_values("lam").iloc[0]
        cross = ("none (W > 10 h at every rate)" if first.dwell_h >= FREE_H + 1.0 else
                 (float(above.lam.iloc[0]) if len(above) else "never within the stable range"))
        link.append(dict(lines=L, package=pkg, lam_W_reaches_10h=cross, ceiling_per_day=L * 24.0 / first.hold_h,
                         last_stable=float(st.lam.max()), detention_low=float(first.detention_h),
                         dwell_low=float(first.dwell_h)))
    link = pd.DataFrame(link)
    print(link.round(3).to_string(index=False))

    # ------------------------------------------------ validation at the main optimum
    loads4 = flows["4 MAIN switching + congestion"].groupby("s").x.sum()
    vpts, vsh = [], []
    for s in sheds:
        lam = float(loads4.get(s, 0.0) / TPR / DAYS)
        if lam > 1e-6:
            vpts.append((lines[s], round(lam, 6), RATE, "today"))
            vsh.append(s)
    val = []
    for s, p, df in zip(vsh, vpts, run_points(vpts)):
        r_ = summarise(p, df)
        xs, ys = cv4[s]
        fit = F_eval(xs, ys, p[1]) / p[1]
        val.append(dict(shed=s, lines=p[0], lam=p[1], fitted_cost_per_rake=fit, sim_cost_per_rake=r_["cost_per_rake"],
                        ci95=r_["cost_ci95"], within=bool(abs(fit - r_["cost_per_rake"]) <= r_["cost_ci95"])))
    val = pd.DataFrame(val)
    print(f"validation: {int(val.within.sum())}/{len(val)} sheds within the 95 % interval")

    # ------------------------------------------------ post-run addition (Ayan, 21-Dec 12:40): F2 explained
    # Where does the shed-switching gain come from? Exact LP split + a per-flow split of the freight gap.
    # (Run only where the input file names a shed pair: cement DKAE, SPGJ.)
    F2, f2, pv = None, None, None
    if F2_PAIR is not None:
        F2, f2, pv = explain_f2(R, run, nb30, arcs_est, c, S4b, flows, sw_cost, sheds)
    # Part I link in both views (package A at today's flows)
    link_cost = {}
    for view, idle in (("system", IDLE), ("payer", 0.0)):
        for pkg in ("today", "A"):
            link_cost[f"{view}_{pkg}_cr_per_yr"] = round(congestion_cost(today_loads, curves_for(pkg, idle))[0]
                                                         / CR / YEARS, 4)

    # ------------------------------------------------ outputs
    shed_tab = pd.DataFrame(dict(shed=sheds, lam_avg=lam_avg.reindex(sheds).values,
                                 lam_peak=lam_peak.reindex(sheds).values, lines=[lines[s] for s in sheds],
                                 n_neighbours_30=[len(nb30[s]) - 1 for s in sheds],
                                 n_neighbours_50=[len(nb50[s]) - 1 for s in sheds],
                                 load_today_t=today_loads.reindex(sheds).values,
                                 load_run2_t=X2.groupby("s").x.sum().reindex(sheds, fill_value=0).values,
                                 load_main_t=loads4.reindex(sheds, fill_value=0).values))
    curves = pd.DataFrame([dict(shed=s, package=pkg, k=k, lam=float(xs[k]), F_rs_per_day=float(ys[k]))
                           for pkg in ("today", "A") for s, (xs, ys) in curves_for(pkg).items()
                           for k in range(len(xs))])
    fl = pd.concat([X.assign(run=n) for n, X in flows.items()], ignore_index=True)
    fl = fl[fl.x > 1e-6]
    S = dict(
        layer="P5", preregistration=P5C["notes"]["preregistration"],
        t_per_rake_equivalent=round(TPR, 3), days=DAYS, freight_bill_cr_per_yr=round(bill / CR / YEARS, 3),
        calibration=dict(rate_t_per_h=RATE, detention_h=round(det_cal, 4), e23_band_h=[round(E23_LO, 4),
                         round(E23_HI, 4)], in_band=cal_in_band, lam=CAL_LAMBDA),
        lines_per_shed=lines, road_factor=None if road_factor is None else round(road_factor, 4),
        city_truck_rs_per_t_km=round(city, 4),
        idle_rs_per_rake_h=IDLE, baseline=dict(rail_cr=round(base_rail / CR, 4), congestion_cr=round(base_cong / CR, 4)),
        p4_main_saving_cr=float(p4r.saving_cr.iloc[0]),
        runs=R.round(6).to_dict("records"),
        c4=dict(moved_share=round(moved, 5), forced_moved_share=round(forced_moved, 5),
                gap_cr_per_yr=round(gap / CR / YEARS, 4), gap_pct_of_bill=round(gap_pct, 4),
                run2_sheds_over_capacity=over2, gap_is_lower_bound=bool(over2),
                hhi_today=round(hhi(today_loads), 5), hhi_run2=round(float(R.hhi[1]), 5),
                hhi_main=round(float(R.hhi[3]), 5), decision=c4,
                rule="SUPPORTED if moved >= 5 % and gap >= 1 % of bill; DROPPED if moved < 1 % and gap < 0.25 %"),
        part1_link=link.round(4).to_dict("records"),
        validation=dict(sheds=len(val), within=int(val.within.sum())),
        f2=F2, part1_link_waiting_cost=link_cost)
    cal.round(6).to_csv(out("P5_calibration.csv"), index=False)
    sweep_df.round(6).to_csv(out("P5_sweep.csv"), index=False)
    curves.round(6).to_csv(out("P5_curves.csv"), index=False)
    shed_tab.round(6).to_csv(out("P5_sheds.csv"), index=False)
    R.round(6).to_csv(out("P5_runs.csv"), index=False)
    fl.round(6).to_csv(out("P5_flows.csv"), index=False)
    fr.round(6).to_csv(out("P5_flow_ranges.csv"), index=False)
    val.round(6).to_csv(out("P5_validation.csv"), index=False)
    if F2 is not None:
        f2.round(6).to_csv(out("P5_f2_switched_flows.csv"), index=False)
        pv.round(4).to_csv(out(f"P5_f2_{F2_PAIR[0].lower()}_{F2_PAIR[1].lower()}_register.csv"), index=False)
    json.dump(S, open(out("P5_summary.json"), "w"), indent=1, default=float)
    print("P5 done")


if __name__ == "__main__":
    main()
