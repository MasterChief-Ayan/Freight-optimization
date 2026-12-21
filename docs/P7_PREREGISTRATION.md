# P7 pre-registration: the same pipeline on a coal cluster ("one pair -> any pair")

**Status: FROZEN, 21-Dec-2026**, after Ayan's decisions D1-D4 (section 6) and before any P7 code (the refactor of
step A included). Step A done (section 8). Step B amended with Ayan's input-level constraints and FROZEN before the
coal run (section 9). Section 7 fixes the details. One coal run; results are reported as they come.
**Result (section 10): G1 NOT MET under D4** (code changes were needed on coal; P5 stops at MTPS).

**Claim to prove:** the Part II pipeline (P0 -> P6) is a method, not a cement study: it runs on a different commodity
and terminal type **with no code change beyond inputs**.

## 1. What "no code change beyond inputs" means here (two steps, both checked)
- **Step A, refactor (prerequisite).** Today the code holds cement facts: the commodity group "CEMENT" is written on
  15 lines of `part2/*.py`, `tools/od_table.py` and `tools/verify_part2.py`, and the goods-shed legs (transfer, city truck), the 42-wagon BCN profile, the
  class-140A tariff, the market types, the consignor and group maps and the expected counts in the checker are all
  cement-specific. Step A moves every case-specific value into one input file per case, `inputs/<case>.json`
  (first `inputs/cement_er.json`), and splits the checks into **generic checks** (conservation, LP optimality and
  duality, recomputations, no coordinates) and **case facts** (expected totals, read from the input file).
  - **Pass rule for A:** every committed cement output is byte-identical before and after the refactor
    (`tools/compare_outputs.py` and checksums), and all 107 Part II checks + 107 Part I checks pass.
- **Step B, coal run.** Add `inputs/coal_<cluster>.json` and run the pipeline.
  - **Pass rule for B:** `git diff --stat <refactor commit> -- part2/ tools/` is empty at the coal run (only
    `inputs/` and `results/` change); every generic check passes for coal; case facts for coal are computed by the
    code and recorded, not asserted from memory.
  - If a generic bug shows up only on coal, it is fixed as a logged deviation, the cement outputs must stay
    byte-identical after the fix, and "no code change" is reported as not met (decision D4).

## 2. Data facts (REGISTER; computed before drafting, 21-Dec-2026)
- **MTPS (DVC Mejia):** 18,318 coal RRs, 55.56 Mt (Jan-2022 to Aug-2026), from 94 origins and 33 consignor codes;
  consignee DVC on every RR. 95.9 % hopper wagons, 4.1 % open; every RR a full rake. Traffic type GC 15,716 RRs,
  PC (captive) 2,602. Tariff class 145A on all but one RR.
- **Leads:** tonne-weighted median 115 km; 23.1 % of tonnes below 100 km, 79.6 % below 300 km (short leads: a road
  alternative is plausible).
- **Concentration:** top 5 origins 48.2 % of tonnes, top 10 67.5 %; 20 origins carry >= 1 % each.
- **Consignors (share of MTPS tonnes):** BCCL 46.6 %, DVC 20.5 %, ECF 20.4 %, MCFL 5.4 %, CCL 2.3 %, ADEL 1.6 %, ...
  (code meanings to be sourced; several are Coal India subsidiaries, so a group map is needed as for cement).
- **Shared origins:** MTPS's 94 origins also feed 27 other destinations (197.0 Mt in all, 816 ODs). 14 destinations
  (MTPS included) draw >= 80 % of their coal from those origins: MTPS, FSTP, DSTP, DSEY, DCOP, MMMT, SSPL, MSSL,
  BCME, DGR, DGTP, TRTS, NLCP, DMGS (156.0 Mt, 589 ODs, 190 origins, 128 of them feeding two or more of the 14).
- **Tariff:** the applied class-145A rate depends on distance alone (607 charged distances; one distance shows two
  rates, 2 RRs in Jun-2024 against 23 later), so the P4b method carries over.
- **MTPS alone leaves nothing to re-assign** at today's origin tonnes (one destination: demand = the sum of its
  origins' caps), so P4 is degenerate for a one-plant cluster.

