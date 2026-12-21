# P8 independent review (as delivered by the reviewing agent, 21-Dec-2026)

Kept as it came (docs/P8_PREREGISTRATION.md section 2). The agent read a read-only snapshot of main at 31a2b38 under
/tmp/p8_review/repo; its scripts and derived values are in `results/p8/review/` (paths inside them point to that
snapshot). Answers to each mismatch: section 6 of the pre-registration.

---

# P8 independent review: key numbers re-derived from the result files

Snapshot: `/tmp/p8_review/repo` (commit 31a2b38), read only. Phase 1 was blind: `README.md` and `docs/` were not opened
until `derived.json` was written. Scripts: `/tmp/p8_review/out/derive.py`, `p5_wait.py`, `be_base.py`, `iv_draws.py`.
The pipeline was not re-run.

Conventions: Rs cr/yr = Rs / 1e7 / (56/12). Bill = sum(tonnes x rs_per_t) over the case ODs in `P1_v1_road_km.csv`.
Savings use the P2 base rail cost `c_R` from `P4_arcs.csv`. Paths are relative to `results/part2/` (cement) or
`results/part2_coal_mtps14/` (coal).

## (a) Derived quantities

| Id | Quantity | Value | Unit | Source file(s) | Method |
|---|---|---|---|---|---|
| Q1 | cement rail freight bill | 431.66 (2,014.39 over 56 mo) | Rs cr/yr | P1_v1_road_km.csv | sum tonnes x rs_per_t, 427 ODs, 26.905 Mt |
| Q1 | cement main-run saving (W,R,OBS,h=0) | 12.49 | Rs cr/yr | P4_flows.csv, P4_arcs.csv | sum(tonnes_today x c_R) - sum(tonnes_opt x cost_rs_t), run "W R OBS h=0" |
| Q1 | ditto, % of bill / Rs/t / % of door-to-door | 2.893 % / 21.66 / 1.852 % | | same | saving / bill; / 26.905 Mt; / today cost 3,147.77 cr |
| Q1 | cement system-wide saving (S,R,OBS,h=0) | 37.94 = 8.790 % of bill (65.81 Rs/t) | Rs cr/yr | P4_flow_ranges.csv | run "S R OBS h=0": sum(x0 x c_R) - sum(x_opt x c_R) |
| Q2 | cement within-group saving (P4b) | 15.128 = 3.505 % (26.24 Rs/t) | Rs cr/yr | P4B_group_runs.csv | cost R row, W_group_cr / 4.667 |
| Q2 | gap S - W | 25.453 = 5.897 % of bill | Rs cr/yr | as above | S - W |
| Q2 | inter-firm part S - W-group / share of gap | 22.814 / 0.8963 (within-group 2.639 = 0.1037) | Rs cr/yr, share | P4B_group_runs.csv + above | (S - Wg)/(S - W); G/S = 0.671 |
| Q3 | min Kendall tau, fit-based (P4) | 0.6348 (p10 0.6348, p50 0.6999, p90 0.9592) | tau-b | P4_markets.csv | W R h=0 market saving_cr, OBS vs EST-*, 27 markets, scipy kendalltau |
| Q3 | min Kendall tau, tariff-based (P4b) | 0.6697 (0.6697 / 0.7979 / 0.9692) | tau-b | P4B_tariff_markets.csv | same |
| Q4 | within-firm rail-or-road (M) savings, OBS, h=0 | East 28.13 (6.52 %), National 38.44 (8.90 %); road 5.63 / 10.12 Mt | Rs cr/yr | P4_flows.csv | as Q1 for runs "W M-East/M-National OBS h=0" |
| Q5 | ends P5/P50/P95, full range | 325.69 / 412.04 / 509.35 | Rs/t | P3_draws.csv | range=full, group=all, quantiles of `ends` |
| Q5 | tonne-weighted rail freight | 748.71 (wq p25/p50/p75 443.0 / 538.8 / 984.8) | Rs/t | P1_v1_road_km.csv | weighted mean of rs_per_t |
| Q5 | robust-C1 share inner / full | 0.1598 / 0.1299 | share of t | P3_draws.csv, P3_od_robustness.csv | per OD share of draws with ends >= F (recomputed; = c1_share_draws_*), >= 0.80 |
| Q5 | robust-C1 with 80 % line moved +/- 1.96 se | inner 0.1440-0.1755 (0.17547); full 0.1298-0.1303 | share | P3_od_robustness.csv | thresholds 0.8 -/+ 0.01753 |
| Q6 | C2, run seed 20261220 (full) | 250-700 km 0.5145, 95 % MC 0.4926-0.5364; < 200 km 0.193; median 261.2 km | share, km | P3_draws.csv | be_nonmetro_km of 2,000 draws; p +/- 1.96 sqrt(p(1-p)/2000) |
| Q6 | C2, declared seed 20261219 (full) | 0.538, 95 % MC 0.5161-0.5599; < 200 km 0.197; median 266.7 km | share, km | P3_c2_seed_check.csv | same |
| Q7 | V1 (P1 v9) by group | Kolkata 0.9954; non-metro >= 300 km 1.0000; < 300 km 0.5856; all 0.8453 | tonne share | P1_v1_road_km.csv + P2_od_costs.csv (group) | tonne share of ODs with rail_cheaper |
| Q7 | V1 leave-one-market-out | 0.8453 (base, OSRM basis); 0.9301 (pair basis) | tonne share | P1_lomo.csv | tonne-weighted v1_left_out over 27 folds |
| Q7 | V2 model 50 % crossing | 170 km | km (10-km grid) | P1_v2_curve.csv | East, fleet average, base transfer, non-metro: first lead with share >= 0.5 |
| Q8 | waiting cost at 27 sheds, system view | today 24.934, package A 13.437 (cut 11.497 = 46.1 %) | Rs cr/yr | P5_sweep.csv, P5_sheds.csv | convex envelope of lam x (demurrage + 3000 x dwell_h) per shed's line count; 1704 x F(load/TPR/1704); TPR 2769.56 |
| Q8 | waiting cost, payer view | today 11.821, A 4.204 (cut 7.617 = 64.4 %) | Rs cr/yr | same | idle cost 0 |
| Q8 | stable rate, one line | today 0.85, package A 1.40 | rakes/day | P5_sweep.csv | lines=1, largest stable lam |
| Q8 | tonnes moved by congestion (run 4 vs run 2) | 0.00011 (2,961 t) | share | P5_flows.csv | sum max(0, x4 - x2) by firm, market, shed / 26.905 Mt |
| Q9 | low-volume cells | 145 of 195; 0.2149 of tonnes | count, share | P6_cells.csv | low_volume and d2d present (D/12 < 2,757.72 t checked) |
| Q9 | recovery by best smaller lot | 0.2163 with 5 % supplements; 0.4932 without | tonne-weighted | P6_cells.csv | column recovery; supplements off rebuilt from I_* minus 0.05 basic_pt |
| Q9 | cooperation gain | v(N) 37.942 - alone 18.074 = 19.869; 0.8709 of the 22.814 bound | Rs cr/yr, share | P6_game.csv, P4B_group_runs.csv | grand coalition minus sum of singletons |
| Q10 | cement base rail-cheaper intervals | non-metro [95.46, 96.01] and [165.25, >1700); Kolkata [26.59, >1700) | km | P1_summary.json inputs (rebuilt by hand); P3_summary.json | base curve on 20-1700 km grid; summary gives n=2/main 165.25 and n=1/26.59: agrees |
| Q10 | share of full-range draws with > 1 interval | non-metro 0.759 (0.671 ignoring intervals < 5 km); Kolkata 0.000 | share | P3_rail_intervals.csv | mean(n_intervals > 1); per-draw curves rebuilt: n_intervals agree 2000/2000 |
| Q11 | coal rail bill | 2,216.4 (166.345 Mt, 589 ODs) | Rs cr/yr | P1_v1_road_km.csv (coal) | as Q1 |
| Q11 | coal within-owner saving | 51.94 = 2.344 % = 14.57 Rs/t | Rs cr/yr | P4_flows.csv, P4_arcs.csv (coal) | as Q1 |
| Q11 | coal system-wide saving | 175.29 = 7.909 % | Rs cr/yr | P4_flow_ranges.csv (coal) | as Q1 |
| Q11 | coal Coal-India-pooled W-group; gap; inter-owner share | 73.23 (3.304 %); gap 123.35; inter-owner 102.05 = 0.8274 of gap | Rs cr/yr, share | P4B_group_runs.csv (coal) | as Q2 |
| Q12 | coal V1 | all 0.2432; lead >= 300 km 0.6875; < 300 km 0.0570 | tonne share | P1_v1_road_km.csv, P2_od_costs.csv (coal) | as Q7 |
| Q12 | coal base rail-cheaper intervals | [95.99, 96.00] and [284.90, 721.43] | km | coal P1_summary.json (rebuilt by hand), P2/P3_summary.json | heavy truck 0.6138 x East rate x 1.0398 lead + 20 Rs/t vs W_a + F + W_b; summary main 284.9-721.4: agrees |
| Q12 | coal full range: share with an interval / road cheaper again before 1,700 km / > 1 interval | 0.378 / 0.378 / 0.1435 | share | P3_rail_intervals.csv (coal) | n_intervals > 0; main_to_km not NaN |
| Q13 | coal waiting cost at 14 destinations | system 99.883 -> 43.012 (cut 56.871 = 56.9 %); payer 54.058 -> 13.763 (cut 40.295) | Rs cr/yr | P5_sweep.csv, P5_sheds.csv (coal) | as Q8; TPR 3674.73 |
| Q13 | lines for MTPS busiest month | 11 (busiest month 13.67 rakes/day) | lines | P5_sheds.csv, P5_sweep.csv (coal) | L=10 last stable 13.5 < 13.67; L=11 stable at 14.0 |
| Q14 | coal DVC / NTPC destinations | DGTP, DSTP, FSTP, MTPS: 273 ODs, 116.321 Mt = 0.6993 | Mt, share | P7R_receivers.csv; cross-check P1_v1_road_km.csv + P0_od_table.csv | OD tonnes of the 4 destinations; OD-level consignee DVC (82.30) + NTPC (34.02) gives the same 116.321 Mt |
| Q15 | cross-commodity | cement W 2.89 %, S 8.79 %, inter-firm 0.896 of gap, package A cut 11.50; coal 2.34 %, 7.91 %, 0.827, 56.87 | %, share, Rs cr/yr | from Q1, Q2, Q8, Q11, Q13 | |

