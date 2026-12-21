"""
part2/p6_levers.py  -  Part II layer P6: levers for claim C5.

Frozen before any code: docs/P6_PREREGISTRATION.md (sections 7-8, commit b6ff523). One run.

A. Rake size and inventory: cycle stock v r min(q, D) / (2 D) per firm-market cell for a full rake, a mini rake
   (+5 % of basic), a two-point rake within the firm (+5 %) and a full rake shared with another group (+0, range 5 %);
   low-volume cells = below one full rake a month; recovery of the full-rake term by the best smaller-lot option.
B. Shared rakes and origin swaps between independent groups: 6 players (top 5 groups + all others), cost of every
   coalition from the P4 LP (pooled origins and markets, rail only, observed routes, h = 0); Shapley and the Equal
   Profit Method; core.
C. Tariff scenarios: T1 busy-season charge off, T3 mini/two-point supplements off (main); T2 short-lead concession and
   T4 bulk cement rate (context); freight bill, rail-cheaper share by P2 group, non-metro break-even, P4 main saving.

    python part2/p6_levers.py      (needs P0-P4b outputs and the git-ignored station master; ~1 min)

Outputs (results/part2/): P6_cells.csv, P6_game.csv, P6_allocation.csv, P6_tariffs.csv, P6_summary.json, p6.log;
post-run labels: P6_transfers_vs_real.csv, P6_value_range.csv
"""
import itertools
import json
import math
import os
import sys

import numpy as np
import pandas as pd
from scipy.optimize import linprog

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import part2.p1_jbct_ced as P1  # noqa: E402
import part2.p3_uncertainty as P3  # noqa: E402
import part2.p4_reassignment as P4  # noqa: E402
from part2.cost import UNLOAD_DETENTION_H  # noqa: E402
from tools.od_table import clean_register  # noqa: E402

OUT = os.path.join(ROOT, "results", "part2")
CR, YEARS, MONTHS = 1e7, 56 / 12, 56
FULL_RAKE_T = 42 * 65.66                       # Part I Layer 6 BCN payload
V_MAIN, V_HIGH = 357 * 20.0, 395 * 20.0        # Rs/t: E39 (Mint, Apr 2025), E40 (Business Standard, Feb 2023)
R_MAIN, R_RANGE = 0.15, (0.10, 0.20)           # ASSUMED holding rate per year
SUPPLEMENT = 0.05                              # MNRK and TPRC, 5 % of basic freight as charged (REGISTER)
SHARED_SUPP_RANGE = 0.05
ELASTICITY = -0.416                            # cement price elasticity of rail demand (E24, CITED)
CONCESSION = ((50, 0.50), (75, 0.25), (90, 0.10))   # E24 short-lead concession (CITED)
TOP_K = 5
# post-run labels (Ayan, 21-Dec-2026 13:41): value basis and carrying-cost source
V_RETAIL_EX_GST = 357 / 1.28 * 20.0            # E39 retail price net of 28 % GST (E43: 28 % until the Sep-2025 cut)
V_EX_PLANT = 4900.0 - 1409.0                   # E44: Nuvoco Q4FY25 cement realisation minus freight, Rs/t


def inv(v, r, q, D):
    return v * r * np.minimum(q, D) / (2.0 * D)


def num(c, col):
    return pd.to_numeric(c[col], errors="coerce").fillna(0.0) if col in c.columns else pd.Series(0.0, index=c.index)


def shapley(players, cost):
    n = len(players)
    phi = {p: 0.0 for p in players}
    for p in players:
        others = [q for q in players if q != p]
        for k in range(n):
            for S in itertools.combinations(others, k):
                w = math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n)
                phi[p] += w * (cost[frozenset(S) | {p}] - (cost[frozenset(S)] if S else 0.0))
    return phi


