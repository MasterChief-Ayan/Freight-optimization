"""
part2/p4b_groups_tariff.py  -  Part II layer P4b: corporate groups (date-aware) and the IR class 140A tariff.

Pre-registered before any run: docs/P4B_PREREGISTRATION.md (commit 74f5c28). One run; P4 is not changed.

A. Groups. data/part2/group_ownership.csv maps each cement consignor code to a corporate group with its membership
   spell and source; codes are merged only where an opened source shows common ownership. The window is split into
   periods at membership changes inside it (a code with RRs on both sides); W-firm, W-group and S (R, OBS, h = 0) are
   solved per period and summed. The cooperation gap G = S - W-firm splits into W-group - W-firm (within one group)
   and S - W-group (truly inter-firm).
B. Tariff. Class 140A slab rates (FOIS table for 1-1,400 km, as read from the search engine's copy of the page; the
   register's applied RATE /T cross-checks and fills slabs beyond). V-T1: share of cement 140A tonnes charged at the
   slab rate. V-T2: OD-level total freight per tonne, fit vs F_T = slab rate x m_w x (1 + s_o). Reliable if
   V-T1 >= 0.99 and MAPE(tariff) <= MAPE(fit); then estimated arcs are re-priced with F_T and the W R ranking (tau) is
   re-run once at k_r p10 / p50 / p90, and the C3 label is recomputed with the frozen P4 thresholds.

    python part2/p4b_groups_tariff.py      (needs P0-P4 outputs and the git-ignored station master; ~10 s)

Outputs (results/part2/): P4B_groups.csv, P4B_group_runs.csv, P4B_tariff_slabs.csv, P4B_tariff_validation.csv,
P4B_tariff_runs.csv, P4B_tariff_markets.csv, P4B_summary.json, p4b.log
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import kendalltau

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import part2.p1_jbct_ced as P1  # noqa: E402
import part2.p4_reassignment as P4  # noqa: E402
from tools.od_table import clean_register  # noqa: E402
from part2.case import CASE, out, path, rows, firm_of  # noqa: E402

P4BC = CASE["p4b"]
CLS = P4BC["tariff_class"]
CR, YEARS = 1e7, CASE["months"] / 12


# ---------------------------------------------------------------- A. groups
def group_on(gmap, code, date):
    """Group of a consignor code on a date (the spell that covers it); the code itself if unmapped."""
    g = gmap[(gmap.code == code) & (gmap.member_from <= date) & (gmap.member_to >= date)]
    return g.group.iloc[0] if len(g) else code


def periods(rr, gmap):
    """Cut dates inside the window: a code with RRs on both sides of a date where its group changes."""
    lo, hi = rr.rr_date.min(), rr.rr_date.max()
    cuts = set()
    for code, g in gmap.groupby("code"):
        dates = rr.rr_date[rr.code == code]
        if dates.empty:
            continue
        for d in list(g.member_from) + list(g.member_to + pd.Timedelta(days=1)):
            if lo < d <= hi and (dates < d).any() and (dates >= d).any() and \
                    group_on(gmap, code, d - pd.Timedelta(days=1)) != group_on(gmap, code, d):
                cuts.add(d)
    edges = [lo] + sorted(cuts) + [hi + pd.Timedelta(days=1)]
    return list(zip(edges[:-1], edges[1:]))


def synthetic_periods():
    """Check case: code X joins group G on 2024-01-01 and has RRs on both sides -> two periods."""
    gmap = pd.DataFrame(dict(code=["X", "X", "Y"], group=["X", "G", "G"],
                             member_from=pd.to_datetime(["1900-01-01", "2024-01-01", "1900-01-01"]),
                             member_to=pd.to_datetime(["2023-12-31", "2099-12-31", "2099-12-31"])))
    rr = pd.DataFrame(dict(code=["X", "X", "Y"], rr_date=pd.to_datetime(["2023-06-01", "2024-06-01", "2022-01-01"])))
    return periods(rr, gmap)


def load_gmap():
    g = pd.read_csv(path(CASE["files"]["group_map"]), dtype={"code": str, "group": str})
    g["member_from"] = pd.to_datetime(g.member_from)
    g["member_to"] = pd.to_datetime(g.member_to)
    return g


# ---------------------------------------------------------------- B. tariff
def slab_table(c140):
    """Rate table of the tariff class. With a FOIS file (cement 140A, 1-1,400 km): its slabs plus the input file's
    blocks beyond, filled from the register's applied rates where one rate holds in the block. Without one: the
    register's applied rate at each charged distance (first RR's rate; REGISTER)."""
    reg = c140.groupby("dist").rate.first()
    if P4BC["fois_file"] is None:               # each applied rate holds up to the next charged distance
        km = reg.index.astype(int).values
        return pd.DataFrame(dict(km_from=km, km_to=np.append(km[1:] - 1, km[-1]),
                                 rate_rs_per_t=reg.values.astype(float),
                                 source="REGISTER (applied RATE /T, held to the next charged distance)"))
    f = pd.read_csv(path(P4BC["fois_file"])).assign(source="FOIS (search-engine copy)")
    extra = []
    for lo, hi in P4BC["extra_blocks"]:
        v = reg[(reg.index >= lo) & (reg.index <= hi)].unique()
        if len(v) == 1:
            extra.append(dict(km_from=lo, km_to=hi, rate_rs_per_t=float(v[0]), source="REGISTER (applied RATE /T)"))
    return pd.concat([f, pd.DataFrame(extra)], ignore_index=True)


def tariff_rate(slabs, km):
    km = np.ceil(np.asarray(km, float))
    out = np.full(km.shape, np.nan)
    for r in slabs.itertuples():
        out[(km >= r.km_from) & (km <= r.km_to)] = r.rate_rs_per_t
    return out


def wmape(pred, obs, w):
    return float(np.sum(w * np.abs(pred - obs) / obs) / np.sum(w))


def main():
    S1 = json.load(open(out("P1_summary.json")))
    S4 = json.load(open(out("P4_summary.json")))
    d = clean_register()
    mk27 = pd.read_csv(out("P0_{tag}_markets.csv")).to
    c = rows(d)
    c = c[c.to.isin(mk27)].copy()
    c["code"] = firm_of(c)
    gmap = load_gmap()

    x0_all, obs, sm, k_r, mtype, od, _, _ = P4.load(S1)
    bill = float((od.tonnes * od.rs_per_t).sum())
    model = P1.Model(S1["W_a"] + S1["W_b_levels"]["mid"], S1["handling_levels"]["base"])
    pairs = [(o, m) for o in sorted(x0_all.o.unique()) for m in sorted(x0_all.m.unique())]
    A = {}
    for s in ("OBS", "EST-p10", "EST-p50", "EST-p90"):
        a = P4.arc_table(pairs, obs, sm, k_r, mtype, S1, s)
        a["c_R"], road_e, road_n, _ = P4.costs(a, model)
        a["c_ME"], a["c_MN"] = np.minimum(a.c_R, road_e), np.minimum(a.c_R, road_n)
        A[s] = a

    # ------------------------------------------------------------ A. groups, date-aware
    unmapped = sorted(set(c.code) - set(gmap.code))
    assert not unmapped, f"codes without a group row: {unmapped}"
    per = periods(c, gmap)
    grows, gtab, bygroup = [], [], []
    for k, (p0, p1) in enumerate(per, 1):
        cp = c[(c.rr_date >= p0) & (c.rr_date < p1)]
        x0 = cp.groupby(["code", "frm", "to"]).tonnes.sum().reset_index()
        x0.columns = ["firm", "o", "m", "x0"]
        mid = p0 + (p1 - p0) / 2
        x0["group"] = [group_on(gmap, f, mid) for f in x0.firm]
        xg = x0.groupby(["group", "o", "m"]).x0.sum().reset_index().rename(columns={"group": "firm"})
        for cv in P4.COSTS:
            rf, af, _, _ = P4.run_one("W", cv, "OBS", 0.0, A, x0[["firm", "o", "m", "x0"]], bill)
            rg, ag, _, _ = P4.run_one("W", cv, "OBS", 0.0, A, xg, bill)
            # post-run descriptive: within-group part by group (each group's LP optimum is unique in value)
            cf = af.assign(v=af.x * af.c).groupby("firm").v.sum()
            cg = ag.assign(v=ag.x * ag.c).groupby("firm").v.sum()
            f2g = x0.drop_duplicates("firm").set_index("firm").group
            for g_, v_ in (cf.groupby(f2g.reindex(cf.index).values).sum() - cg.reindex(
                    cf.groupby(f2g.reindex(cf.index).values).sum().index)).items():
                if abs(v_) > 1:
                    bygroup.append(dict(period=k, cost=cv, group=g_, within_group_cr=v_ / CR))
            rs, _, _, _ = P4.run_one("S", cv, "OBS", 0.0, A, x0[["firm", "o", "m", "x0"]], bill)
            grows.append(dict(period=k, start=p0.date(), end=(p1 - pd.Timedelta(days=1)).date(), cost=cv,
                              firms=int(x0.firm.nunique()), groups=int(xg.firm.nunique()),
                              W_firm_cr=rf["saving_cr"], W_group_cr=rg["saving_cr"], S_cr=rs["saving_cr"],
                              tonnes=float(x0.x0.sum())))
        gtab.append(x0.groupby(["group", "firm"]).x0.sum().reset_index().assign(period=k))
    gr = pd.DataFrame(grows)
    tot = gr.groupby("cost")[["W_firm_cr", "W_group_cr", "S_cr", "tonnes"]].sum()
    T = float(c.tonnes.sum())
    dec = {}
    for cv, r in tot.iterrows():
        G = r.S_cr - r.W_firm_cr
        dec[cv] = dict(W_firm_cr_per_yr=r.W_firm_cr / YEARS, W_group_cr_per_yr=r.W_group_cr / YEARS,
                       S_cr_per_yr=r.S_cr / YEARS, G_cr_per_yr=G / YEARS,
                       within_group_cr_per_yr=(r.W_group_cr - r.W_firm_cr) / YEARS,
                       inter_firm_cr_per_yr=(r.S_cr - r.W_group_cr) / YEARS,
                       within_group_share_of_G=(r.W_group_cr - r.W_firm_cr) / G if G > 0 else np.nan,
                       W_group_rs_per_t=r.W_group_cr * CR / T, inter_firm_rs_per_t=(r.S_cr - r.W_group_cr) * CR / T,
                       W_group_pct_of_bill=100 * r.W_group_cr * CR / bill,
                       inter_firm_pct_of_bill=100 * (r.S_cr - r.W_group_cr) * CR / bill)
    bg = pd.DataFrame(bygroup, columns=["period", "cost", "group", "within_group_cr"]).groupby(
        ["cost", "group"]).within_group_cr.sum() / YEARS             # empty when no group merges codes
    groups = pd.concat(gtab).merge(gmap.drop_duplicates("code")[["code", "grade", "basis"]], left_on="firm",
                                   right_on="code", how="left").drop(columns="code")

    # ------------------------------------------------------------ B. tariff
    d["rate"] = pd.to_numeric(d["RATE /T"], errors="coerce")
    d["dist"] = pd.to_numeric(d["DISTANCE CHRG"], errors="coerce")
    c140_all = d[d["CHBL CLASS"] == CLS]
    slabs = slab_table(c140_all)
    fois = slabs[slabs.source.str.startswith("FOIS")]
    reg_rate = c140_all.groupby("dist").rate.first()
    fois_vs_reg = tariff_rate(fois, reg_rate.index.values)
    agree = ~np.isnan(fois_vs_reg)
    fois_agree = float(np.mean(np.abs(fois_vs_reg[agree] - reg_rate.values[agree]) <= 0.05)) if agree.any() else None
    cc = c[(c["CHBL CLASS"] == CLS) & c.rate_ok].copy()
    cc["rate"] = pd.to_numeric(cc["RATE /T"], errors="coerce")
    cc["dist"] = pd.to_numeric(cc["DISTANCE CHRG"], errors="coerce")
    cc["t_rate"] = tariff_rate(slabs, cc.dist)
    vt1 = float(cc.tonnes[np.abs(cc.t_rate - cc.rate) <= 0.05].sum() / cc.tonnes.sum())
    num = lambda s: pd.to_numeric(cc[s], errors="coerce").fillna(0)  # noqa: E731
    m_w = float(num("WEIGHT CHRG").sum() / cc.tonnes.sum())
    s_o = float((num("OTHER CHARGE TOTAL") - num("REBATE TOTAL")).sum() / num("BASIC FRGT").sum())
    v = od[["frm", "to", "tonnes", "rs_per_t", "km_median"]].copy()
    v["fit"] = S1["fit"]["a"] + S1["fit"]["b"] * v.km_median
    v["tariff"] = tariff_rate(slabs, v.km_median) * m_w * (1 + s_o)
    w = v.tonnes.values
    met = {}
    for k_ in ("fit", "tariff"):
        e = v[k_] - v.rs_per_t
        met[k_] = dict(mape=wmape(v[k_].values, v.rs_per_t.values, w),
                       within_5pct=float(w[np.abs(e / v.rs_per_t) <= 0.05].sum() / w.sum()),
                       median_abs_err_rs_t=float(np.median(np.abs(e))))
    reliable = vt1 >= 0.99 and met["tariff"]["mape"] <= met["fit"]["mape"]

    # ------------------------------------------------------------ B3. re-tag and re-run once
    trows, taus, c3, mks = [], {}, None, {}
    if reliable:
        x0m = x0_all
        for s in ("OBS", "EST-p10", "EST-p50", "EST-p90"):
            a = A[s].copy()
            e = a.basis == "EST"
            ft = tariff_rate(slabs, a.rail_km[e]) * m_w * (1 + s_o)
            a.loc[e, "F"] = np.where(np.isnan(ft), a.F[e], ft)
            a.loc[e, "freight_basis"] = np.where(np.isnan(ft), "DERIVED (fit; beyond slab table)",
                                                 f"RULE (class {CLS} slab) at DERIVED distance")
            a["c_R"], road_e, road_n, _ = P4.costs(a, model)
            a["c_ME"], a["c_MN"] = np.minimum(a.c_R, road_e), np.minimum(a.c_R, road_n)
            At = dict(A, **{s: a})
            row, _, ms, _ = P4.run_one("W", "R", s, 0.0, At, x0m, bill)
            mks[s] = ms
            trows.append(dict(arcs=s, est_arcs=int(e.sum()), est_beyond_table=int(np.isnan(ft).sum()),
                              saving_cr_per_yr=row["saving_cr_per_yr"], saving_pct_of_bill=row["saving_pct_of_bill"],
                              saving_rs_per_t=row["saving_rs_per_t"], top5_share=row["top5_share"]))
        idx = sorted(mtype.index)
        for s in ("EST-p10", "EST-p50", "EST-p90"):
            taus[s] = float(kendalltau(mks["OBS"].reindex(idx).fillna(0).values,
                                       mks[s].reindex(idx).fillna(0).values).statistic)
        tr = pd.DataFrame(trows)
        main_pct = float(tr[tr.arcs == "OBS"].saving_pct_of_bill.iloc[0])
        c3 = P4.decide_c3(main_pct, float(tr[tr.arcs == "EST-p50"].saving_pct_of_bill.iloc[0]),
                          float(tr[tr.arcs == "OBS"].top5_share.iloc[0]), min(taus.values()),
                          S4["gap"]["G_pct_of_bill"])
    tr = pd.DataFrame(trows)
    tmk = pd.DataFrame([dict(arcs=s_, market=m_, saving_cr=v_ / CR) for s_, ms in (mks.items() if reliable else [])
                        for m_, v_ in ms.items()])

    NT = P4BC["notes"]
    S = dict(
        layer="P4b", preregistration=NT["preregistration"],
        groups=dict(
            map=CASE["files"]["group_map"],
            merged={g: sorted(set(gg.code)) for g, gg in gmap.groupby("group") if gg.code.nunique() > 1},
            periods=[[str(p0.date()), str((p1 - pd.Timedelta(days=1)).date())] for p0, p1 in per],
            synthetic_check_periods=len(synthetic_periods()),
            firms=int(c.code.nunique()), groups_in_window=int(groups.group.nunique()),
            decomposition={cv: {k: round(float(v_), 4) for k, v_ in dd.items()} for cv, dd in dec.items()},
            within_group_by_group_cr_per_yr={cv: {g_: round(float(v_), 4) for g_, v_ in bg[cv].items()}
                                             for cv in bg.index.get_level_values(0).unique()},
            note_by_group="post-run descriptive split of the same runs (docs/P4B_PREREGISTRATION.md, post-run"
                          " additions)"),
        tariff=dict(
            class_=NT["class"],
            table=NT["table"],
            fois_slabs_agree_with_register=None if fois_agree is None else round(fois_agree, 4),
            V_T1_share_tonnes_charged_at_slab_rate=round(vt1, 5),
            m_w=round(m_w, 5), s_o=round(s_o, 5),
            V_T2={k: {kk: round(vv, 4) for kk, vv in m.items()} for k, m in met.items()},
            reliable=bool(reliable),
            rule="RELIABLE if V-T1 >= 0.99 and MAPE(tariff) <= MAPE(fit)"),
        rerun=None if not reliable else dict(
            runs=tr.round(4).to_dict("records"), kendall_tau_vs_obs={k: round(v_, 4) for k, v_ in taus.items()},
            min_tau=round(min(taus.values()), 4), c3_decision=c3,
            c3_decision_p4_fit=S4["c3"]["decision"],
            note=NT["rerun"]),
    )
    groups.to_csv(out("P4B_groups.csv"), index=False)
    gr.round(6).to_csv(out("P4B_group_runs.csv"), index=False)
    slabs.to_csv(out("P4B_tariff_slabs.csv"), index=False)
    v.round(4).to_csv(out("P4B_tariff_validation.csv"), index=False)
    tr.round(6).to_csv(out("P4B_tariff_runs.csv"), index=False)
    tmk.round(6).to_csv(out("P4B_tariff_markets.csv"), index=False)
    json.dump(S, open(out("P4B_summary.json"), "w"), indent=1, default=float)

    print(f"P4b groups: {S['groups']['firms']} codes -> {S['groups']['groups_in_window']} groups; merged "
          f"{S['groups']['merged']}; periods {S['groups']['periods']}")
    for cv, dd in dec.items():
        print(f"  {cv}: W-firm {dd['W_firm_cr_per_yr']:.2f}, W-group {dd['W_group_cr_per_yr']:.2f}, S "
              f"{dd['S_cr_per_yr']:.2f} Rs cr/yr; G {dd['G_cr_per_yr']:.2f} = within-group "
              f"{dd['within_group_cr_per_yr']:.2f} ({dd['within_group_share_of_G']:.1%}) + inter-firm "
              f"{dd['inter_firm_cr_per_yr']:.2f}")
    print(f"  within-group part by group (Rs cr/yr): {S['groups']['within_group_by_group_cr_per_yr']}")
    fa = "n/a (no FOIS table)" if fois_agree is None else f"{fois_agree:.4f}"
    print(f"P4b tariff: V-T1 {vt1:.5f}; FOIS vs register {fa}; m_w {m_w:.4f}, s_o {s_o:.4f}; "
          f"fit {met['fit']}; tariff {met['tariff']}; reliable {reliable}")
    if reliable:
        print(tr.round(3).to_string(index=False))
        print(f"taus {taus}; C3 (tariff) {c3}; C3 (P4 fit) {S4['c3']['decision']}")


if __name__ == "__main__":
    main()
