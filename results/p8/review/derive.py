"""Independent re-derivation of P8 review quantities from result files (read-only). Writes derived.json."""
import json, subprocess, sys
import numpy as np, pandas as pd
from math import sqrt
from scipy.stats import kendalltau

R = '/tmp/p8_review/repo/results'
CE, CO = f'{R}/part2', f'{R}/part2_coal_mtps14'
Y, CR = 56 / 12, 1e7
D = {}


def put(qid, name, value, unit, files, method, note=None):
    D.setdefault(qid, {})[name] = dict(value=value, unit=unit, files=files, method=method, **({'note': note} if note else {}))


def bill_of(d):
    od = pd.read_csv(f'{d}/P1_v1_road_km.csv')
    return float((od.tonnes * od.rs_per_t).sum()), float(od.tonnes.sum()), od


def savings(d):
    """W R OBS h=0 from P4_flows.csv; S R OBS h=0 from P4_flow_ranges.csv; costs c_R from P4_arcs.csv."""
    cR = pd.read_csv(f'{d}/P4_arcs.csv').set_index(['o', 'm']).c_R
    f = pd.read_csv(f'{d}/P4_flows.csv')
    tod = f.groupby(['firm', 'o', 'm']).tonnes_today.max().reset_index()
    base = float((tod.tonnes_today * cR.reindex(list(zip(tod.o, tod.m))).values).sum())
    out = {}
    for run in ('W R OBS h=0', 'W M-East OBS h=0', 'W M-National OBS h=0'):
        s = f[f.run == run]
        out[run] = base - float((s.tonnes_opt * s.cost_rs_t).sum())
    g = pd.read_csv(f'{d}/P4_flow_ranges.csv')
    s = g[g.run == 'S R OBS h=0']
    c = cR.reindex(list(zip(s.o, s.m))).values
    out['S R OBS h=0'] = float((s.x0 * c).sum() - (s.x_opt * c).sum())
    return out, base


def groups(d):
    p = pd.read_csv(f'{d}/P4B_group_runs.csv')
    r = p[p.cost == 'R'].iloc[0]
    return float(r.W_firm_cr) * CR, float(r.W_group_cr) * CR, float(r.S_cr) * CR


def ci(p, n):
    se = sqrt(p * (1 - p) / n)
    return [round(p - 1.96 * se, 4), round(p + 1.96 * se, 4)]


def waiting(d):
    o = subprocess.run([sys.executable, '/tmp/p8_review/out/p5_wait.py', d], capture_output=True, text=True).stdout
    v = {}
    for line in o.splitlines():
        p = line.split()
        if len(p) >= 3 and p[0] in ('system', 'payer'):
            v[f'{p[0]}_{p[1]}'] = float(p[2])
    return v


# ======================================================== Q1 / Q2 / Q4 cement
bill, T, od = bill_of(CE)
sv, base = savings(CE)
W, S = sv['W R OBS h=0'], sv['S R OBS h=0']
F_ = ['results/part2/P1_v1_road_km.csv']
put('Q1', 'cement_bill', round(bill / CR / Y, 2), 'Rs cr/yr', F_, 'sum(tonnes x rs_per_t) over the 427 case ODs / 1e7 / (56/12) (= P4 bill definition)')
put('Q1', 'cement_tonnes', round(T / 1e6, 3), 'Mt (56 months)', F_, 'sum(tonnes)')
put('Q1', 'cement_W_saving', round(W / CR / Y, 2), 'Rs cr/yr', ['results/part2/P4_flows.csv', 'results/part2/P4_arcs.csv'],
    'today = sum(tonnes_today x c_R[o,m]); optimum = sum(tonnes_opt x cost_rs_t) for run "W R OBS h=0"; saving = today - optimum')