## (b) Mismatches

| # | Document | Line / section | Claimed text | My value | Why it is a mismatch |
|---|---|---|---|---|---|
| 1 | docs/PROCEDURE.md | l. 54-55, Step 4 | "rail cheaper robustly for 100 % of Kolkata tonnes, 92 % of non-metro >= 300 km tonnes and only 44 % of non-metro < 300 km tonnes" | rail cheaper in >= 80 % of full-range draws: Kolkata 99.5 %, >= 300 km 92.4 %, < 300 km **17.1 %** (P3_od_robustness.csv, rail_cheaper_share_full) | Wrong definition. 100 / 92 / 44 % is the share whose **base verdict (rail or road)** holds in >= 80 % of draws (`verdict_robust_share`), as README l. 152-154 states it correctly. In the < 300 km group 27.5 % of tonnes are robustly road-cheaper, so "rail cheaper robustly for 44 %" overstates rail by 2.6x. |
| 2 | docs/PROCEDURE.md | l. 128-129, Step 9 item 1 | package A at the goods sheds is "the largest and surest saving found so far (step 7)" | cement: package A cut 11.50 Rs cr/yr < within-firm re-assignment 12.49 < P5 main 15.00 < cooperation 19.87 < system-wide 37.94 | The wording misstates the ranking. For cement, package A is not the largest saving found. Coal: 56.87 > 51.94 (within-owner) but < 175.29 (system-wide). |
| 3 | docs/P3_DESIGN.md | l. 174-175, correction of 21-Dec | "moves the robust-C1 share to 14.4-17.6 % (inner)" | 14.40-17.55 % (0.14396-0.17547) | Upper end differs by 0.05 points, more than half a unit of the last digit. Comes from rounding twice (summary 0.1755, then 17.6). Minor. |
| 4 | docs/PROCEDURE.md | l. 120-121, Step 8 (outside Q1-Q15) | "saves about Rs 3.9 cr/yr of real stock cost" | real small-lot inventory 3.847 (rounds to 3.8); 3.859 is the real **total**, which includes 0.012 of mode shift (P6_transfers_vs_real.csv) | "Stock cost" is the 3.85 item. 3.9 is the total. The difference is 0.053. Minor. |
| 5 | README.md | l. 122 (outside Q1-Q15) | Part II checks "6 for layer P2, 8 for layer P3" (sum 107) | verify_part2.log (cement): P2 7/7, P3 9/9, 109 PASS lines | The count is stale. P7R R3 added one check each to P2 and P3, and P7R §1 and §6 give 107 -> 109. |

