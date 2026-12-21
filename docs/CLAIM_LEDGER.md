# Claim ledger: final summary (P8, 21-Dec-2026)

The conclusions of MTP Part II, one line each: every claim with its pre-registered test, its evidence and its
confidence; every finding with its evidence and its main limit. The dated history of every claim (versions 1-23) is the project ledger; the pre-registrations in `docs/`
hold the frozen rules. Cement = Eastern Railway (ER) cement to 27 goods sheds (`results/part2/`); coal = 14 ER coal
destinations (`results/part2_coal_mtps14/`). Money in Rs crore per year (cr/yr).

**Labels.** Claims: **PROVEN** (its pre-registered test passed), **WEAKENED**, **DROPPED** or **BORDERLINE**, as its
rule says. Findings: **FINDING** (rests on register, rule or cited inputs only), **DIRECTION** (touches an ASSUMED
input, so it is a ranking or direction, not an exact figure) or **ARTEFACT** (an effect of the estimation, not of
logistics).

## Claims
| ID | Claim | Test (pre-registered) | Label | Evidence | Confidence; wrong if |
|---|---|---|---|---|---|
| C1 | For cement through goods sheds, the two ends (handling, waiting, last-mile truck) cost at least as much as the rail line haul for most tonnes | P3: share of tonnes with ends >= line haul in >= 80 % of draws; dropped if < 40 % | **DROPPED** | robust-C1 share 16.0 % (inner), 13.0 % (full); ends 326 / 412 / 509 Rs/t (P5 / P50 / P95) against a tonne-weighted rail freight of 749 Rs/t: rail freight dominates. `P3_summary.json` -> `c1` | high; wrong if the last mile were much longer than 10-30 km (E29) |
| C2 | Rail beats road only beyond a break-even lead of 250-700 km | P3: break-even in 250-700 km in > 50 % of draws, with the Monte Carlo 95 % interval beyond 50 % (DV1) | **BORDERLINE** | 51.45 % (interval 49.3-53.6 %) under the run seed, 53.8 % (51.6-56.0 %) under the declared seed; median 261-267 km. `P3_summary.json` -> `c2.by_seed` | medium; the two seeds give different labels |
| C3 | Re-assigning each firm's own origins saves money, concentrated in a few markets with a stable ranking | P4: saving >= 1 % of the bill, top-5 markets >= 50 %, min Kendall tau >= 0.7 | **WEAKENED** | Rs 12.49 cr/yr = 2.89 % of the Rs 431.7 cr/yr bill (Rs 21.7/t); top-5 share 2.45 (above 1 because some markets lose); min tau 0.670 with tariff-priced estimated routes (0.635 with the fit). `P4_summary.json`, `P4B_summary.json` | high for the total; the market ranking is not robust |
| C4 | Waiting at the receiving goods shed spreads the cost-optimal flow across sheds | P5: congestion moves >= 5 % of tonnes and the plan without it costs >= 1 % more; dropped if < 1 % and < 0.25 % | **DROPPED** | 0.011 % of tonnes move; the cost gap rounds to Rs 0.0000 cr/yr. `P5_summary.json` -> `c4` | high at today's volumes; wrong if traffic grew towards a shed's stable limit |
| C5 | For low-volume cells, full-rake lots add inventory cost; smaller or shared rakes recover most of it | P6: inventory term >= 5 % of door-to-door for >= half of the low-volume tonnes, best smaller lot recovers >= 50 %, grand coalition with a non-empty core | **WEAKENED** | 145 cells below one rake a month (21.5 % of tonnes): term 11.9 % of door-to-door (>= 5 % for 82.4 % of their tonnes); recovery 21.6 % under the 5 % supplements (49.3 % without); cooperation +Rs 19.87 cr/yr = 87.1 % of the inter-firm bound, core non-empty. `P6_summary.json` | medium; recovery would pass with dearer dealer holding or larger lots |
| G1 | The pipeline runs another commodity with no code change (strict form) | P7: empty code diff after the refactor and every generic check passing on coal | **DROPPED** (not met, on record) | one code change was needed (DV-P7-1); P5 stopped at MTPS. `docs/P7_PREREGISTRATION.md` section 10 | certain |
| G1-R | The pipeline runs another commodity with three declared fixes | P7R: only the fixes R1-R3, coal P0-P5 complete, every generic check passing, cement numbers unchanged | **PROVEN** | all conditions met; coal checks P0 28/28 ... P5 10/10 + 1 skipped. `docs/P7R_PREREGISTRATION.md` section 6 | high (mechanical conditions) |