## 3. What each layer does on coal (inputs, not code)
| Layer | Cement (done) | Coal (inputs) |
|---|---|---|
| P0 | OD table, goods-shed markets | OD table, cluster destinations per D1 |
| P1-P2 | rail = loading wait + freight + goods-shed transfer + unloading wait + city truck; road by market type | rail = loading wait + freight + unloading wait at the plant siding (no transfer, no city leg); road per D3 |
| P3 | input ranges | the same ranges for shared inputs; coal-specific ranges from their sources |
| P4 / P4b | re-assignment W / S, corporate groups, class 140A | the same on the cluster; firm = consignor; groups from an opened source; class 145A |
| P5 | goods-shed unloading profile (manual, 42 BCN) | plant-siding unloading profile (mechanised, hopper rake) from Part I's coal profile, per D2 |
| P6 | inventory, cost split, tariffs | per D2 |

## 4. Checks (planned)
- Step A: byte-identical cement outputs; 107 + 107 checks; the case-fact checks read `inputs/cement_er.json`.
- Step B: empty code diff since the refactor; generic checks pass on coal; coal case facts recorded; no
  coordinates; `rtsim/` unchanged.

## 5. Reported
- Whether "one pair -> any pair" holds (A and B pass), and every place where it did not.
- The coal results layer by layer, as directions where inputs are ASSUMED, with a comparison to cement (share of
  ends vs line haul, break-even lead, re-assignment saving as % of the bill, waiting cost).
- Link to coal linkage rationalisation (E18: PIB, Ministry of Coal, four rounds; 92.16 Mt rationalised).

## 6. Decisions (Ayan, 21-Dec-2026)
- **D1 cluster: DECIDED.** The 14 destinations that draw >= 80 % of their coal from MTPS's origins: MTPS, FSTP, DSTP,
  DSEY, DCOP, MMMT, SSPL, MSSL, BCME, DGR, DGTP, TRTS, NLCP, DMGS, with all their coal RRs (156.0 Mt).
- **D2 layers: DECIDED.** P0-P4b and a P5 plant-siding profile. P6 is not run on coal.
- **D3 road alternative: DECIDED.** Long-haul truck by distance band with cited rates, plus mine-end and plant-end
  handling.
- **D4 strictness: DECIDED.** Zero code change after the refactor; any code fix found on coal is made, logged and
  reported as "not met".

## 7. Fixed details (frozen)
- **Step A (refactor) moves into `inputs/cement_er.json`:** commodity group; destination rule (goods-shed markets);
  tariff class; rake profile (wagons, t/wagon, unloading method and rate range, free time); rail-chain legs and
  whether each applies (loading wait, transfer, unloading wait, city leg, last-mile km); road rules (market types,
  depot, band schedules, truck class); consignor map and group map file names; P3 ranges; P4 run grid; P5 profile
  and switching inputs; P6 inputs; and the checker's case facts. Code reads only the input file for these.
  Acceptance as section 1 (byte-identical cement outputs; 107 + 107 checks).
- **Step B inputs `inputs/coal_mtps14.json` (every value tagged):**
  - group COAL; the 14 destinations of D1; window as cement; rate definition D1;
  - tariff class 145A from the register's applied rates (REGISTER; the P4b distance-only test is re-run on coal);
  - rake: Part I Layer 6 coal hopper (BOBRN) profile, 3,555 t per rake, mechanised (RTSIM, REGISTER-refreshed);
    loading wait W_a from Part I's coal profile (RTSIM);
  - unloading at the plant siding (P5 profile, D2): mechanised unloading at Part I's coal rate; free time for
    unloading hopper rakes from the Compendium free-time annexure (Corrigendum 54, RULE) if it is opened before
    step B, else Part I's coal free time, tagged RTSIM; lines per plant by the P5 rule (fewest stable at the busiest
    month); no goods-shed transfer, no city leg, no shed switching (plants are not interchangeable);
  - road (D3): band rate x road km, road km = rail km x the P1 road/rail factor (DERIVED), heavy-truck class; truck
    loading at the mine and unloading at the plant from an opened source if found before step B, else an ASSUMED
    range reported as a direction; first mile (mine to siding) and plant-internal handling are common to both modes
    and left out (a limit);
  - groups: consignor codes merged only where an opened source shows common ownership (the P4b rule), e.g. Coal
    India subsidiaries;
  - P3: the shared inputs keep their cement ranges; coal-specific ranges come from their sources or are ASSUMED and
    stated;
  - P4/P4b: W (firm = consignor code), W-group, S; rail only (R) main; road choice (M) and tariff-priced estimated
    arcs as ranges; the P4 C3 thresholds are applied for comparison only (no coal claim is decided by them).
