# P7 pre-registration: the same pipeline on a coal cluster ("one pair -> any pair")

**Status: FROZEN, 21-Dec-2026**, after Ayan's decisions D1-D4 (section 6) and before any P7 code (the refactor of
step A included). Section 7 fixes the details. One coal run; results are reported as they come.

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
- **Refactor commit:** recorded in section 9 when step B is frozen.