## (b2) Wording and definition notes (not counted as mismatches)

| Document | Where | Text | Note |
|---|---|---|---|
| docs/PROCEDURE.md l. 35-36; docs/P7R_PREREGISTRATION.md l. 109 | coal Step 2 / §6 | "rail is cheaper than direct road only from 285 to 721 km" | The cited field (`P2_summary.json` c2.rail_cheaper_intervals_km) lists [[96, 96], [285, 721]], and the base has n_intervals = 2. The 96 km touch is zero-width (a band-seam artefact, acknowledged in P7R l. 100). The word "only" omits it. |
| README.md l. 159; docs/P4_PREREGISTRATION.md l. 264 | P4 framing | "two-thirds of that needs inter-firm swaps" / "Two-thirds of the system-wide saving (G/S 0.67) needs swaps between firms" | 0.671 is about two-thirds, but only with firm = consignor code. Under P4b, 10.4 % of G is within one corporate group. Between independent groups the share is (S - Wg)/S = 60.1 % of S. The cross-commodity table uses a different base: 89.6 % **of the gap**. Readers can mix the two bases (S and gap). |
| docs/PROCEDURE.md l. 3, 143; docs/P7R_PREREGISTRATION.md l. 113 | coal case | "14 coal plants" / "9 of 14 plants" | The count 14 is right. P7R §3 itself says the 14 destinations include "the multi-consignee goods shed at DGR", and the input title says "14 destinations". |
| docs/P7R_PREREGISTRATION.md l. 59-60 | §3 | MTPS "about 33,400 t a day on average (DERIVED, x 3,674.7 t per rake-equivalent)" | The stated method gives 33,375. MTPS's own tonnes give 55.555 Mt / 1,704 d = 32,600 t/day. The pooled t per rake-equivalent overstates MTPS by 2.4 %. |
| docs/PROCEDURE.md l. 148-151; P7R l. 122-127 | cross-commodity table | 2.9 / 2.34; 8.8 / 7.91; 89.6 / 82.7; 11.5 / 56.9 (56.87) | All match. Mixed precision (cement 1 decimal, coal 2) is presentation only. |
| README.md (Part II section) | P7 | only P7 step A is described | P7 step B / P7R coal results (Q11-Q14) are not in README. This is an omission, not a wrong number. |