put('Q1', 'cement_W_pct_bill', round(100 * W / bill, 3), '% of bill', ['P4_flows.csv', 'P1_v1_road_km.csv'], 'W saving / bill')
put('Q1', 'cement_W_rs_per_t', round(W / T, 2), 'Rs/t', ['P4_flows.csv'], 'W saving (56 months) / total tonnes')
put('Q1', 'cement_W_pct_door_to_door', round(100 * W / base, 3), '% of door-to-door rail cost', ['P4_flows.csv', 'P4_arcs.csv'], 'W saving / today cost at c_R')
put('Q1', 'cement_S_saving', round(S / CR / Y, 2), 'Rs cr/yr', ['results/part2/P4_flow_ranges.csv', 'P4_arcs.csv'],
    'run "S R OBS h=0": sum(x0 x c_R) - sum(x_opt x c_R)')
put('Q1', 'cement_S_pct_bill', round(100 * S / bill, 3), '% of bill', ['P4_flow_ranges.csv'], 'S saving / bill')
put('Q1', 'cement_S_rs_per_t', round(S / T, 2), 'Rs/t', ['P4_flow_ranges.csv'], 'S saving / tonnes')
Wf, Wg, Sg = groups(CE)
put('Q2', 'cement_Wgroup_saving', round(Wg / CR / Y, 3), 'Rs cr/yr', ['results/part2/P4B_group_runs.csv'], 'cost R row: W_group_cr / (56/12)')
put('Q2', 'cement_Wgroup_pct_bill', round(100 * Wg / bill, 3), '% of bill', ['P4B_group_runs.csv', 'P1_v1_road_km.csv'], 'W_group_cr x 1e7 / bill')
put('Q2', 'cement_Wgroup_rs_per_t', round(Wg / T, 2), 'Rs/t', ['P4B_group_runs.csv'], 'W_group / tonnes')
put('Q2', 'cement_gap_S_minus_W', round((S - W) / CR / Y, 3), 'Rs cr/yr', ['P4_flows.csv', 'P4_flow_ranges.csv'], 'S - W')
put('Q2', 'cement_gap_pct_bill', round(100 * (S - W) / bill, 3), '% of bill', [], 'S% - W%')
put('Q2', 'cement_inter_firm', round((S - Wg) / CR / Y, 3), 'Rs cr/yr', ['P4B_group_runs.csv'], 'S - W-group')
put('Q2', 'cement_inter_firm_share_of_gap', round((S - Wg) / (S - W), 4), 'share', ['P4B_group_runs.csv'], '(S - Wgroup) / (S - W)')
put('Q2', 'cement_within_group_share_of_gap', round((Wg - W) / (S - W), 4), 'share', ['P4B_group_runs.csv'], '(Wgroup - W) / (S - W)')
put('Q2', 'cement_W_share_of_S', round(W / S, 4), 'share', [], 'W / S; 1 - W/S = G/S = %.4f' % (1 - W / S))
put('Q2', 'check_P4B_group_runs_vs_P4', dict(W_firm_diff_rs=round(Wf - W, 3), S_diff_rs=round(Sg - S, 3)), 'Rs', [], 'P4B_group_runs W_firm_cr / S_cr vs P4 flows')
put('Q4', 'cement_M_East', round(sv['W M-East OBS h=0'] / CR / Y, 2), 'Rs cr/yr', ['P4_flows.csv'], 'run "W M-East OBS h=0", same method as W')
put('Q4', 'cement_M_National', round(sv['W M-National OBS h=0'] / CR / Y, 2), 'Rs cr/yr', ['P4_flows.csv'], 'run "W M-National OBS h=0"')
put('Q4', 'cement_M_pct_bill', [round(100 * sv['W M-East OBS h=0'] / bill, 2), round(100 * sv['W M-National OBS h=0'] / bill, 2)], '% of bill (East, National)', [], '')
f = pd.read_csv(f'{CE}/P4_flows.csv')
put('Q4', 'cement_M_road_Mt', [round(f[(f.run == r) & (f['mode'] == 'road')].tonnes_opt.sum() / 1e6, 3) for r in ('W M-East OBS h=0', 'W M-National OBS h=0')], 'Mt (East, National)', ['P4_flows.csv'], 'tonnes_opt on road arcs')