- **Reported comparison, cement vs coal:** ends vs line haul share, break-even lead, rail-cheaper share, within-firm
  and system-wide re-assignment saving as % of the bill, group split, waiting cost at the receiving end.
- **Pass rule (D4):** step A byte-identical; step B with an empty `git diff --stat <refactor commit> -- part2/ tools/`
  and every generic check passing. Any code change after the refactor = "one pair -> any pair: NOT MET", with the
  change, its reason and its effect logged.

## 8. Step A record (refactor; 21-Dec-2026, Ayan 13:59: "start P7 step A")
- **What moved.** `part2/case.py` loads `inputs/<case>.json` (selected by `PART2_CASE`, default `cement_er`). The
  cement file holds every case value listed in section 7: commodity group, destinations, firm definition, file names
  (consignor, market-type and group maps), focus firm and pair, road schedules and truck classes, city leg, road-only
  end handling, transfer leg, free times and detention, P1 groups, V2 evidence, road-km rule, stress list, P2-P6
  parameters, the notes written into the summaries, and the checker's case facts (`facts`) and case wording
  (`check_names`, `check_titles`). New generic branches, all off for cement: fixed transfer levels, no city leg,
  road-only end handling, road km = rail km x k, no V2 evidence (bands reported, not tested), firm = map of several
  register columns, register-built tariff table, no terminal switching, no F2 pair. Output folder per case
  (`out_dir`); `bash run_all.sh part2-case <case>` runs the layers the case lists.
- **Checks split.** `tools/verify_part2.py` reads every parameter from the case and the layer outputs. Case facts
  (expected totals and counts) come from the input file's `facts`; a case without `facts` gets them computed and
  printed in the check line, marked "[case facts recorded]", not asserted.
- **Acceptance (pass rule A): MET.** Full `bash run_all.sh part2` after the refactor: all 85 committed cement files
  in `results/part2/` byte-identical (md5 before / after; `verify_part2.log` included). Part II 107/107; Part I 70/70
  and 37/37.
- **Branch smoke test (no coal data).** `inputs/smoke_cement_plant.json` runs 10 cement markets with every new branch
  on. It found, and step A fixed before its commit: P4b crashed when no group merges codes, and its log line failed
  without a FOIS table; a register-built tariff table had no rate between charged distances (now each applied rate
  holds to the next charged distance); in the checker, Mt sums of 6-decimal rows needed a per-row tolerance, draw
  numbers 999/1234 assumed 2,000 draws, duplicate scenario rows at a 0 km last mile broke a monotonicity test,
  Kendall taus recomputed from 6-decimal CSVs can split near-zero ties (now: agree within 0.02), and two cement
  properties were moved to case facts ("the optimum is unique in practice"; "the class rate depends on distance
  only"). Its results (`results/part2_smoke/`) are not committed and are not results.
- **Refactor commit: e6967b5** (branch `feat/part2-p7a-inputs`). D4 is tested against it.

## 9. Step B amendment: input-level constraints (Ayan, 21-Dec-2026 13:59), fixed before the freeze
No code change: both constraints are written in `inputs/coal_mtps14/firm_map.csv` (built by
`inputs/coal_mtps14/build_maps.py` from the register). The firm of an RR is (traffic type, consignor, consignee) mapped
to a firm; P4's within-firm LP (W) then re-assigns only inside a firm.
- **K1 coal quality.** The register has no coal grade. GC coal may be re-assigned only between origins of the same coal
  company: `GC|<company>`, company decoded from the consignor (ECF -> ECL, BCCL, CCL, MCFL -> MCL, SECL; Part I
  decoding, `tools/rr_register.py` TRAFFIC_TYPE, grade B; 94.7 % of GC tonnes come from these five). Grade / GCV
  compatibility is recorded as a **key limit**. The Ministry of Coal methodology for rationalisation of coal linkages /
  swapping (OM of 9-Jun-2020; PIB 9-Jun-2020, PRID 1630494; opened copy at fedmin.com) swaps coal only in GCV
  equivalence, for non-coking coal only, within one sector (power with power, NRS with NRS); captive and e-auction
  coal are not eligible; CIL is the nodal agency. Company-level re-assignment does not separate coking from non-coking
  coal (BCCL and CCL supply both) or power from non-power plants: both stay inside the key limit.
- **K2 captive coal.** PC coal can only go to plants of the same owner: `PC|<company>><owner>`, owner = consignee
  (PC 47.49 Mt: 31.55 Mt captive with consignor = consignee, 15.94 Mt from other consignors, mostly Coal India
  subsidiaries to private consignees, which keep both company and owner). GG coal (5.46 Mt, coal moved as general
  goods) stays with its consignor (`GG|<consignor>`, ASSUMED). 427 keys -> 405 firms (GC 14, PC 372, GG 19).
- **Reported:** within-owner W (main: same company, captive within its owner) vs system-wide S (benchmark, ignores
  company, grade and ownership), as for cement. P4b W-group pools the Coal India subsidiaries (`group_map.csv`; MoC
  Annual Report 2023-24 ch. 8: ECL, BCCL, CCL, SECL, MCL are wholly owned CIL subsidiaries): it goes beyond K1 and is
  context, between W and S.
- **Data-fact correction (no decision changes).** D1's "156.0 Mt" is the cluster's coal from MTPS's 94 origins
  (155.98 Mt). D1's own words, "with all their coal RRs", give 54,564 RRs and **166.34 Mt** (GC 113.40, PC 47.49,
  GG 5.46), 589 ODs, 190 origins: this is what is run.

