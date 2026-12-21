"""
part2/p4_reassignment.py  -  Part II layer P4: origin re-assignment LPs for ER cement (claim C3).

Pre-registered before any code: docs/P4_PREREGISTRATION.md (draft af2a3ab, frozen 6f4d051; claim ledger v14).
One run; results reported as they come.

W (within-firm, main claim): each firm serves today's tonnes in each of its markets from its own origins, capped at
today's firm-origin tonnes x (1 + h). S (system-wide benchmark): origins pooled across firms. Baseline = today's flows
at model cost; saving = baseline - optimum (>= 0, today's flows are feasible).

Costs per tonne on an arc (origin o -> market m), P2 base model (P1 v9; tuning closed):
  R  rail only: W_a + F[o,m] + transfer + W_b + city leg. Every term but F is the same for every origin, so R depends
     on rail freight alone and is identical under both truck schedules (checked, not assumed).
  M  rail or road per arc: min(rail, road under schedule s), s = East (TERI 2020 / NCAER < 200 km) or National (NCAER
     2025). Road shifts in the non-metro < 300 km group are directions only (P2 status).
Arcs: OBS = station pairs with register cement freight (D1); EST adds unobserved pairs with both ends located, freight
F = a + b x straight-line km x k_r (k_r = tonne-weighted p10 / p50 / p90 of rail km / straight line, located cement
ODs). Runs: W/S x R/M-East/M-National x OBS/EST-p10/p50/p90 x h 0/10/25 % = 72 LPs (scipy linprog, HiGHS).
Main result: W, R, OBS, h = 0. Decision rule for C3: docs/P4_PREREGISTRATION.md section 8 (decide_c3 below).

    python part2/p4_reassignment.py        (needs P0 and P1 outputs and the git-ignored station master; ~20 s)

Outputs (results/part2/): P4_runs.csv, P4_markets.csv (h = 0, every arc set), P4_flows.csv (W, OBS, h = 0),
P4_duals.csv (R, OBS, h = 0), P4_arcs.csv (arc universe, EST-p50), P4_summary.json, p4.log
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from scipy.stats import kendalltau

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import part2.p1_jbct_ced as P1  # noqa: E402
from part2.cost import NATIONAL  # noqa: E402
from tools.od_table import clean_register, haversine_km  # noqa: E402

OUT = os.path.join(ROOT, "results", "part2")
SM_CACHE = os.path.join(ROOT, "data", "processed", "part2_station_master.csv")
YEARS = 56 / 12
HEADROOM = (0.0, 0.10, 0.25)
ARCSETS = ("OBS", "EST-p10", "EST-p50", "EST-p90")
COSTS = ("R", "M-East", "M-National")
CR = 1e7


def wq(x, w, q):
    """Tonne-weighted quantile (value at the cumulative-weight step)."""
    x, w = np.asarray(x, float), np.asarray(w, float)
    i = np.argsort(x)
    return float(x[i][np.searchsorted(np.cumsum(w[i]) / w.sum(), q)])


def solve_transport(arcs, demand, caps, cost_col="c"):
    """min sum c x  s.t.  sum over arcs of a demand key = demand[key];  sum over arcs of a supply key <= caps[key].
    arcs: DataFrame with columns dkey, skey and cost_col. Returns (x, objective, duals_eq, duals_ub, result)."""
    dk = {k: i for i, k in enumerate(demand.index)}
    sk = {k: i for i, k in enumerate(caps.index)}
    n = len(arcs)
    rows_d = arcs.dkey.map(dk).values
    rows_s = arcs.skey.map(sk).values
    assert not np.isnan(rows_d.astype(float)).any() and not np.isnan(rows_s.astype(float)).any()
    A_eq = coo_matrix((np.ones(n), (rows_d, np.arange(n))), shape=(len(dk), n)).tocsr()
    A_ub = coo_matrix((np.ones(n), (rows_s, np.arange(n))), shape=(len(sk), n)).tocsr()
    res = linprog(arcs[cost_col].values, A_ub=A_ub, b_ub=caps.values, A_eq=A_eq, b_eq=demand.values,
                  bounds=(0, None), method="highs")
    assert res.status == 0, res.message
    return res.x, res.fun, res.eqlin.marginals, res.ineqlin.marginals, res


def tiny_case():
    """Hand-solved 2 x 2 case: caps 10/10, demand 10/10, costs o1: m1 1, m2 4; o2: m1 2, m2 3. Today o1->m2, o2->m1
    (cost 60); optimum o1->m1, o2->m2 (cost 40): saving 20."""
    arcs = pd.DataFrame(dict(dkey=["m1", "m2", "m1", "m2"], skey=["o1", "o1", "o2", "o2"], c=[1.0, 4.0, 2.0, 3.0]))
    x, fun, _, _, _ = solve_transport(arcs, pd.Series([10.0, 10.0], ["m1", "m2"]), pd.Series([10.0, 10.0],
                                                                                              ["o1", "o2"]))
    return x, fun


def load(S1):
    """Cement cells from the register, the OD table, the station master; arc universe with costs."""
    d = clean_register()
    c = d[d.group == "CEMENT"]
    od = pd.read_csv(os.path.join(OUT, "P1_v1_road_km.csv"))
    p0 = pd.read_csv(os.path.join(OUT, "P0_cement_ods.csv"))
    c = c[c.to.isin(od.to.unique())]
    x0 = c.groupby(["CNSR CODE", "frm", "to"]).tonnes.sum().rename("x0").reset_index()
    x0.columns = ["firm", "o", "m", "x0"]
    sm = pd.read_csv(SM_CACHE)
    sm = sm[sm.grade.isin(["A", "B", "C"]) & sm.lat.notna()].set_index("code")
    v = p0.dropna(subset=["circuity"])
    v = v[~v.geo_violation.astype(bool)]
    k_r = {q: wq(v.circuity, v.tonnes, p) for q, p in (("p10", 0.1), ("p50", 0.5), ("p90", 0.9))}
    mtype = od.drop_duplicates("to").set_index("to").market_type
    obs = od.set_index(["frm", "to"])[["rs_per_t", "km_median", "road_km"]]
    return x0, obs, sm, k_r, mtype, od


def arc_table(pairs, obs, sm, k_r, mtype, S1, arcset):
    """Arc attributes for a list of (o, m): basis, rail km, freight, road km, group. EST arcs need both ends located."""
    a = pd.DataFrame(pairs, columns=["o", "m"]).drop_duplicates()
    key = list(zip(a.o, a.m))
    a["basis"] = np.where([k in obs.index for k in key], "OBS", "none")
    if arcset != "OBS":
        loc = a.o.isin(sm.index) & a.m.isin(sm.index)
        a.loc[(a.basis == "none") & loc, "basis"] = "EST"
    a = a[a.basis != "none"].copy()
    o_ = a[a.basis == "OBS"]
    ob = obs.loc[list(zip(o_.o, o_.m))]
    a.loc[a.basis == "OBS", "F"] = ob.rs_per_t.values
    a.loc[a.basis == "OBS", "rail_km"] = ob.km_median.values
    a.loc[a.basis == "OBS", "road_km"] = ob.road_km.values
    e = a.basis == "EST"
    if e.any():
        gc = haversine_km(sm.lat.reindex(a.o[e]).values, sm.lon.reindex(a.o[e]).values,
                          sm.lat.reindex(a.m[e]).values, sm.lon.reindex(a.m[e]).values)
        kr = k_r[arcset.split("-")[1]]
        a.loc[e, "gc_km"] = gc
        a.loc[e, "rail_km"] = gc * kr
        a.loc[e, "F"] = S1["fit"]["a"] + S1["fit"]["b"] * gc * kr
        a.loc[e, "road_km"] = gc * S1["road_over_straight"]
    a["market_type"] = a.m.map(mtype).values
    a["group"] = np.where(a.market_type == "metro", P1.GROUPS[0],
                          np.where(a.rail_km >= 300, P1.GROUPS[1], P1.GROUPS[2]))
    return a.reset_index(drop=True)


def costs(a, model):
    """Rail cost and road cost under East and National for an arc table; also the rail cost computed with the
    National model, to check that rail does not depend on the truck schedule."""
    rail, road_e = model.costs(a.F.values, a.road_km.values, a.market_type.values)
    rail_n, road_n = model.with_(schedule=NATIONAL).costs(a.F.values, a.road_km.values, a.market_type.values)
    return rail, road_e, road_n, float(np.abs(rail - rail_n).max())


def build(scope, cost_var, a_all, x0, h):
    """Variables for one LP: within-firm (key firm, o, m) or system-wide (key o, m). Returns arcs, demand, caps, today."""
    if scope == "W":
        today = x0.copy()
        firm_o = x0.groupby(["firm", "o"]).x0.sum()
        firm_m = x0.groupby(["firm", "m"]).x0.sum()
        rows = []
        for f in x0.firm.unique():
            O = x0[x0.firm == f].o.unique()
            M = x0[x0.firm == f].m.unique()
            sub = a_all[a_all.o.isin(O) & a_all.m.isin(M)].assign(firm=f)
            rows.append(sub)
        arcs = pd.concat(rows, ignore_index=True)
        arcs["dkey"] = list(zip(arcs.firm, arcs.m))
        arcs["skey"] = list(zip(arcs.firm, arcs.o))
        demand = firm_m.copy()
        demand.index = list(demand.index)
        caps = firm_o * (1 + h)
        caps.index = list(caps.index)
    else:
        today = x0.groupby(["o", "m"]).x0.sum().reset_index().assign(firm="ALL")
        arcs = a_all[a_all.o.isin(x0.o.unique())].assign(firm="ALL").reset_index(drop=True)
        arcs["dkey"] = arcs.m
        arcs["skey"] = arcs.o
        demand = x0.groupby("m").x0.sum()
        caps = x0.groupby("o").x0.sum() * (1 + h)
    col = {"R": "c_R", "M-East": "c_ME", "M-National": "c_MN"}[cost_var]
    arcs = arcs.assign(c=arcs[col].values,
                       mode=np.where(cost_var == "R", "rail", np.where(arcs[col].values < arcs.c_R.values, "road",
                                                                       "rail")))
    return arcs, demand, caps, today


def run_one(scope, cost_var, arcset, h, A, x0, bill):
    arcs, demand, caps, today = build(scope, cost_var, A[arcset], x0, h)
    x, fun, y_eq, y_ub, res = solve_transport(arcs, demand, caps)
    dual_obj = float(demand.values @ y_eq + caps.values @ y_ub)
    # today's cost: all tonnes on rail on their observed arcs
    t = today.merge(A["OBS"][["o", "m", "c_R", "rail_km", "group"]], on=["o", "m"], how="left", validate="many_to_one")
    assert t.c_R.notna().all(), "a today's flow is not an OBS arc"
    base = float((t.x0 * t.c_R).sum())
    arcs = arcs.assign(x=x)
    key = ["firm", "o", "m"]
    cmp = arcs[arcs.x > 1e-6].groupby(key + ["mode"]).x.sum().reset_index()
    tt = t.assign(mode="rail")[key + ["mode", "x0"]]
    j = cmp.merge(tt, on=key + ["mode"], how="outer").fillna({"x": 0.0, "x0": 0.0})
    moved = float(np.clip(j.x - j.x0, 0, None).sum())
    rail_tkm0 = float((t.x0 * t.rail_km).sum())
    rail_tkm = float((arcs.x * arcs.rail_km * (arcs["mode"] == "rail")).sum())
    mk_base = t.assign(v=t.x0 * t.c_R).groupby("m").v.sum()
    mk_opt = arcs.assign(v=arcs.x * arcs.c).groupby("m").v.sum().reindex(mk_base.index, fill_value=0.0)
    mk_sav = (mk_base - mk_opt).sort_values(ascending=False)
    saving = base - fun
    row = dict(scope=scope, cost=cost_var, arcs=arcset, headroom=h, n_vars=len(arcs),
               n_est_arcs=int((arcs.basis == "EST").sum()), today_cost_cr=base / CR, optimal_cost_cr=fun / CR,
               saving_cr=saving / CR, saving_cr_per_yr=saving / CR / YEARS, saving_pct_of_bill=100 * saving / bill,
               saving_rs_per_t=saving / float(x0.x0.sum()), tonnes_moved_mt=moved / 1e6,
               tonnes_moved_share=moved / float(x0.x0.sum()), road_mt=float(arcs.x[arcs["mode"] == "road"].sum()) / 1e6,
               rail_tkm_change_pct=100 * (rail_tkm - rail_tkm0) / rail_tkm0,
               top5_share=float(mk_sav.head(5).sum() / saving) if saving > 1e-6 else np.nan,
               dual_gap_rs=abs(fun - dual_obj), lp_status=res.status)
    return row, arcs, mk_sav, (demand, y_eq, caps, y_ub)


def decide_c3(main_pct, est50_pct, top5, min_tau, gap_pct):
    """docs/P4_PREREGISTRATION.md section 8."""
    if main_pct < 1.0 and gap_pct >= 1.0:
        return "WEAKENED (the saving lies in cooperation; the finding moves to C5)"
    if (main_pct < 0.25 and est50_pct < 0.25) or min_tau < 0.5:
        return "DROPPED"
    if main_pct >= 1.0 and top5 >= 0.5 and min_tau >= 0.7:
        return "SUPPORTED"
    return "WEAKENED"


def main():
    S1 = json.load(open(os.path.join(OUT, "P1_summary.json")))
    x0, obs, sm, k_r, mtype, od = load(S1)
    bill = float((od.tonnes * od.rs_per_t).sum())
    model = P1.Model(S1["W_a"] + S1["W_b_levels"]["mid"], S1["handling_levels"]["base"])   # P2 base (v9)
    # arc universe per arc set: every origin x every market (S); W filters to each firm's own origins and markets
    pairs = [(o, m) for o in sorted(x0.o.unique()) for m in sorted(x0.m.unique())]
    A, sched_diff = {}, 0.0
    for s in ARCSETS:
        a = arc_table(pairs, obs, sm, k_r, mtype, S1, s)
        a["c_R"], road_e, road_n, rdiff = costs(a, model)
        sched_diff = max(sched_diff, rdiff)
        a["c_ME"], a["c_MN"] = np.minimum(a.c_R, road_e), np.minimum(a.c_R, road_n)
        a["road_E"], a["road_N"] = road_e, road_n
        A[s] = a
    # P2 reproduction on the observed arcs
    p2 = pd.read_csv(os.path.join(OUT, "P2_od_costs.csv")).merge(A["OBS"], left_on=["frm", "to"], right_on=["o", "m"])
    p2_err = float(max(np.abs(p2.C_rail - p2.c_R).max(), np.abs(p2.C_road - p2.road_E).max()))

    rows, keep, mks, duals = [], {}, {}, {}
    for scope in ("W", "S"):
        for cv in COSTS:
            for s in ARCSETS:
                for h in HEADROOM:
                    row, arcs, mk_sav, du = run_one(scope, cv, s, h, A, x0, bill)
                    rows.append(row)
                    if h == 0.0:
                        mks[(scope, cv, s)] = mk_sav
                        if s == "OBS":
                            keep[(scope, cv)] = arcs
                            duals[(scope, cv)] = du
    runs = pd.DataFrame(rows)

    def r(scope, cv, s, h=0.0):
        return runs[(runs.scope == scope) & (runs.cost == cv) & (runs.arcs == s) & (runs.headroom == h)].iloc[0]

    # ---------------------------------------------------------------- C3 decision (W, R, OBS, h = 0)
    main_ = r("W", "R", "OBS")
    taus = {s: float(kendalltau(mks[("W", "R", "OBS")].reindex(sorted(mtype.index)).fillna(0).values,
                                mks[("W", "R", s)].reindex(sorted(mtype.index)).fillna(0).values).statistic)
            for s in ARCSETS[1:]}
    gap_pct = r("S", "R", "OBS").saving_pct_of_bill - main_.saving_pct_of_bill
    c3 = decide_c3(main_.saving_pct_of_bill, r("W", "R", "EST-p50").saving_pct_of_bill, main_.top5_share,
                   min(taus.values()), gap_pct)

    # ---------------------------------------------------------------- M: robust re-assignment (W, OBS, h = 0)
    key = ["firm", "o", "m", "mode"]
    xe = keep[("W", "M-East")].groupby(key).x.sum()
    xn = keep[("W", "M-National")].groupby(key).x.sum()
    t0 = x0.assign(mode="rail").set_index(key).x0
    allk = xe.index.union(xn.index).union(t0.index)
    inc_e = (xe.reindex(allk, fill_value=0) - t0.reindex(allk, fill_value=0)).clip(lower=0)
    inc_n = (xn.reindex(allk, fill_value=0) - t0.reindex(allk, fill_value=0)).clip(lower=0)
    both = (inc_e > 1e-6) & (inc_n > 1e-6)
    robust = np.minimum(inc_e, inc_n)[both]
    rob_df = robust.rename("robust_t").reset_index()
    grp = A["OBS"].set_index(["o", "m"]).group
    rob_df["group"] = [grp.get((o, m)) for o, m in zip(rob_df.o, rob_df.m)]

    # ---------------------------------------------------------------- outputs
    flows = []
    for (scope, cv), arcs in keep.items():
        if scope != "W":
            continue
        f = arcs[arcs.x > 1e-6][["firm", "o", "m", "mode", "basis", "group", "rail_km", "F", "c", "x"]]
        f = f.assign(run=f"W {cv} OBS h=0").rename(columns={"x": "tonnes_opt", "c": "cost_rs_t"})
        flows.append(f)
    flows = pd.concat(flows).merge(x0.assign(mode="rail"), on=["firm", "o", "m", "mode"], how="outer")
    flows["run"] = flows.run.fillna("today only")
    flows = flows.rename(columns={"x0": "tonnes_today"}).fillna({"tonnes_today": 0.0, "tonnes_opt": 0.0})

    mrows = []
    for (scope, cv, s), ms in mks.items():
        for rank, (m, v) in enumerate(ms.items(), 1):
            mrows.append(dict(scope=scope, cost=cv, arcs=s, market=m, market_type=mtype.get(m), saving_cr=v / CR,
                              saving_cr_per_yr=v / CR / YEARS, rank=rank))
    markets = pd.DataFrame(mrows)
    drows = []
    for (scope, cv), (dem, yeq, cap, yub) in duals.items():
        if cv != "R":
            continue
        drows += [dict(scope=scope, constraint="demand", key=str(k), rhs_t=float(b), dual_rs_per_t=float(y))
                  for k, b, y in zip(dem.index, dem.values, yeq)]
        drows += [dict(scope=scope, constraint="origin cap", key=str(k), rhs_t=float(b), dual_rs_per_t=float(y))
                  for k, b, y in zip(cap.index, cap.values, yub)]
    du = pd.DataFrame(drows)

    def brief(x):
        return dict(saving_cr=round(x.saving_cr, 2), saving_cr_per_yr=round(x.saving_cr_per_yr, 2),
                    saving_pct_of_bill=round(x.saving_pct_of_bill, 3), saving_rs_per_t=round(x.saving_rs_per_t, 2),
                    tonnes_moved_mt=round(x.tonnes_moved_mt, 3), road_mt=round(x.road_mt, 3),
                    rail_tkm_change_pct=round(x.rail_tkm_change_pct, 2),
                    top5_share=None if pd.isna(x.top5_share) else round(x.top5_share, 3))
    me, mn = r("W", "M-East", "OBS"), r("W", "M-National", "OBS")
    S = dict(
        layer="P4", preregistration="docs/P4_PREREGISTRATION.md (draft af2a3ab, frozen 6f4d051; claim ledger v14)",
        data=dict(cement_mt=round(float(x0.x0.sum()) / 1e6, 3), firms=int(x0.firm.nunique()),
                  origins=int(x0.o.nunique()), markets=int(x0.m.nunique()),
                  cells=int(x0.groupby(["firm", "m"]).ngroups), today_bill_cr=round(bill / CR, 1),
                  today_bill_cr_per_yr=round(bill / CR / YEARS, 1), years=round(YEARS, 4),
                  k_r={k: round(v, 4) for k, v in k_r.items()},
                  arcs={s: dict(system=int(len(A[s])), within_firm=int(r("W", "R", s).n_vars),
                                within_firm_est=int(r("W", "R", s).n_est_arcs)) for s in ARCSETS},
                  p2_reproduction_max_error_rs_t=p2_err),
        main=dict(run="W, R, OBS, h = 0", **brief(main_)),
        benchmark=dict(run="S, R, OBS, h = 0", **brief(r("S", "R", "OBS"))),
        gap=dict(G_cr_per_yr=round(r("S", "R", "OBS").saving_cr_per_yr - main_.saving_cr_per_yr, 2),
                 G_pct_of_bill=round(gap_pct, 3),
                 G_over_S=round(float(1 - main_.saving_cr / r("S", "R", "OBS").saving_cr), 3)
                 if r("S", "R", "OBS").saving_cr > 0 else None),
        c3=dict(decision=c3, kendall_tau_vs_obs=taus, min_tau=round(min(taus.values()), 4),
                est_p50_saving_pct=round(r("W", "R", "EST-p50").saving_pct_of_bill, 3),
                rule="SUPPORTED if saving_W >= 1 % of the bill, top-5 markets >= 50 % of it and min tau >= 0.7; "
                     "DROPPED if < 0.25 % in OBS and EST-p50, or min tau < 0.5; WEAKENED otherwise; if W < 1 % "
                     "but G >= 1 % of the bill, WEAKENED and the finding moves to C5"),
        ranges=dict(
            W_R={f"{s} h={h:.0%}": round(r('W', 'R', s, h).saving_pct_of_bill, 3) for s in ARCSETS for h in HEADROOM},
            S_R={f"{s} h={h:.0%}": round(r('S', 'R', s, h).saving_pct_of_bill, 3) for s in ARCSETS for h in HEADROOM}),
        R_schedule_free=dict(note="rail cost on every arc computed with the East and with the National model",
                             max_abs_diff_rs_t=sched_diff),
        mode_choice=dict(
            note="M: rail or road on each arc; road shifts in the non-metro < 300 km group are directions only",
            W_OBS_h0={"East": brief(me), "National": brief(mn)},
            headline_saving_range_cr_per_yr=[round(min(me.saving_cr_per_yr, mn.saving_cr_per_yr), 2),
                                             round(max(me.saving_cr_per_yr, mn.saving_cr_per_yr), 2)],
            extra_over_R_cr_per_yr={"East": round(me.saving_cr_per_yr - main_.saving_cr_per_yr, 2),
                                    "National": round(mn.saving_cr_per_yr - main_.saving_cr_per_yr, 2)},
            robust_reassigned_mt=round(float(robust.sum()) / 1e6, 3),
            robust_by_mode_mt={k: round(float(v) / 1e6, 3) for k, v in rob_df.groupby("mode").robust_t.sum().items()},
            robust_by_group_mt={k: round(float(v) / 1e6, 3) for k, v in
                                rob_df.groupby("group").robust_t.sum().items()}),
        tiny_case=dict(x=list(map(float, tiny_case()[0])), optimum=float(tiny_case()[1])),
    )
    runs.round(6).to_csv(os.path.join(OUT, "P4_runs.csv"), index=False)
    markets.round(6).to_csv(os.path.join(OUT, "P4_markets.csv"), index=False)
    flows.sort_values(["run", "firm", "m", "o"]).round(6).to_csv(os.path.join(OUT, "P4_flows.csv"), index=False)
    du.round(6).to_csv(os.path.join(OUT, "P4_duals.csv"), index=False)
    A["EST-p50"].drop(columns=["c_ME", "c_MN"]).round(6).to_csv(os.path.join(OUT, "P4_arcs.csv"), index=False)
    json.dump(S, open(os.path.join(OUT, "P4_summary.json"), "w"), indent=1, default=float)

    print(f"P4: {S['data']['firms']} firms, {S['data']['origins']} origins, {S['data']['markets']} markets, "
          f"{S['data']['cells']} cells; bill Rs {S['data']['today_bill_cr_per_yr']} cr/yr; k_r {S['data']['k_r']}; "
          f"P2 reproduction {p2_err:.2e} Rs/t")
    print(f"main {S['main']}")
    print(f"benchmark {S['benchmark']}")
    print(f"gap {S['gap']}")
    print(f"C3: {c3}; taus {taus}")
    print(f"M: {S['mode_choice']['W_OBS_h0']}")
    print(f"M robust {S['mode_choice']['robust_reassigned_mt']} Mt {S['mode_choice']['robust_by_mode_mt']} "
          f"{S['mode_choice']['robust_by_group_mt']}")
    print(runs[["scope", "cost", "arcs", "headroom", "n_vars", "saving_cr_per_yr", "saving_pct_of_bill",
                "tonnes_moved_mt", "road_mt", "top5_share", "dual_gap_rs"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