# ======================================================== Q3 Kendall tau
m = pd.read_csv(f'{CE}/P4_markets.csv')
p = m[(m.scope == 'W') & (m.cost == 'R')].pivot(index='market', columns='arcs', values='saving_cr')
taus = {s: round(float(kendalltau(p['OBS'].fillna(0), p[s].fillna(0)).statistic), 4) for s in ('EST-p10', 'EST-p50', 'EST-p90')}
put('Q3', 'cement_tau_fit', dict(min=min(taus.values()), by_arcset=taus), 'Kendall tau-b', ['results/part2/P4_markets.csv'],
    'W R h=0 market saving_cr, OBS vs each EST arc set over the 27 markets (missing = 0), scipy kendalltau')
t = pd.read_csv(f'{CE}/P4B_tariff_markets.csv').pivot(index='market', columns='arcs', values='saving_cr')
taus2 = {s: round(float(kendalltau(t['OBS'].fillna(0), t[s].fillna(0)).statistic), 4) for s in ('EST-p10', 'EST-p50', 'EST-p90')}
put('Q3', 'cement_tau_tariff', dict(min=min(taus2.values()), by_arcset=taus2), 'Kendall tau-b', ['results/part2/P4B_tariff_markets.csv'], 'same, tariff-based arc sets')

# ======================================================== Q5 / Q6 / Q10 P3 cement
dr = pd.read_csv(f'{CE}/P3_draws.csv')
full = dr[(dr['range'] == 'full') & (dr.group == 'all')].sort_values('draw')
inner = dr[(dr['range'] == 'inner') & (dr.group == 'all')].sort_values('draw')
put('Q5', 'cement_ends_full_p5_p50_p95', [round(float(full.ends.quantile(q)), 2) for q in (.05, .5, .95)], 'Rs/t', ['results/part2/P3_draws.csv'],
    'range=full, group=all (2,000 draws, seed 20261220): pandas quantile 0.05/0.5/0.95 of column ends')
put('Q5', 'cement_ends_inner_p5_p50_p95', [round(float(inner.ends.quantile(q)), 2) for q in (.05, .5, .95)], 'Rs/t', ['P3_draws.csv'], 'range=inner (context)')
put('Q5', 'cement_rail_freight_tw', round(float(np.average(od.rs_per_t, weights=od.tonnes)), 2), 'Rs/t', F_, 'tonne-weighted mean of rs_per_t')
odr = pd.read_csv(f'{CE}/P3_od_robustness.csv')
rc = {}
for rg, E in (('inner', inner.ends.values), ('full', full.ends.values)):
    sh = (E[:, None] >= odr.rs_per_t.values[None, :]).mean(0)
    rc[rg] = round(float(odr.tonnes[sh >= 0.8].sum() / odr.tonnes.sum()), 4)
put('Q5', 'cement_robust_C1_share', rc, 'share of tonnes', ['P3_draws.csv', 'results/part2/P3_od_robustness.csv'],
    'per OD: share of draws with ends >= rs_per_t (recomputed from draws; equals c1_share_draws_* exactly); robust if >= 0.80; tonne share')


def c2(be):
    be = np.asarray(be, float)
    n = len(be)
    pin = float(((be >= 250) & (be <= 700)).mean())
    return dict(share_250_700=round(pin, 4), ci95=ci(pin, n), share_below_200=round(float((be < 200).mean()), 4),
                share_above_1000_or_none=round(float((np.isnan(be) | (be > 1000)).mean()), 4),
                median_km=round(float(np.nanmedian(be)), 1), n=n)


put('Q6', 'cement_C2_run_seed_20261220', c2(full.be_nonmetro_km), 'share of draws / km', ['P3_draws.csv'],
    'range=full, group=all, be_nonmetro_km; 250 <= be <= 700; 95 % MC interval p +/- 1.96 sqrt(p(1-p)/2000)')