def epm(players, cost):
    """Equal Profit Method on costs, written in relative costs z_i = y_i / c({i}) (well scaled; costs in Rs crore):
    min f s.t. z_i - z_j <= f for all i != j; core: sum over S of c_i z_i <= c(S); sum c_i z_i = c(N).
    Returns ({player: y_i in Rs}, f) or (None, None) if the core is empty."""
    n = len(players)
    ci = np.array([cost[frozenset([p])] for p in players]) / CR
    nv = n + 1
    A, b = [], []
    for i in range(n):
        for j in range(n):
            if i != j:
                row = np.zeros(nv)
                row[i], row[j], row[n] = 1.0, -1.0, -1.0
                A.append(row)
                b.append(0.0)
    for k in range(1, n):
        for S in itertools.combinations(range(n), k):
            row = np.zeros(nv)
            row[list(S)] = ci[list(S)]
            A.append(row)
            b.append(cost[frozenset(players[i] for i in S)] / CR)
    Aeq = np.zeros((1, nv))
    Aeq[0, :n] = ci
    r = linprog(np.r_[np.zeros(n), 1.0], A_ub=np.array(A), b_ub=np.array(b), A_eq=Aeq,
                b_eq=[cost[frozenset(players)] / CR], bounds=[(None, None)] * nv, method="highs")
    return (dict(zip(players, r.x[:n] * ci * CR)), float(r.x[n])) if r.status == 0 else (None, None)


def core_nonempty(players, cost):
    """Is there a cost split with every coalition paying at most its own cost? (costs in Rs crore)"""
    n = len(players)
    A, b = [], []
    for k in range(1, n):
        for S in itertools.combinations(range(n), k):
            row = np.zeros(n)
            row[list(S)] = 1.0
            A.append(row)
            b.append(cost[frozenset(players[i] for i in S)] / CR)
    r = linprog(np.zeros(n), A_ub=np.array(A), b_ub=np.array(b), A_eq=np.ones((1, n)),
                b_eq=[cost[frozenset(players)] / CR], bounds=[(None, None)] * n, method="highs")
    return r.status == 0