**Claims checked and matching** (to the shown digits, same definition):
- **README**:
  - l. 140: V2 at 170 km.
  - l. 141: 55 % near parity.
  - l. 148-154: 326-509 and 749; 51.45 % (49.3-53.6) and 53.8 % (51.6-56.0); 261-267 km; 100 / 92 / 44 % verdict-robust.
  - l. 157-163: 12.5 cr/yr, 21.7/t, 2.9 %, 431.7, 1.9 %; 8.8 %, 65.8/t; 194 t; 28-38 cr/yr; tau 0.63.
  - l. 166-170: 25.5, 2.6 (10 %), 22.8; MAPE 5.35 vs 5.96 (tonne-weighted); tau 0.67.
  - l. 174-178: 0.01 %; 2.5 cr/yr, 91 %; 24.9 -> 13.4, 11.5, 12.5-15.
  - l. 179-185: 145 cells, 21.5 %, 12 %, 22 %, 49 %, 19.9 (87 %), 38.7, 0.7.
- **PROCEDURE**:
  - l. 23-24: 26.9 Mt, 66 origins, 24 codes, 427 ODs.
  - l. 32-33: 326 / 412 / 509, 749.
  - l. 45-47: 69.9 %, 9.08.
  - l. 56: median 261.
  - l. 64-71: 431.7; 12.5, 2.9 %, 21.7; 15.1, 3.5 %; tau 0.670; coal 2,216.4, 51.94, 2.34 %, 7.91 %.
  - l. 79-82: 2.5, 91 %, 7-8 km, 3 km, Rs 24-110/t, 21 %, 34-35 %.
  - l. 90: about 12 rakes/day with one loco.
  - l. 93-99: 0.011 %; 24.9 -> 13.4, 11.5, 12.5-15, 11.8 -> 4.2, 0.85 -> 1.40; coal 99.9 -> 43.0, 54.1 -> 13.8, 51.9.
  - l. 117-125: 145 of 195, 21.5 %, 4-16 %, 7-27 %, 49 %, 5.0, 38.7, 0.7, 165 -> 156 km, 19.9.
  - l. 143: 166.3 Mt.
  - l. 148-151: table.