### 9.1 Inputs fixed before the run (`inputs/coal_mtps14.json`; every value tagged in the file)
- P0: group COAL, the 14 destinations; consignor map (8 of 144 codes graded B, the rest C "name not sourced");
  focus pair KUHM -> MTPS (largest MTPS pair, consignor DVC).
- P1-P2: rail = W_a (Part I Layer 6 coal hopper BOBRN, RTSIM) + F (REGISTER) + W_b at the plant siding (graded
  demurrage, E23 detention, free time 7 h: Part I coal free time, RTSIM; the Corrigendum 54 annexure was fetched but
  its table could not be aligned reliably, so the frozen fallback applies); no transfer, no city leg, no wharfage, first
  mile left out (ASSUMED). Road = heavy-truck class (E19 NCAER Fig 4.14: 2.32 / 3.78, CITED+ASSUMED) x band rate x road
  km + road-only end handling 20 Rs/t (ASSUMED; range 0-60 in P3; BCCL SOR 242 of 05.08.2025 lists pay-loader loading
  but the table could not be read reliably). Road km = rail km x 1.040 (DERIVED, cement P1 pair factor). Market type
  non-metro (direct) for all 14 (ASSUMED). Groups: lead >= 300 km, lead < 300 km. V2 not tested (no coal evidence
  opened). Stress: S1-S6, S10 as cement; S9 = coal grade / GCV (limit).
- P3: as cement, plus road-only end handling 0-60; d_km, truck mix and transfer fixed; k_line 1.19-1.483, k_rail
  0.721-1.092 (cement OSRM p10-p90, DERIVED); C1/C2 labels for comparison only.
- P4 / P4b: grid as cement (W/S x R/M-East/M-National x OBS/EST p10/p50/p90 x h 0/10/25 %); class 145A from the
  register's applied rates (one rate per charged distance, held to the next); C3 thresholds for comparison only.
- P5: Part I coal hopper profile (58 BOBRN, 61.29 t/wagon), mechanised 900 t/h (Part I, ASSUMED there), free time 7 h,
  200 rakes x 30 replications, lambda step 0.5 rakes/day (coal plants take several rakes a day), up to 12 lines; no
  terminal switching (plants are not interchangeable).
- Not run: P6 (D2). Not located: 12 of 14 plants have no coordinates in the P0 station master, so estimated arcs
  exist only where both ends are located (a limit, not a code change).

### 9.2 Run and verdict rule (D4, unchanged)
- One run: `bash run_all.sh part2-case coal_mtps14` from the freeze commit.
- G1 "one pair -> any pair" is **MET** only if (i) `git diff --stat e6967b5 -- part2/ tools/` is empty at the run,
  (ii) the run completes and every generic check passes on coal (case facts recorded, not asserted).