def main():
    S1 = json.load(open(os.path.join(OUT, "P1_summary.json")))
    S4b = json.load(open(os.path.join(OUT, "P4B_summary.json")))
    p2 = pd.read_csv(os.path.join(OUT, "P2_od_costs.csv"))
    d = clean_register()
    c = d[(d.group == "CEMENT") & d.to.isin(p2.to.unique())].copy()
    c["cons"] = c["CNSR CODE"]
    gm = pd.read_csv(os.path.join(ROOT, "data", "part2", "group_ownership.csv"))
    gnow = gm[gm.member_to >= "2026-08-31"].set_index("code").group
    c["grp"] = c.cons.map(gnow)
    assert c.grp.notna().all()
    cv = c[c.rate_ok]

    # =========================================================== A. rake size and inventory
    gr = c.groupby(["frm", "to", "rr_date", "rake_type_filled"]).tonnes.sum().reset_index()
    qF = float(gr[gr.rake_type_filled == "RAKE"].tonnes.median())
    qM = float(gr[gr.rake_type_filled == "MINI RAKE"].tonnes.median())
    cell = c.groupby(["cons", "to"]).agg(tonnes=("tonnes", "sum"), grp=("grp", "first")).reset_index()
    cell["D"] = cell.tonnes / MONTHS * 12.0
    cell["low_volume"] = cell.D / 12.0 < FULL_RAKE_T
    w = c.groupby(["cons", "frm", "to"]).tonnes.sum().reset_index().merge(
        p2[["frm", "to", "C_rail", "C_road", "group"]], on=["frm", "to"], how="inner")
    w["margin"] = (w.C_road - w.C_rail).clip(lower=0.0)
    agg = w.groupby(["cons", "to"]).apply(lambda q: pd.Series(dict(
        d2d=np.average(q.C_rail, weights=q.tonnes), margin=np.average(q.margin, weights=q.tonnes),
        p2_group=q.groupby("group").tonnes.sum().idxmax())), include_groups=False).reset_index()
    cell = cell.merge(agg, on=["cons", "to"], how="left")
    bas = cv.assign(b=num(cv, "BASIC FRGT")).groupby(["cons", "to"]).apply(
        lambda q: q.b.sum() / q.tonnes.sum(), include_groups=False).rename("basic_pt").reset_index()
    cell = cell.merge(bas, on=["cons", "to"], how="left")
    multi = c.groupby(["cons", "frm", "rr_date"]).to.nunique()
    tp_keys = set(multi[multi >= 2].index)
    tp_cells = {(a, t) for a, f, dt, t in zip(c.cons, c.frm, c.rr_date, c.to) if (a, f, dt) in tp_keys}
    cell["two_point_avail"] = [(a, b) in tp_cells for a, b in zip(cell.cons, cell.to)]
    od_grp = c.groupby(["frm", "to"]).grp.unique()
    gcell = c.groupby(["grp", "to"]).tonnes.sum() / MONTHS * 12.0
    partner = []
    for a, m, g in zip(cell.cons, cell.to, cell.grp):
        fr = c[(c.cons == a) & (c.to == m)].frm.unique()
        others = {o for f in fr for o in od_grp.get((f, m), []) if o != g}
        partner.append(max(others, key=lambda o: gcell[(o, m)]) if others else None)
    cell["shared_partner"] = partner
    cell["partner_D"] = [gcell[(p, m)] if isinstance(p, str) else np.nan for p, m in zip(cell.shared_partner, cell.to)]

    def options(v, r, supp_mini, supp_shared):
        IF = inv(v, r, qF, cell.D.values)
        IM = inv(v, r, qM, cell.D.values) + supp_mini * cell.basic_pt.fillna(0).values
        ITP = np.where(cell.two_point_avail, inv(v, r, qF / 2.0, cell.D.values)
                       + supp_mini * cell.basic_pt.fillna(0).values, np.inf)
        share = cell.D.values / (cell.D.values + cell.partner_D.fillna(0).values)
        ISH = np.where(cell.shared_partner.notna(), inv(v, r, qF * share, cell.D.values)
                       + supp_shared * cell.basic_pt.fillna(0).values, np.inf)
        best = np.minimum.reduce([IF, IM, ITP, ISH])
        which = np.select([best == IF, best == IM, best == ITP], ["full rake", "mini rake", "two-point"], "shared")
        rec = np.where(IF > 0, (IF - best) / IF, 0.0)
        return IF, IM, ITP, ISH, best, which, rec

    def c5_part1(v, r, supp_mini=SUPPLEMENT, supp_shared=0.0):
        IF, IM, ITP, ISH, best, which, rec = options(v, r, supp_mini, supp_shared)
        ok = cell.d2d.notna().values
        low = cell.low_volume.values & ok
        pos = cell.margin.fillna(0).values > 0
        t = cell.tonnes.values
        sh5 = IF / np.where(ok, cell.d2d.values, np.nan)
        return dict(v_rs_t=v, r=r, supp_mini=supp_mini, supp_shared=supp_shared,
                    low_cells=int(low.sum()), low_tonnes_share=float(t[low].sum() / t[ok].sum()),
                    low_share_term_ge_5pct=float(t[low & (sh5 >= 0.05)].sum() / t[low].sum()),
                    any_cell_term_ge_5pct=bool(np.nanmax(sh5[ok]) >= 0.05),
                    low_recovery_tw=float(np.average(rec[low], weights=t[low])),
                    low_term_rs_t_tw=float(np.average(IF[low], weights=t[low])),
                    low_term_share_d2d_tw=float(np.average(sh5[low], weights=t[low])),
                    low_term_over_margin_tw=(float(np.average(IF[low & pos] / cell.margin.values[low & pos],
                                                              weights=t[low & pos])) if (low & pos).any() else None),
                    low_tonnes_with_rail_margin_share=float(t[low & pos].sum() / t[low].sum()),
                    all_term_rs_cr_per_yr=float((IF * t)[ok].sum() / YEARS / CR),
                    best_counts={k: int(v_) for k, v_ in pd.Series(which[low]).value_counts().items()})

    main_a = c5_part1(V_MAIN, R_MAIN)
    IF, IM, ITP, ISH, best, which, rec = options(V_MAIN, R_MAIN, SUPPLEMENT, 0.0)
    cell = cell.assign(I_full=IF, I_mini=IM, I_two_point=np.where(np.isinf(ITP), np.nan, ITP),
                       I_shared=np.where(np.isinf(ISH), np.nan, ISH), best_option=which, recovery=rec,
                       term_share_d2d=IF / cell.d2d)
    rng_a = [c5_part1(v, r) for v in (V_MAIN, V_HIGH) for r in (R_RANGE[0], R_MAIN, R_RANGE[1])]
    rng_a.append(c5_part1(V_MAIN, R_MAIN, supp_shared=SHARED_SUPP_RANGE) | dict(note="shared rake pays 5 %"))
    rng_a.append(c5_part1(V_MAIN, R_MAIN, supp_mini=0.0) | dict(note="T3: supplements off"))
    small = cv.assign(small=cv.rake_type_filled.eq("MINI RAKE") | (num(cv, "OTHER CHARGE TPRC") > 0))
    rv = small.groupby(["cons", "to"]).apply(lambda q: q.tonnes[q.small].sum() / q.tonnes.sum(),
                                             include_groups=False).rename("small_lot_share_today")
    cell = cell.merge(rv.reset_index(), on=["cons", "to"], how="left")
    lowc = cell[cell.low_volume & cell.d2d.notna()]
    revealed = {k: float(np.average(g.small_lot_share_today.fillna(0), weights=g.tonnes))
                for k, g in lowc.groupby(lowc.best_option != "full rake")}
    print(f"P6 A: qF {qF:.0f} t, qM {qM:.0f} t; low cells {main_a['low_cells']} ({main_a['low_tonnes_share']:.1%} of t);"
          f" term >= 5 % of d2d for {main_a['low_share_term_ge_5pct']:.1%} of their t; recovery "
          f"{main_a['low_recovery_tw']:.1%}; best {main_a['best_counts']}")

    # =========================================================== B. game
    x0, obs, sm, k_r, mtype, od, peak, n_months = P4.load(S1)
    bill = float((od.tonnes * od.rs_per_t).sum())
    model = P1.Model(S1["W_a"] + S1["W_b_levels"]["mid"], S1["handling_levels"]["base"])
    pairs = [(o, m) for o in sorted(x0.o.unique()) for m in sorted(x0.m.unique())]
    a_obs = P4.arc_table(pairs, obs, sm, k_r, mtype, S1, "OBS")
    a_obs["c_R"], _, _, _ = P4.costs(a_obs, model)
    x0["grp"] = x0.firm.map(gnow)
    top = x0.groupby("grp").x0.sum().sort_values(ascending=False).head(TOP_K).index.tolist()
    x0["player"] = np.where(x0.grp.isin(top), x0.grp, "All others")
    players = top + ["All others"]
    cR = a_obs.set_index(["o", "m"]).c_R

    def coalition_cost(S):
        xs = x0[x0.player.isin(S)]
        a = a_obs[a_obs.o.isin(xs.o.unique()) & a_obs.m.isin(xs.m.unique())]
        arcs, demand, caps, _ = P4.build("S", "R", a, xs[["firm", "o", "m", "x0"]], 0.0)
        _, fun, _, _, res = P4.solve_transport(arcs, demand, caps)
        assert res.status == 0
        today = float((xs.x0 * [cR[(o, m)] for o, m in zip(xs.o, xs.m)]).sum())
        return fun, today

    cost, today = {}, {}
    rows = []
    for k in range(1, len(players) + 1):
        for S in itertools.combinations(players, k):
            fs = frozenset(S)
            cost[fs], today[fs] = coalition_cost(S)
            rows.append(dict(coalition=" + ".join(S), size=k, cost_cr=cost[fs] / CR, today_cr=today[fs] / CR,
                             saving_cr_per_yr=(today[fs] - cost[fs]) / CR / YEARS))
    game = pd.DataFrame(rows)
    sav = {S: today[S] - cost[S] for S in cost}
    N = frozenset(players)
    alone = sum(sav[frozenset([p])] for p in players)
    superadd_viol = sum(1 for S in cost for T in cost if not (S & T) and (S | T) in cost
                        and sav[S | T] < sav[S] + sav[T] - 1.0)
    beats = sum(1 for S in cost if len(S) > 1 and sav[S] > sum(sav[frozenset([p])] for p in S) + 1.0)
    phi = shapley(players, cost)
    ep, f_ep = epm(players, cost)
    core = core_nonempty(players, cost)
    alloc = pd.DataFrame(dict(player=players, cost_alone_cr=[cost[frozenset([p])] / CR for p in players],
                              saving_alone_cr_per_yr=[sav[frozenset([p])] / CR / YEARS for p in players],
                              shapley_cost_cr=[phi[p] / CR for p in players],
                              epm_cost_cr=[(ep[p] / CR if ep else np.nan) for p in players]))
    alloc["shapley_saving_cr_per_yr"] = (alloc.cost_alone_cr - alloc.shapley_cost_cr) / YEARS
    alloc["epm_saving_cr_per_yr"] = (alloc.cost_alone_cr - alloc.epm_cost_cr) / YEARS
    alloc["shapley_rel_saving"] = 1 - alloc.shapley_cost_cr / alloc.cost_alone_cr
    alloc["epm_rel_saving"] = 1 - alloc.epm_cost_cr / alloc.cost_alone_cr
    shapley_in_core = all(sum(phi[p] for p in S) <= cost[S] + 1.0 for S in cost)
    gap_extra = (sav[N] - alone) / CR / YEARS
    inter_bound = S4b["groups"]["decomposition"]["R"]["inter_firm_cr_per_yr"]
    print(f"P6 B: v(N) {sav[N] / CR / YEARS:.3f} cr/yr; alone {alone / CR / YEARS:.3f}; extra {gap_extra:.3f} "
          f"({gap_extra / inter_bound:.1%} of the {inter_bound:.2f} bound); core non-empty {core}; "
          f"Shapley in core {shapley_in_core}; EPM f {f_ep}")
    print(alloc.round(3).to_string(index=False))

    # =========================================================== C. tariffs
    hd = cv.assign(dpo=num(cv, "OTHER CHARGE DPO"), sup=num(cv, "OTHER CHARGE MNRK") + num(cv, "OTHER CHARGE TPRC")
                   + num(cv, "OTHER CHARGE TPRO"), b=num(cv, "BASIC FRGT"), reb=num(cv, "REBATE TOTAL"))
    o2 = hd.groupby(["frm", "to"]).agg(t=("tonnes", "sum"), dpo=("dpo", "sum"), sup=("sup", "sum"), b=("b", "sum"),
                                       reb=("reb", "sum")).reset_index()
    for k in ("dpo", "sup", "b", "reb"):
        o2[k + "_pt"] = o2[k] / o2.t
    T = p2.merge(o2[["frm", "to", "dpo_pt", "sup_pt", "b_pt", "reb_pt"]], on=["frm", "to"], how="left",
                 validate="one_to_one").fillna({"dpo_pt": 0, "sup_pt": 0, "b_pt": 0, "reb_pt": 0})
    conc = np.select([T.km_median <= a for a, _ in CONCESSION], [f for _, f in CONCESSION], 0.0)
    conc = np.where(T.reb_pt > 0, 0.0, conc)
    scen = {"T1 busy-season charge off": T.dpo_pt.values, "T3 mini / two-point supplements off": T.sup_pt.values,
            "T1 + T3": T.dpo_pt.values + T.sup_pt.values,
            "T2 short-lead concession (context)": conc * T.b_pt.values}
    for s_ in (0.10, 0.25, 0.50):
        scen[f"T4 bulk 0.90 Rs/t-km, {s_:.0%} converts (context)"] = s_ * np.clip(T.rs_per_t - 0.90 * T.km_median,
                                                                                    0, None).values
    W_a, tpw, fit = S1["W_a"], S1["register"]["t_per_wagon"], S1["fit"]
    base_p = dict(d_km=P1.D_BASE, small_share=0.8, H=S1["handling_levels"]["base"],
                  detention_h=UNLOAD_DETENTION_H["mid"].value, lam=1.0, k_line=S1["road_over_straight"],
                  k_rail=S1["road_over_rail"])
    be0 = P3.break_even(base_p, fit, W_a, tpw)["be_nonmetro_km"]
    tw = T.tonnes.values
    trows = []
    for name, dF in [("base", np.zeros(len(T)))] + list(scen.items()):
        Crail = T.C_rail.values - dF
        cheaper = Crail < T.C_road.values
        sf = 1 - float((tw * dF).sum() / (tw * T.rs_per_t.values).sum())
        be = P3.break_even(base_p, dict(a=fit["a"] * sf, b=fit["b"] * sf), W_a, tpw)["be_nonmetro_km"]
        dmap = dict(zip(zip(T.frm, T.to), dF))
        a2 = a_obs.copy()
        a2["F"] = a2.F - [dmap.get(k, 0.0) for k in zip(a2.o, a2.m)]
        a2["c_R"], _, _, _ = P4.costs(a2, model)
        bill2 = float((od.tonnes * (od.rs_per_t - [dmap.get(k, 0.0) for k in zip(od.frm, od.to)])).sum())
        row4, _, _, _ = P4.run_one("W", "R", "OBS", 0.0, {"OBS": a2}, x0[["firm", "o", "m", "x0"]], bill2)
        r_ = dict(scenario=name, bill_change_cr_per_yr=-float((tw * dF).sum()) / CR / YEARS,
                  freight_change_pct=-100 * (1 - sf), volume_response_pct=ELASTICITY * -100 * (1 - sf),
                  break_even_nonmetro_km=be, p4_saving_cr_per_yr=row4["saving_cr_per_yr"],
                  p4_saving_pct_of_bill=row4["saving_pct_of_bill"],
                  rail_cheaper_share=float(tw[cheaper].sum() / tw.sum()))
        for g, gq in T.groupby("group"):
            m_ = T.group.values == g
            r_["rail_cheaper_" + g] = float(tw[m_ & cheaper].sum() / tw[m_].sum())
        trows.append(r_)
    tar = pd.DataFrame(trows)
    print(tar.round(3).to_string(index=False))

    # =========================================================== C5
    p1ok = main_a["low_share_term_ge_5pct"] >= 0.5
    p2ok = main_a["low_recovery_tw"] >= 0.5
    p3ok = sav[N] > alone + 1.0 and core
    if not main_a["any_cell_term_ge_5pct"] or beats == 0:
        c5 = "DROPPED"
    elif p1ok and p2ok and p3ok:
        c5 = "SUPPORTED"
    else:
        c5 = "WEAKENED"
    print(f"C5: term >= 5 % for >= half of low-volume t: {p1ok}; recovery >= 50 %: {p2ok}; coalition beats alone with "
          f"a core: {p3ok}; any cell >= 5 %: {main_a['any_cell_term_ge_5pct']}; coalitions beating members: {beats} "
          f"-> {c5}")

    # =========================================================== post-run labels (no frozen rule changed)
    # 1. Transfers vs real savings. A tariff cut on today's tonnes is a transfer from IR to shippers. The real
    #    (resource) part is the behaviour it changes: induced mode shift (rule of half on the CITED elasticity) and,
    #    for T3, the inventory shippers save by moving to smaller lots (the supplement itself is a transfer).
    q_yr = float(tw.sum()) / YEARS

    def inv_real(supp):
        IF_, IM_, ITP_, ISH_, best_, which_, _ = options(V_MAIN, R_MAIN, supp, 0.0)
        part = best_ - np.where(np.isin(which_, ["mini rake", "two-point"]), supp * cell.basic_pt.fillna(0).values, 0.0)
        return float(((IF_ - part) * cell.tonnes.values).sum()) / YEARS / CR
    real_inv_today, real_inv_t3 = inv_real(SUPPLEMENT), inv_real(0.0)
    tv = []
    for name in ("T1 busy-season charge off", "T3 mini / two-point supplements off", "T1 + T3"):
        rr_ = tar.set_index("scenario").loc[name]
        transfer = -float(rr_.bill_change_cr_per_yr)
        dp = transfer * CR / q_yr
        dq = abs(ELASTICITY) * abs(float(rr_.freight_change_pct)) / 100.0 * q_yr
        roh = 0.5 * dq * dp / CR
        inv_gain = (real_inv_t3 - real_inv_today) if "T3" in name else 0.0
        tv.append(dict(scenario=name, transfer_ir_to_shippers_cr_per_yr=transfer, induced_tonnes_mt_per_yr=dq / 1e6,
                       real_mode_shift_rule_of_half_cr_per_yr=roh, real_small_lot_inventory_cr_per_yr=inv_gain,
                       real_total_cr_per_yr=roh + inv_gain,
                       label="TRANSFER on today's tonnes; real = mode shift" + (" + small-lot inventory" if
                                                                                  "T3" in name else "")))
    tvr = pd.DataFrame(tv)
    print(tvr.round(3).to_string(index=False))
    # 2. Value basis: retail incl. GST (frozen main), retail ex-GST, ex-plant ex-GST; holding rate 10 / 15 / 20 %
    vr = []
    for vname, v_ in (("ex-plant, ex-GST (E44)", V_EX_PLANT), ("retail, ex-GST (E39, E43)", V_RETAIL_EX_GST),
                      ("retail, incl. GST (E39; frozen main)", V_MAIN)):
        for r_ in (R_RANGE[0], R_MAIN, R_RANGE[1]):
            m_ = c5_part1(v_, r_)
            vr.append(dict(value_basis=vname, v_rs_t=v_, holding_rate=r_,
                           low_share_term_ge_5pct=m_["low_share_term_ge_5pct"], low_recovery_tw=m_["low_recovery_tw"],
                           low_term_share_d2d_tw=m_["low_term_share_d2d_tw"],
                           recovery_supplements_off=c5_part1(v_, r_, supp_mini=0.0)["low_recovery_tw"]))
    vrr = pd.DataFrame(vr)
    print(vrr.round(3).to_string(index=False))

    S = dict(
        layer="P6", preregistration="docs/P6_PREREGISTRATION.md (frozen b6ff523)",
        lot_sizes_t=dict(full_rake=qF, mini_rake=qM, full_rake_nominal=FULL_RAKE_T),
        value_rs_t=dict(main=V_MAIN, high=V_HIGH), holding_rate=dict(main=R_MAIN, range=list(R_RANGE)),
        lever_a=dict(main=main_a, ranges=rng_a, revealed_small_lot_share_today={
            ("best is a smaller lot" if k else "best is a full rake"): round(v_, 4) for k, v_ in revealed.items()}),
        lever_b=dict(players=players, v_N_cr_per_yr=sav[N] / CR / YEARS, alone_cr_per_yr=alone / CR / YEARS,
                     cooperation_extra_cr_per_yr=gap_extra, share_of_inter_firm_bound=gap_extra / inter_bound,
                     inter_firm_bound_cr_per_yr=inter_bound, core_nonempty=bool(core),
                     shapley_in_core=bool(shapley_in_core), epm_max_rel_gap=f_ep,
                     coalitions_beating_members=beats, superadditivity_violations=superadd_viol,
                     max_shapley_epm_gap_cr_per_yr=float((alloc.shapley_saving_cr_per_yr
                                                          - alloc.epm_saving_cr_per_yr).abs().max())
                     if ep else None),
        lever_c=dict(break_even_base_km=be0, scenarios=tar.round(6).to_dict("records")),
        c5=dict(decision=c5, term_ge_5pct_half=bool(p1ok), recovery_ge_50pct=bool(p2ok),
                coalition_beats_with_core=bool(p3ok)),
        post_run_labels=dict(
            note="post-run labels (Ayan, 21-Dec-2026 13:41); docs/P6_PREREGISTRATION.md section 10; frozen rules "
                 "and results unchanged",
            transfers_vs_real=tvr.round(6).to_dict("records"),
            real_small_lot_inventory_cr_per_yr=dict(today_supplements=real_inv_today, supplements_off=real_inv_t3),
            value_basis_rs_t=dict(ex_plant_ex_gst=V_EX_PLANT, retail_ex_gst=V_RETAIL_EX_GST, retail_incl_gst=V_MAIN),
            carrying_cost="10 / 15 / 20 % a year: cost of money 8.64 % (RBI WALR on fresh rupee loans, Oct 2025) to "
                          "9.24 % (outstanding loans), E45, CITED; plus storage, insurance and losses, ASSUMED",
            value_range=vrr.round(6).to_dict("records"),
            cooperation_framing="logistics-only origin swaps or rake sharing arranged through a neutral party (e.g. "
                                "IR), never prices or volumes; competition-law review is a key limit (CCI cement "
                                "cartel orders of 2012 and 2016, E41-E42)"),
    )
    cell.round(6).to_csv(os.path.join(OUT, "P6_cells.csv"), index=False)
    game.round(6).to_csv(os.path.join(OUT, "P6_game.csv"), index=False)
    alloc.round(6).to_csv(os.path.join(OUT, "P6_allocation.csv"), index=False)
    tar.round(6).to_csv(os.path.join(OUT, "P6_tariffs.csv"), index=False)
    tvr.round(6).to_csv(os.path.join(OUT, "P6_transfers_vs_real.csv"), index=False)
    vrr.round(6).to_csv(os.path.join(OUT, "P6_value_range.csv"), index=False)
    json.dump(S, open(os.path.join(OUT, "P6_summary.json"), "w"), indent=1, default=float)
    print("P6 done")


if __name__ == "__main__":
    main()