- **P3_DESIGN**:
  - l. 140: 0.0012.
  - l. 159-160: table.
  - l. 165: 261-267.
  - l. 170-175: 326 / 412 / 509, 749, 539, 54-89 %, 14.4, 13.0.
- **P4_PREREGISTRATION**:
  - l. 18-26: 17,601 RRs, 26.905 Mt, 66, 24, 195; 2,014.4 and 431.7.
  - l. 56-57: arc counts 505 / 458 / 47 / 427 / +309 / +592; k_r 1.282, 1.151-1.687.
  - l. 106: Rs 4.3 cr/yr.
  - l. 204: 674.5.
  - l. 207-212: table.
  - l. 216-223: Rs 31; 194 t, 78-190 t; 8.85 Mt, 121 / 239 arcs; 20.27 Mt; 10.29 (5.13 / 5.16).
  - l. 228: R2 0.986, 592.
  - l. 242-243: 1.51, 0.66.
  - l. 264: G/S 0.67.
- **P4B_PREREGISTRATION**:
  - l. 47: 25.45.
  - l. 144-152: D1 table and units: 26.2/t, 3.50 %, 21.7/t, 2.89 %, 39.6/t, 5.29 %, by-group split.
  - l. 158-176: m_w, s_o; V-T2 table; 592, 6 / 28 arcs; re-run table with taus.
- **P5_PREREGISTRATION**:
  - l. 164-169: 350 t/h, 17.06 h; lines; 0.85 / 1.40 / 2.10 / 3.15; 16.9 / 11.7 h; 1.27 / 1.75.
  - l. 175-179: runs table.
  - l. 181-189: 24.9 / 11.8 / 13.4; 1.06 Mt; 0.22 vs 2.5; 14.70, 14.95 / 15.05, 40.85 (37.94); 0.011 % (0.008 %); HHI 0.0920.
  - l. 194: 26 of 27, BT at 0.002.
  - l. 199: 148 of 150 (recomputed).
  - l. 209-217: 2.512, 0.217, 2.295 (91.4 %), 0.710 (28.3 %); 35 % / 34 %, 56-60 Rs/t.
- **P6_PREREGISTRATION**:
  - l. 9: 22.8.
  - l. 16: 145 of 195, 21.5 %.
  - l. 148-158: 125.5/t, 11.9 %, 82.4 %, 96 %, 1.6x; 21.6 %; 77 / 48 / 16 / 4; 14.3-28.4 %, 20.1 %, 49.3 %; 53.4 % vs 32.1 %.
  - l. 161-166: 37.94, 18.07, 19.87, 87.1 %, 22.81; 57; Shapley 1.8-6.9 %, EPM 2.3-3.6 %, 1.27 points, 0.93.
  - l. 172-180: tariff table; +3.7 %, +0.5 %; 20.7 / 51.7 / 103.5.
  - l. 206-211: L1 table; 0.8x.
  - l. 228-232: L2 table; 49.3 %.