- Any code change found necessary on coal is made on a separate commit, logged with its reason and effect, and G1 is
  reported **NOT MET**. An error in an input file is fixed in the input file, logged and the run restarted; it is
  reported but does not by itself fail G1. A machine restart during the run means the run is restarted from the start
  (logged).

## 10. Step B result and deviations (21-Dec-2026)
**Verdict: G1 NOT MET under D4.** `git diff --stat e6967b5 -- part2/ tools/` is not empty: the range LPs of P4 and P5
needed a code change (DV-P7-1). Even with it, P5 stops on coal (G-3), and one P4 check holds a cement constant (G-2).

**Runs** (all from `bash run_all.sh part2-case coal_mtps14`; log in `results/part2_coal_mtps14/p*.log`):
- Run 1, from the freeze 41beec0: P0-P3 complete; P4 stops in `flow_ranges` (a range LP reported infeasible by HiGHS).
- Run 2, after DV-P7-1 (fc5323d, tolerance widening): P4 stops at the same place.
- Run 3, after DV-P7-1 extended (retry without presolve): P0-P4b complete; P5 stops: "no line count up to 12 keeps
  MTPS stable". These are the outputs on record. Code of P0-P3 is unchanged since the freeze, so their outputs are
  those of run 1.
- Cement after each change: P4 and P5 rerun; all 85 files in `results/part2/` byte-identical (md5 differences 0).

**Gaps found on coal** (cement did not show them):