alt = pd.read_csv(f'{CE}/P3_c2_seed_check.csv')
put('Q6', 'cement_C2_declared_seed_20261219', c2(alt.be_nonmetro_km), 'share of draws / km', ['results/part2/P3_c2_seed_check.csv'], 'same on the declared-seed full-range break-evens')
iv = pd.read_csv(f'{CE}/P3_rail_intervals.csv')
for key, lab in (('be_nonmetro_km', 'nonmetro'), ('be_kolkata_km', 'kolkata')):
    q = iv[(iv['range'] == 'full') & (iv.key == key)]
    put('Q10', f'cement_{lab}_full_share_more_than_one', round(float((q.n_intervals > 1).mean()), 4), 'share of draws',
        ['results/part2/P3_rail_intervals.csv'], f'range=full, key={key}: mean(n_intervals > 1)',
        note=('independent recomputation of the curve per draw (inputs in P3_draws.csv) reproduces n_intervals in 2000/2000 draws; '
              'ignoring intervals narrower than 5 km the share is 0.671; the median minor interval is 19 km wide') if lab == 'nonmetro' else None)
    put('Q10', f'cement_{lab}_full_share_with_interval', round(float((q.n_intervals > 0).mean()), 4), 'share of draws', ['P3_rail_intervals.csv'], '')
    put('Q10', f'cement_{lab}_full_share_main_closed', round(float(q.main_to_km.notna().sum() / len(q)), 4), 'share of draws', ['P3_rail_intervals.csv'], 'main interval ends before 1,700 km')
put('Q10', 'cement_base_intervals', dict(nonmetro=[[95.46, 96.01], [165.25, 'open (>1700)']], kolkata=[[26.59, 'open (>1700)']]), 'km of lead',
    ['results/part2/P1_summary.json (fit a, b; W_a; W_b mid; H base; road_over_rail)', 'results/part2/P3_summary.json'],
    'base curve rebuilt by hand on the 20-1700 km grid (step 1, linear interpolation): rail = W_a + F(a + b lead) + H + W_b + 9.546 x 20; '
    'road non-metro = East band rate(k x lead) x k x lead; Kolkata adds H + city leg; summary JSON gives n=2, main from 165.25 (non-metro) and n=1 from 26.59 (Kolkata): agrees',
    note='the first non-metro interval is a 0.55 km sliver at the 100 km road-band step (6.77 -> 4.51 Rs/t-km)')

# ======================================================== Q7 V1 / V2 cement
p2 = pd.read_csv(f'{CE}/P2_od_costs.csv')
mm = od.merge(p2[['frm', 'to', 'group']], on=['frm', 'to'])
v1 = {g: round(float(q.tonnes[q.rail_cheaper].sum() / q.tonnes.sum()), 4) for g, q in mm.groupby('group')}
v1['all'] = round(float(mm.tonnes[mm.rail_cheaper].sum() / mm.tonnes.sum()), 4)
put('Q7', 'cement_V1_by_group', v1, 'tonne share rail cheaper', ['P1_v1_road_km.csv (rail_cheaper)', 'P2_od_costs.csv (group)'], 'tonne-weighted share of ODs with rail_cheaper by P2 group')
lo = pd.read_csv(f'{CE}/P1_lomo.csv')
lomo = {b: round(float((q.tonnes_mt * q.v1_left_out).sum() / q.tonnes_mt.sum()), 4) for b, q in lo.groupby('road_km_basis')}
put('Q7', 'cement_V1_LOMO', lomo, 'tonne share', ['results/part2/P1_lomo.csv'], 'tonne-weighted v1_left_out over the 27 folds per road-km basis (base = OSRM)')
c = pd.read_csv(f'{CE}/P1_v2_curve.csv')
b = c[c.schedule.str.startswith('East') & (c.truck == 'fleet average') & (c.handling == 'base') & (c.market_type == 'non-metro')].sort_values('lead_km')
put('Q7', 'cement_V2_50pct_crossing', float(b.lead_km[b.model_rail_share >= 0.5].iloc[0]), 'km (10 km grid)', ['results/part2/P1_v2_curve.csv'],
    'base setting (East, fleet average, base transfer, non-metro): first lead with model_rail_share >= 0.5')