- **P7R_PREREGISTRATION**:
  - l. 19: 12 lines, 14.0, 13.67.
  - l. 23: Rs 30.89, Rs 109.62.
  - l. 41: 95, 96, 165 km.
  - l. 53-54: 116.3 Mt, 69.9 %, 166.34 Mt.
  - l. 59: 9.08, 13.67.
  - l. 65: 50.0 Mt.
  - l. 69-70: 2.9 / 2.34, 89.6 / 82.7.
  - l. 100: 96-96, 285-721.
  - l. 104-118: all values.
  - l. 122-127: table.

## (c) Quantities that could not be derived from a primary file

- **None outright.**
- **Base rail-cheaper intervals (Q10, Q12):** `P3_summary.json` / `P2_summary.json` hold only the interval count and the main interval, and no CSV holds the base curve. I rebuilt the curve by hand from inputs taken from `P1_summary.json` (fit a, b; W_a; W_b mid; H; road/rail factor) and the band rates in `inputs/*.json`. The rebuild agrees with the summaries and also gives the minor intervals.
- **Tonnes per rake-equivalent (Q8, Q13):** this is only in `P5_summary.json`. I derived it from `P5_sheds.csv` as sum(load_today_t) / (sum(lam_avg) x 1704), which equals the summary value.
- **Q7 V1 by group, Q10 share with more than one interval, Q12 coal V1:** I derived these, but no claim document states them as numbers, so there was nothing to compare. README l. 138-140 states V1 pass/fail by group, and that agrees with 0.995 / 1.000 / 0.586 against the 0.80 line.

## (d) Internal consistency of the result files

- **Summaries against their CSVs:** every summary JSON and log value I checked against the CSV it summarises agrees to its shown digits, in both cases. Checked: P4 main, benchmark, gap and taus; P4b decomposition and taus; P3 C1, C2 by seed and interval shares; P5 waiting costs, C4 and lines; P6 cells, recovery and game; P1 group V1; P7R receivers.
- **`P4B_group_runs.csv` against P4 flows:** W and S differ by Rs 0.8 and Rs 3.4 in total, which is CSV rounding.
- **Coal tau of 1.0 is structural:** in coal P4, the EST arc sets add **0 within-firm arcs** (`P4_summary.json` data.arcs.*.within_firm_est = 0). So the W runs under EST-p10/p50/p90 are the same LP as OBS, and the coal min Kendall tau of 1.0 (C3 "SUPPORTED") is not a robustness result.
- **top5_share is above 1** in both cases (cement 2.446, coal 1.246) because some markets have negative savings. The C3 test "top-5 markets carry >= 50 % of the saving" is therefore passed trivially.
- **Coal P5:**
  - Calibration lands outside the E23 band: 12.59 h against 14.57-18.67 h (`in_band` = False). Validation: 9 of 14 destinations within the 95 % interval, against 26 of 27 for cement. The waiting-cost cut of 56.87 Rs cr/yr rests on this profile and on the ASSUMED 2 locos.
  - The input-file note says the 2-loco diagnostic kept 12 lines stable at 14.0 rakes/day, but the run picked 11 lines for MTPS. This is consistent with the rule (P5_sweep: L = 11 is stable at 14.0 and 15.0).
- **Coal P4 range LPs** needed the DV-P7-1 retries: 74 solves without presolve, 1 at tolerance 1e-7. The coal M-East and M-National optima are not unique (max flow range about 4.05 Mt). Cement's "unique in practice" statement (194 t) holds for cement only.
- **The "more than one interval" counts include band-seam slivers:**
  - Base cement non-metro: 95.46-96.01 km. Base coal: 95.99-96.00 km.
  - Cement full-range share with more than one interval is 0.759, or 0.671 if intervals narrower than 5 km are ignored. Coal: 0.1435 against 0.1115.
- **Two different "bills" in the result files:** `P0_od_table.csv` freight_rs over the 427 cement station pairs gives Rs 461.1 cr/yr on 28.09 Mt, because it includes every commodity on those pairs. The case bill uses cement rows only: 431.66 cr/yr on 26.905 Mt. This is consistent, but it is a trap for anyone quoting a "bill" from P0.
- **MTPS tonnes per day:** register tonnes give 32,600 t/day; rake-equivalents x the pooled tonnes per rake give 33,375 t/day (see b2).