| # | Where | What happened on coal | Why | Status |
|---|---|---|---|---|
| DV-P7-1 | `part2/p4_reassignment.py` `range_lp` / `flow_ranges`; `part2/p5_goods_shed.py` `agg_ranges` | HiGHS reports some LPs over the optimal face infeasible (in run 3's terms: S rail only) | coal's optimum is about Rs 1.1e11; at a 1e-9 relative tolerance HiGHS's presolve and feasibility tolerances can reject the face | FIXED (code change; confirmed by Ayan, 21-Dec-2026 18:41): retry without presolve, then widen the tolerance tenfold up to 1e-5. Coal: 8,405 LPs solved at the first try, 74 without presolve, 1 at 1e-7 (`P4_summary.json` -> `post_run_additions.robust_moves.range_lp_retries_DV_P7_1`). Cement takes the first try every time |
| G-2 | `tools/verify_part2.py`, P4 check "addition 2" (line 1009) | 13/14 P4 checks pass; this one fails | it requires "pushing the widest arc to its maximum costs < Rs 100"; Rs 100 is cement's scale. The LP's own tolerance is 1e-9 x optimum = Rs 110 on coal, and the widest arc at its maximum costs +Rs 110 | NOT FIXED. A scratch copy with the tolerance in place of Rs 100 passed P4 14/14 and every other check (copy deleted; nothing committed) |
| G-3 | `part2/p5_goods_shed.py` `profile()` | P5 stops: no line count up to 12 keeps MTPS stable at its busiest month | the profile sets lines and crews, but leaves rtsim's default of 1 shunting loco (it places and removes every rake): a goods-shed value that is in neither the code's constants nor the inputs. One loco caps the throughput at about 12 rakes/day; MTPS needs 13.67 rakes/day in its busiest month (9.08 on average) | NOT FIXED. Diagnostic below |
| G-4 | P2 label vs P3 break-even (no crash, no failed check) | P2 reports "break-even (last crossing) 285 km"; P3's base gives none | on coal the rail and road curves cross more than once: rail is cheaper only from 285 to 721 km (heavy truck, East schedule, non-metro: `P1_breakeven.csv`, crossings 96, 96, 285, 721 km); P2 takes the last crossing to rail, P3 asks for a lead beyond which rail stays cheaper. For cement they agree | NOT FIXED: one break-even lead does not describe coal |

Step A's record (section 8) said every case value is in `inputs/<case>.json`. G-2 and G-3 are two cement values that
were still in code.

**P5 diagnostic** (`experiments/p7_coal_diagnostics.py`, run after the stop; P5's own functions, rtsim unchanged;
`results/part2_coal_mtps14/P7_diag_p5_capacity.csv`; 30 replications x 200 rakes per point):

| Lines | Shunting locos | Paperwork | Rakes/day offered | Stable | Throughput | Mean wait (h) |
|---|---|---|---|---|---|---|
| 12 | 1 | today | 12.0 | no | 11.23 | 12.58 |
| 24 | 1 | today | 13.5 | no | 11.92 | 21.35 |
| 12 | 1 | package A | 11.5 | yes | 11.16 | 8.02 |
| 12 | 1 | package A | 14.0 | no | 11.96 | 30.52 |
| 12 | 2 | today | 13.5 | yes | 13.02 | 1.31 |
| 12 | 2 | today | 14.0 | yes | 13.50 | 1.77 |
| 6 | 2 | today | 13.5 | no | 9.32 | 82.32 |

So more lines and Part I's package A do not lift the cap; a second loco does. Coal plants receive several rakes a
day, so the loco count is a terminal-type input, as lines are.

**Checks on run 3:** Part I 70/70 (in the run). Part II on coal: P0 28/28; P1 21/21 + 3 skipped (no OSRM km, no V2
evidence: input file); P2 6/6; P3 8/8; P4 13/14 (G-2); P4b 7/7; P5 not run (G-3). Case facts recorded, not asserted.

**Coal results, run 3** (directions only: V1 fails, and road-only end handling, truck class and road km are
ASSUMED or DERIVED; 12 of 14 plants are not located, so no estimated within-owner arc exists):
- P0: 166.3 Mt, 14 plants, 190 origins, 589 ODs; tonne-weighted median lead 162 km; 70.5 % of tonnes below 300 km.
- P1, focus KUHM -> MTPS (313 km, 6.76 Mt): rail 906.56 vs road 888.9 Rs/t. V1 0.243 (FAIL; lead >= 300 km 0.687,
  < 300 km 0.057).
- P2: the two ends (W_a + W_b at the plant siding) cost 51.74 Rs/t against a tonne-weighted rail freight of
  621.8 Rs/t, so the ends never reach the line haul (C1-type share 0). Rail is cheaper for 24.3 % of tonnes (68.7 % at
  >= 300 km, 5.7 % below); rail's window is 285-721 km (G-4).
- P3: C1-type robust share 0.0; no lead beyond which rail stays cheaper in any of 2,000 draws per seed. Comparison
  labels only.
- P4, within-owner (K1 same coal company, K2 captive to its owner; rail only, observed arcs, no spare origin
  capacity): **Rs 51.94 cr/yr = 2.34 % of today's coal rail bill (Rs 2,216.4 cr/yr), Rs 14.57/t**, 59.46 Mt moved
  (59.455 Mt in every optimal solution), rail t-km -0.96 %. System-wide benchmark (ignores company, grade and owner):
  Rs 175.29 cr/yr = 7.91 %; gap Rs 123.35 cr/yr, 70 % of S. Kendall tau 1.0 is trivial (no estimated within-owner
  arcs). With road allowed: Rs 302.92 (East) to 539.94 (National) cr/yr, moving 123.2 / 156.5 Mt to road (road
  capacity, rules on coal evacuation and the grade limit are not modelled; direction only).
- P4b: pooling the Coal India subsidiaries (context, beyond K1): Rs 73.23 cr/yr (3.30 %); of the gap, 17.3 % lies
  within Coal India, 82.7 % between independent owners. Class 145A from the register: V-T1 0.99945 of tonnes at the
  slab rate; MAPE 3.6 % (tariff) vs 9.25 % (fit): RELIABLE; the tariff rerun gives the same 2.34 %.
- Key limit (K1): grade / GCV is not in the register; the MoC rationalisation rules swap coal only in GCV
  equivalence, non-coking only, within one sector; company-level re-assignment does not separate coking from
  non-coking coal or power from non-power plants.

**Next (Ayan, 21-Dec-2026 18:41):** this frozen result stays NOT MET on record. A separate, pre-registered "P7
revised test" (`docs/P7R_PREREGISTRATION.md`) allows only the fixes of G-2, G-3 and G-4.

**Confidence and what would prove it wrong.** G1 NOT MET: certain (the code diff is not empty). The coal directions:
low to medium. The within-owner saving would shrink if grade / GCV data showed that origins of one company are not
interchangeable for a plant; the road shift would vanish if road capacity or coal-evacuation rules were modelled.