## Findings
| ID | Finding | Label | Evidence | Limit |
|---|---|---|---|---|
| K1 | Part I's procedural package A (24/7 placement advice and release, digital release reporting) cuts the waiting cost at the 27 cement goods sheds from Rs 24.9 to 13.4 cr/yr (payer view Rs 11.8 -> 4.2), about the size of within-firm re-assignment (Rs 12.5 cr/yr) | **DIRECTION** | `P5_summary.json` -> `part1_link_waiting_cost` | ASSUMED rake idle cost Rs 3,000/h; profile calibrated, not validated |
| K2 | Across commodities the pattern repeats: within-firm / within-owner re-assignment is small (cement 2.9 %, coal 2.34 % of the rail bill); most of the system-wide gap needs cooperation between independent firms / owners (cement 89.6 %, coal 82.7 %); package A cuts waiting cost by as much as re-assignment saves (cement Rs 11.5 cr/yr, coal Rs 56.9 cr/yr) | **DIRECTION** | `P4_summary.json`, `P4B_summary.json`, `P5_summary.json` of both cases | today's origin tonnes as capacity; ASSUMED idle cost; for coal an ASSUMED loco count, a calibration outside the published band and 9 of 14 destinations validated |
| T1 | The IR class tariff is charged exactly: every rate-valid cement class-140A tonne at the slab rate (V-T1 = 1.0; coal class 145A 0.99945); the tariff predicts OD freight better than a fit (cement MAPE 5.35 % vs 5.96 %; coal 3.6 % vs 9.25 %) | **FINDING** | `P4B_summary.json` -> `tariff` (both cases) | route-specific charges (rebates, surcharges) are not in the slab |
| F2 | The Rs 2.5 cr/yr that switching cement goods sheds seemed to add | **ARTEFACT** | 91.4 % rests on estimated routes; the register shows SPGJ dearer than DKAE from all five common origins. `P5_summary.json` -> `f2` | real part Rs 0.22 cr/yr (charge differences) |
| F3 | Tariff concessions are mostly transfers: waiving the busy-season charge moves Rs 38.7 cr/yr from IR to cement shippers, waiving the 5 % supplements Rs 5.0 cr/yr | **FINDING** (transfer); real effects (about Rs 0.7 and 3.9 cr/yr) **DIRECTION** | `P6_summary.json`, `P6_transfers_vs_real.csv` | real effects rest on the rule of half and ASSUMED holding rates |
| S1 | The stabling charge applies to privately owned wagons only (Corrigendum 52), so in the payer's view a railway-owned cement rake queuing before placement is unpriced | **FINDING** | E38; `docs/P5_PREREGISTRATION.md` | rule as of 2024-25 |
| F1 | Below about 300 km in non-metro cement markets rail and road are near cost parity; the model's verdict fails revealed preference there (V1), so non-cost factors likely decide the mode | **DIRECTION** | `P1_summary.json`, `P3_summary.json` -> `groups` (base verdict robust for 44 % of those tonnes) | truck costs from survey ranges |
| R1 | For coal, rail is cheaper than direct road only from 285 to 721 km (plus a touch at 96 km, a seam between truck-rate bands); for the DVC and NTPC power stations (69.9 % of coal tonnes) road and V1 are NOT APPLICABLE: they receive rakes through track hoppers or wagon tipplers (CEA design criteria, E49) | **DIRECTION** (the window); **FINDING** (the scope) | `P2_summary.json` -> `c2.rail_cheaper_intervals_km`; `P7R_receivers.csv` | the model fuel supply agreement allows road lifting (E50), so contracts are not a basis |

## Limits across the results
- Origin capacity = the tonnes each firm loaded at each origin for these markets (the register shows no plant
  capacity); one period; no brand or grade (cement) and no GCV (coal) in the register.
- Truck costs come from published ranges (CostData survey, NCAER, TERI); road-only end handling for coal is ASSUMED.
- Terminal waiting rests on Part I's simulation, calibrated to a published band but not validated against siding
  time logs (awaited), and on an ASSUMED rake idle cost.
- Cooperation values are upper bounds: legal (competition law), contractual and grade limits are not modelled.