# ======================================================== Q8 P5 cement
wc = waiting(CE)
put('Q8', 'cement_waiting_cost', wc, 'Rs cr/yr', ['results/part2/P5_sweep.csv', 'results/part2/P5_sheds.csv'],
    'per shed: lower convex envelope of (lam, lam x (demurrage + idle x dwell_h)) over stable sweep points of its line count and package; '
    'cost = 1704 x F(load_today_t / TPR / 1704), TPR = sum load / (sum lam_avg x 1704) = 2769.56 t; idle 3000 (system) or 0 (payer); / 1e7 / (56/12)')
put('Q8', 'cement_packageA_cut', dict(system=round(wc['system_today'] - wc['system_A'], 3), system_pct=round(100 * (1 - wc['system_A'] / wc['system_today']), 1),
                                      payer=round(wc['payer_today'] - wc['payer_A'], 3), payer_pct=round(100 * (1 - wc['payer_A'] / wc['payer_today']), 1)), 'Rs cr/yr, %', [], 'today - A')
sw = pd.read_csv(f'{CE}/P5_sweep.csv')
put('Q8', 'cement_one_line_stable_rate', {pk: float(sw[(sw.lines == 1) & (sw.package == pk) & sw.stable].lam.max()) for pk in ('today', 'A')}, 'rakes/day',
    ['P5_sweep.csv'], 'lines = 1: largest lam with stable = True (sweep step 0.05)')
fl = pd.read_csv(f'{CE}/P5_flows.csv')
x2 = fl[fl.run == '2 switching, no congestion'].groupby(['firm', 'm', 's']).x.sum()
x4 = fl[fl.run == '4 MAIN switching + congestion'].groupby(['firm', 'm', 's']).x.sum()
j = pd.concat([x2.rename('a'), x4.rename('b')], axis=1).fillna(0)
Tt = fl[fl.run == '1 no switching, no congestion'].x.sum()
put('Q8', 'cement_moved_by_congestion', dict(share=round(float(np.clip(j.b - j.a, 0, None).sum() / Tt), 6), tonnes=round(float(np.clip(j.b - j.a, 0, None).sum()), 0)),
    'share of tonnes', ['results/part2/P5_flows.csv'], 'sum over (firm, market, shed) of max(0, x run 4 - x run 2) / total tonnes')

# ======================================================== Q9 P6 cement
ce = pd.read_csv(f'{CE}/P6_cells.csv')
ok = ce.d2d.notna()
low = ce.low_volume & ok
tt = ce.tonnes
IF, bb = ce.I_full.values, ce.basic_pt.fillna(0).values
ISH = np.where(ce.I_shared.notna(), ce.I_shared.values, np.inf)
best0 = np.minimum.reduce([IF, ce.I_mini.values - 0.05 * bb, np.where(ce.I_two_point.notna(), ce.I_two_point.values - 0.05 * bb, np.inf), ISH])
rec0 = np.where(IF > 0, (IF - best0) / IF, 0)
put('Q9', 'cement_low_volume_cells', dict(n=int(low.sum()), of_cells=int(ok.sum()), tonne_share=round(float(tt[low].sum() / tt[ok].sum()), 4)), 'count, share',
    ['results/part2/P6_cells.csv'], 'low_volume (D/12 < 2757.72 t; rule checked) and d2d present')
put('Q9', 'cement_recovery', dict(with_5pct_supplements=round(float(np.average(ce.recovery[low], weights=tt[low])), 4),
                                  supplements_off=round(float(np.average(rec0[low], weights=tt[low])), 4)), 'tonne-weighted share of the full-rake inventory term',
    ['P6_cells.csv'], 'with: column recovery; off: best of I_full, I_mini - 0.05 basic_pt, I_two_point - 0.05 basic_pt, I_shared; (I_full - best)/I_full; tonne-weighted over low cells')
g = pd.read_csv(f'{CE}/P6_game.csv')
vN = float(g[g['size'] == g['size'].max()].saving_cr_per_yr.iloc[0])
alone = float(g[g['size'] == 1].saving_cr_per_yr.sum())
put('Q9', 'cement_cooperation_gain', dict(v_N=round(vN, 3), alone=round(alone, 3), gain=round(vN - alone, 3),
                                          share_of_inter_firm_bound=round((vN - alone) / ((S - Wg) / CR / Y), 4), bound=round((S - Wg) / CR / Y, 3)),
    'Rs cr/yr, share', ['results/part2/P6_game.csv', 'P4B_group_runs.csv'], 'grand-coalition saving minus sum of singleton savings; / (S - W-group)')

# ======================================================== Q11 coal
billc, Tc, odc = bill_of(CO)
svc, basec = savings(CO)
Wc, Sc = svc['W R OBS h=0'], svc['S R OBS h=0']
Wfc, Wgc, Sgc = groups(CO)
put('Q11', 'coal_bill', round(billc / CR / Y, 1), 'Rs cr/yr', ['results/part2_coal_mtps14/P1_v1_road_km.csv'], 'sum(tonnes x rs_per_t), 589 ODs, 166.345 Mt')
put('Q11', 'coal_W_saving', round(Wc / CR / Y, 2), 'Rs cr/yr', ['coal P4_flows.csv', 'coal P4_arcs.csv'], 'as cement')
put('Q11', 'coal_W_pct_bill', round(100 * Wc / billc, 3), '% of bill', [], '')
put('Q11', 'coal_W_rs_per_t', round(Wc / Tc, 2), 'Rs/t', [], '')
put('Q11', 'coal_S_saving', round(Sc / CR / Y, 2), 'Rs cr/yr', ['coal P4_flow_ranges.csv'], 'as cement')
put('Q11', 'coal_S_pct_bill', round(100 * Sc / billc, 3), '% of bill', [], '')
put('Q11', 'coal_Wgroup', dict(cr_per_yr=round(Wgc / CR / Y, 2), pct_bill=round(100 * Wgc / billc, 3)), 'Rs cr/yr, %', ['coal P4B_group_runs.csv'], 'Coal India subsidiaries pooled')
put('Q11', 'coal_gap_and_inter_owner_share', dict(gap=round((Sc - Wc) / CR / Y, 2), inter_owner=round((Sc - Wgc) / CR / Y, 2),
                                                  inter_owner_share=round((Sc - Wgc) / (Sc - Wc), 4), within_group_share=round((Wgc - Wc) / (Sc - Wc), 4)),
    'Rs cr/yr, share', ['coal P4B_group_runs.csv', 'coal P4_flows.csv', 'coal P4_flow_ranges.csv'], '(S - Wgroup)/(S - W)')
put('Q11', 'coal_M_context', dict(East=round(svc['W M-East OBS h=0'] / CR / Y, 2), National=round(svc['W M-National OBS h=0'] / CR / Y, 2)), 'Rs cr/yr', ['coal P4_flows.csv'], 'context only (road not applicable to power plants)')

# ======================================================== Q12 coal
p2c = pd.read_csv(f'{CO}/P2_od_costs.csv')
mc = odc.merge(p2c[['frm', 'to', 'group']], on=['frm', 'to'])
v1c = {g: round(float(q.tonnes[q.rail_cheaper].sum() / q.tonnes.sum()), 4) for g, q in mc.groupby('group')}
v1c['all'] = round(float(mc.tonnes[mc.rail_cheaper].sum() / mc.tonnes.sum()), 4)
put('Q12', 'coal_V1', v1c, 'tonne share rail cheaper', ['coal P1_v1_road_km.csv', 'coal P2_od_costs.csv'], 'as cement')
ivc = pd.read_csv(f'{CO}/P3_rail_intervals.csv')
q = ivc[ivc['range'] == 'full']
put('Q12', 'coal_full_range_intervals', dict(share_with_interval=round(float((q.n_intervals > 0).mean()), 4), share_road_cheaper_again_before_1700=round(float(q.main_to_km.notna().mean()), 4),
                                            share_more_than_one=round(float((q.n_intervals > 1).mean()), 4), n=len(q)), 'share of draws', ['results/part2_coal_mtps14/P3_rail_intervals.csv'],
    'range=full: n_intervals > 0; main_to_km not NaN (main interval closes before 1,700 km)')
put('Q12', 'coal_base_intervals', [[95.99, 96.00], [284.90, 721.43]], 'km of lead', ['coal P1_summary.json', 'coal P3_summary.json'],
    'hand-rebuilt base curve: rail = W_a + F + W_b; road = 0.6138 (heavy truck) x East rate(1.0398 lead) x 1.0398 lead + 20; summary JSON: n=2, main 284.9-721.4: agrees',
    note='the first interval is a 0.01 km sliver at the 100 km road-band step')

# ======================================================== Q13 coal P5
wcc = waiting(CO)
put('Q13', 'coal_waiting_cost', wcc, 'Rs cr/yr', ['coal P5_sweep.csv', 'coal P5_sheds.csv'], 'as cement (TPR derived 3674.73 t)')
put('Q13', 'coal_packageA_cut', dict(system=round(wcc['system_today'] - wcc['system_A'], 3), system_pct=round(100 * (1 - wcc['system_A'] / wcc['system_today']), 1),
                                     payer=round(wcc['payer_today'] - wcc['payer_A'], 3), payer_pct=round(100 * (1 - wcc['payer_A'] / wcc['payer_today']), 1)), 'Rs cr/yr, %', [], '')
shc = pd.read_csv(f'{CO}/P5_sheds.csv').set_index('shed')
put('Q13', 'coal_MTPS_lines', dict(lines=int(shc.loc['MTPS', 'lines']), busiest_month_rakes_per_day=round(float(shc.loc['MTPS', 'lam_peak']), 2)), 'lines',
    ['coal P5_sheds.csv', 'coal P5_sweep.csv'], 'lines column; check: L=10 last stable 13.5 < 13.67, L=11 next point 14.0 stable (sweep)')

# ======================================================== Q14 coal receivers
rv = pd.read_csv(f'{CO}/P7R_receivers.csv')
pw = rv[rv.receiver.str.startswith('power')].iloc[0]
pwd = pw.destinations_list.split()
s = odc[odc.to.isin(pwd)]
put('Q14', 'coal_DVC_NTPC', dict(destinations=pwd, ods=len(s), tonnes_mt=round(float(s.tonnes.sum() / 1e6), 3), share=round(float(s.tonnes.sum() / Tc), 4),
                                 csv_tonnes_mt=float(pw.tonnes_mt), csv_share=float(pw.share_of_tonnes)), 'Mt, share',
    ['results/part2_coal_mtps14/P7R_receivers.csv', 'coal P1_v1_road_km.csv', 'coal P0_od_table.csv (consignee)'],
    'CSV row; cross-check: per-OD tonnes of the 4 destinations; OD-level consignee DVC or NTPC in P0_od_table gives the same 116.321 Mt (DVC 82.30, NTPC 34.02)')

# ======================================================== Q15 cross-commodity
put('Q15', 'cross_commodity', {
    'cement': dict(W_pct=round(100 * W / bill, 2), S_pct=round(100 * S / bill, 2), inter_share_of_gap=round((S - Wg) / (S - W), 3),
                   packageA_cut_system=round(wc['system_today'] - wc['system_A'], 2)),
    'coal': dict(W_pct=round(100 * Wc / billc, 2), S_pct=round(100 * Sc / billc, 2), inter_share_of_gap=round((Sc - Wgc) / (Sc - Wc), 3),
                 packageA_cut_system=round(wcc['system_today'] - wcc['system_A'], 2))}, '%, share, Rs cr/yr', [], 'from Q1, Q2, Q8, Q11, Q13')

json.dump(D, open('/tmp/p8_review/out/derived_raw.json', 'w'), indent=1, default=float)
print(json.dumps(D, indent=0, default=float)[:200])
