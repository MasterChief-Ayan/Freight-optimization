# CODEBASE — structure, data flow, and where to change what

Companion to `docs/PROJECT_STORY.md`. This file answers four questions:
which file does what, how they connect, how to run and verify, and where a new feature goes.
**Last verified:** 11-Nov-2026 (model); 21-Dec-2026 on branch `feat/part2-p6`: 107/107 Part I checks pass
(70 model + 37 extension), 28/28 Part II P0 checks, 24/24 P1 checks, 6/6 P2 checks, 8/8 P3 checks, 14/14 P4 checks, 7/7 P4b checks, 11/11 P5 checks, 8/8 P6 checks and 1/1 figure check (`tools/verify_part2.py`);
every result in
`results/` regenerates from `bash run_all.sh`. **MTP-2 (Part II)** plan: project doc `19December2026/MTP2_RND_ROADMAP.md`
(layers P0-P8). Part II code lives in `part2/` and `tools/`; files under `rtsim/` are never edited by Part II.

---

## 1. Repository layout

```
Freight-optimization/
├── README.md                  overview, quick start, headline results
├── run_all.sh                 reproduce everything  (bash run_all.sh | quick | part2)
├── requirements.txt           pinned versions used for the verified run
├── .gitignore                 ignores caches (data/processed, __pycache__) and downloads (data/external)
│
├── rtsim/                     THE MODEL (Python package) - 16 files
│   ├── __init__.py            package docstring
│   ├── config.py          L0  every parameter, as frozen dataclasses; scenario() helper
│   ├── distributions.py   L0  Dist (const/exp/logn/uniform/tri/erlang/bernoulli); RandomStreams (BLAKE2b sub-seeds)
│   ├── eventlog.py        L0  EventLog = single source of truth; parties; RAKE_EVENT_ORDER
│   ├── terminal.py        L0  Rake, generate_rakes(), Terminal (lines/locos/crews, _dispatch, _gate), simulate()
│   ├── accounting.py      L0  rake_table() durations + IR charges + P&L; kpis(); attribution(); graded_demurrage()
│   ├── policies.py        L0/L3 dispatch rules FCFS/SPT/LPT/COST + CNP registry; build(name, cfg)
│   ├── experiment.py      L0  replication helpers: ci95, run_policies, summarise, paired, print_summary
│   ├── admin.py           L1  Calendar, AdminStep, default_steps() M1-M8, AdminChain (calendar work + rework), scenario helpers
│   ├── trucks.py          L2  Truck, generate_trucks, deviation_cost, allocate_slots (NONE/FCFS/MINMAX), RoadSide (gate, lane, stockyard)
│   ├── optimiser.py       L3  CP-SAT optimal_sequence, cpsat_policy, waiting_lower_bound, cnp_policy, captured_gain
│   ├── calibration.py     --  provenance registry (CITED/DERIVED/ASSUMED) -> python -m rtsim.calibration
│   ├── verify.py          --  L0 integrity suite (18 checks)
│   ├── verify_admin.py    --  L1 integrity suite (13 checks, incl. the TERI 14-17 h guard)
│   ├── verify_trucks.py   --  L2 integrity suite (12 checks)
│   ├── verify_optimiser.py --  L3 integrity suite (14 checks, incl. bound validity 13-14)
│   ├── damage.py          opt. DamageConfig model: inspect, repair, detach / return rake, loading damage (OFF by default)
│   └── verify_damage.py   --  damage-module integrity suite (13 checks, incl. byte-identical when off)
│
├── experiments/               THE EXPERIMENTS (scripts; write into results/)
│   ├── _bootstrap.py          puts repo root on sys.path and chdir's to results/ (no model logic)
│   ├── run_layer0.py      L0  policy comparison, attribution, load sweep, line sweep, free-time sweep
│   ├── run_layer1.py      L1  calibration check, E1 ablation, E2 digitalisation, E3 mechanism, attribution
│   ├── run_layer2.py      L2  E4 lane, E5 appointments vs gates, E6 fairness, E7 admin variance -> road side
│   ├── run_layer3.py      L3  E8a control, E8b ladder, E9 disruption, E10 ageing/fairness
│   ├── run_layer4.py      L4  E12 interventions, E13 terminal type, E14 pricing, E15 break-even
│   ├── decompose.py       L3  E11 waiting-time decomposition with the valid lower bound
│   ├── run_layer5_sensitivity.py  L5  every parameter/condition alone: OAT bounds, conditions, Morris, envelope
│   ├── run_layer5b_hours_sweep.py L5  detention for every length of the terminal day (8-24 h)
│   ├── run_layer6_commodities.py  L6  10 commodity profiles x 8 levers, per-commodity tornado, labour break-even (C4), labour cost (C5)
│   ├── run_layer7_sufficiency.py  L7  omitted-factor stress test: does the ranking of interventions survive?
│   ├── run_layer8_breakdown.py    L8  breakdown of time and money per package; Shapley split; parties; wagon damage; RR basis
│   └── run_layer9_capacity.py     L9  capacity: traffic sweep 250–1600 rakes/yr, ceiling, same-service capacity, utilisations, Pollaczek–Khinchine check
│
├── tools/                     HELPERS (not part of the model)
│   ├── compare_outputs.py     regression check: are two results folders numerically identical?
│   ├── dry_run_two_rakes.py   prints a 2-rake trace with the file/function behind every event
│   ├── make_slide_charts.py   slide_decomposition / slide_calibration / slide_procedural_vs_capital
│   ├── make_prof_charts.py    results/prof/Fig1-10: one-message figures for supervisor updates
│   ├── rr_register.py         FIELD DATA: load + clean + DECODE the FOIS RR register (code tables, confidence grades)
│   ├── analyse_rr_register.py FIELD DATA: commodity profiles, charge structure, terminals, arrivals -> results/field/
│   ├── build_costdata_standardized.py  COSTDATA: data/raw/costdata/CostData.xlsx -> results/costdata/CostData_Standardized.xlsx
│   ├── build_road_km_osrm.py  P1 frozen rerun: OSRM table answer (data/processed/, not committed) -> data/part2/road_km_osrm.csv
│   ├── verify_extensions.py   37 integrity checks for Layers 5-9 and the decoding
│   ├── fetch_external.py      PART II: downloads two public datasets at pinned commits (SHA-256 checked) -> data/external/
│   ├── od_table.py            PART II P0: OD table, station master (graded locations), cement goods-shed markets -> results/part2/
│   └── verify_part2.py        PART II integrity checks (P0: 28, P1: 24, P2: 6, P3: 8, P4: 14, P4b: 7, P5: 11, P6: 8, figure files: 1)
│
├── part2/                     PART II (MTP-2) code (never edits rtsim/)
│   ├── cost.py                P1+: cost items as Input(value, source tag, source); each leg from its own source:
│   │                          goods-shed/depot transfer = CWC RWC tariff (handling_levels), city truck = NCAER
│   │                          small-truck rate (city_truck), long haul = NCAER/TERI distance bands (long_haul,
│   │                          BAND_SCHEDULES) x truck class; road by market type (metro via depot, non-metro direct);
│   │                          goods-shed demurrage via rtsim.accounting.graded_demurrage; crossings()
│   ├── p1_jbct_ced.py         P1: Nuvoco JBCT -> CED door-to-door (216-row grid, one-at-a-time, break-evens) and the
│   │                          validation on 27 cement markets: V1 revealed preference, V2 two-sided vs published
│   │                          evidence, leave-one-market-out, omitted-factor stress test
│   ├── p2_cement_markets.py   P2: the 427 cement ODs / 27 markets on the P1 v9 base model; three reporting groups
│   │                          (Kolkata; non-metro >= 300 km; non-metro < 300 km = direction only); C1 and C2 per group
│   ├── p3_uncertainty.py      P3: 2 x 2,000 Latin-hypercube draws over declared input ranges; C1 / C2 decisions, Kendall tau
│   ├── p4_reassignment.py     P4: 72 transport LPs (HiGHS): within-firm W and system-wide S, rail only R and rail-or-road M
│   │                          (East / National), observed and estimated arcs, origin headroom 0/10/25 %; C3 decision
│   ├── p4b_groups_tariff.py   P4b: corporate groups (date-aware; W-group LP, split of the cooperation gap) and the class
│   │                          140A tariff (validation vs the P1 fit; estimated arcs re-priced; Kendall taus, C3 label)
│   ├── p5_goods_shed.py       P5: rtsim goods-shed unloading profile (calibration, sweep, convex cost curve per shed, lines
│   │                          per shed) + P4 LP with shed switching and congestion; C4 decision; validation runs
│   ├── p6_levers.py           P6: rake size and inventory per firm-market cell; 6-player cost-split game (Shapley, EPM,
│   │                          core); tariff scenarios (busy-season charge, supplements, short-lead, bulk); C5 decision
│   ├── __init__.py            package docstring (rule: never edit rtsim/)
│   └── figures/common.py              save(): PDF + PNG without timestamps or version strings (byte-reproducible)
│       figures/gen_fig_p0_pareto.py   Fig P0: Pareto of OD pairs + cement goods-shed markets
│       figures/gen_fig_p1_door_to_door.py   Fig P1: cost per tonne by item + break-even lead
│       figures/gen_fig_p1_validation.py     Fig P1-V: V1 by lead band + V2 model rail share vs lead
│       figures/gen_fig_p2_groups.py         Fig P2: rail - road and ends / line haul per OD, by group
│       figures/gen_fig_p3_uncertainty.py    Fig P3: C1 share, break-even, per-OD verdict robustness, Kendall tau
│       figures/gen_fig_p4_reassignment.py   Fig P4: saving W vs S, by market, mode choice by schedule, headroom
│
├── results/                   GENERATED - charts (layer*_results.png), CSVs (layer*_E*.csv), logs (l*.log)
│   ├── field/                 GENERATED from field data - commodity-level aggregates only (F0-F5, field_results.png)
│   ├── costdata/              GENERATED CostData_Standardized.xlsx (recalculated in LibreOffice before commit)
│   └── part2/                 GENERATED Part II: P0_od_table/cement_ods/cement_markets/station_grades/concentration.csv,
│                              P0_summary.json, fig_p0_pareto.pdf/.png, p0.log, verify_part2.log (no coordinates);
│                              P1_cost_items/scenarios/oat/breakeven/v1_validation/v1_by_lead/v1_by_market/v2_curve/
│                              v2_bands/lomo/stress/v1_road_km/v1_groups/v9_sensitivities.csv, P1_summary.json, fig_p1_door_to_door + fig_p1_validation, p1.log;
│                              P2_od_costs/markets/groups.csv, P2_summary.json, fig_p2_groups, p2.log;
│                              P3_draws/groups/markets/od_robustness/c2_seed_check.csv, P3_summary.json, fig_p3_uncertainty, p3.log;
│                              P4_runs/markets/flows/duals/arcs/flow_ranges/dest_cap.csv, P4_summary.json, fig_p4_reassignment, p4.log
│                              P4B_groups/group_runs/tariff_slabs/tariff_validation/tariff_runs/tariff_markets.csv, P4B_summary.json, p4b.log
│                              P5_calibration/sweep/curves/sheds/runs/flows/flow_ranges/validation/f2_switched_flows/f2_dkae_spgj_register.csv, P5_summary.json, p5.log
│                              P6_cells/game/allocation/tariffs/transfers_vs_real/value_range.csv, P6_summary.json, p6.log
├── archive/prototypes/        Phase-1 siding_sim v1/v2/v3 (superseded, kept for the record)
├── docs/
│   ├── P1_V1_PREREGISTRATION.md  P1 frozen specification v7, declared before the OSRM rerun
│   ├── P1B_V9_PREREGISTRATION.md P1 final round v9, declared before the run
│   ├── P3_DESIGN.md           P3 design, declared before the run (ranges, sampling, decision rules)
│   ├── P4_PREREGISTRATION.md  P4 re-assignment LPs (C3), frozen before any code (decisions D1-D4 by Ayan)
│   ├── P4B_PREREGISTRATION.md P4b corporate groups and the IR tariff (C3, C5), frozen before any code; results in section D
│   ├── P5_PREREGISTRATION.md  P5 goods-shed congestion and shed switching (C4), frozen before any code (D1-D4 by Ayan); results in section 10, deviation 11, F2 12
│   ├── P6_PREREGISTRATION.md  P6 levers (C5), frozen before any code (D1-D4 by Ayan); results in section 9, post-run labels 10
│   ├── PROCEDURE.md           DRAFT procedure for shippers / terminal operators, built from Part II P0-P5
│   ├── PROJECT_STORY.md       START HERE section, history, current state, numbers to quote, lessons, errata
│   ├── CODEBASE.md            this file
│   ├── WORKFLOW.md            saving, branching, tags, session routine
│   ├── BREAKDOWN_REPORT.md    breakdown of time/money/parties sent to the supervisor (Layer 8)
│   ├── REPORT_MAP.md          MTP-1 report section/table/figure/equation -> content -> source file
│   └── VARIABLE_SELECTION.md  selection filters and the 23-factor traceability table
├── thesis/
│   ├── mtp1/                  MTP Part I report (LaTeX, 41 pp, signed 12-Nov-2026): main.tex + ch1-ch4 +
│   │                          references.tex, figures/gen_figs.py (Figs 3.1-3.6 from results/),
│   │                          audit_numbers.py (122 number checks), PDF, outline/ (.docx + generator),
│   │                          README.md (build steps + ERRATA of the printed copy)
│   └── btp_format_reference/  Ayan's BTP main.tex (format the report follows)
├── presentation/
│   ├── mtp1/                  final MTP-1 deck (13-Nov-2026): pptx, pdf, build_deck.js (pptxgenjs),
│   │                          assets/, SCRIPT_AND_QA.md (script, Q&A bank, plain explanations), README.md
│   └── midterm/               Ayan's mid-term Canva deck (style reference)
└── data/
    ├── README.md              dataset description (RR register + CostData); raw/ committed, processed/ is a git-ignored cache
    ├── raw/                   RR_base_IN_freight_details/2022..2026/ (56 FOIS exports), costdata/CostData.xlsx
    ├── part2/                 Part II inputs with sources: station_supplement.csv, consignor_map.csv, road_km.csv, road_km_osrm.csv,
    │                          cwc_rwc_handling.csv, market_type.csv, published_modal_evidence.csv, group_ownership.csv,
    │                          tariff_140A_fois.csv, README.md
    └── external/              (git-ignored) public station list + PIN directory, downloaded by tools/fetch_external.py
```

**Layer → file map:** L0 physical = `config, distributions, eventlog, terminal, accounting,
policies, experiment` · L1 administrative = `admin` · L2 road side = `trucks` · L3 decision =
`optimiser` (+ `policies.cnp`) · L4 scenarios = `experiments/run_layer4.py` only (config changes,
no new model code) · L5 sensitivity and L6 commodities = experiment scripts only (no model change) ·
L7 sufficiency, L8 breakdown, L9 capacity = experiment scripts (+ optional `damage` module for L8) · field data = `tools/rr_register.py`, `tools/analyse_rr_register.py` · cross-cutting = `calibration`,
`verify_*`, `tools/verify_extensions.py` · **Part II** P0 = `tools/od_table.py` (+ `fetch_external.py`, `data/part2/`),
P1 = `part2/cost.py` + `part2/p1_jbct_ced.py`, P2 = `part2/p2_cement_markets.py`, P3 = `part2/p3_uncertainty.py` (design `docs/P3_DESIGN.md`), P4 = `part2/p4_reassignment.py` (pre-registration `docs/P4_PREREGISTRATION.md`), P4b = `part2/p4b_groups_tariff.py` (pre-registration `docs/P4B_PREREGISTRATION.md`), P5 = `part2/p5_goods_shed.py` (pre-registration `docs/P5_PREREGISTRATION.md`), P6 = `part2/p6_levers.py` (pre-registration `docs/P6_PREREGISTRATION.md`); checks `tools/verify_part2.py`.

---

### 1b. Part II cases (P7 step A, 21-Dec-2026)
| File | Role |
|---|---|
| `part2/case.py` | Loads `inputs/<case>.json` (`PART2_CASE`, default `cement_er`); `out()`, `rows()` (case RRs), `firm_of()` (firm definition) |
| `inputs/cement_er.json` | The cement case: every case value of P0-P6, notes written into the summaries, checker facts and wording |
| `inputs/smoke_cement_plant.json` (+ folder) | Branch smoke test on 10 cement markets with every non-cement branch on (not a result) |
| `run_all.sh part2-case <case>` | Runs the layers a case lists into its `out_dir`, then `tools/verify_part2.py` |
Rule: a new case adds only an input file (and its maps under `inputs/<case>/`); `part2/` and `tools/` do not change.
| `inputs/coal_mtps14.json` (+ folder) | The coal case (P7): 14 plants, 166.3 Mt; outputs `results/part2_coal_mtps14/` (P0-P5) |
| `experiments/p7_coal_diagnostics.py`, `experiments/p7r_receivers.py` | P7 diagnostic of the P5 stop (shunting locos); P7R table of the coal cluster by receiver type (no pipeline code) |

P7 (frozen test) found that the rule above did not yet hold: G1 NOT MET (`docs/P7_PREREGISTRATION.md` section 10).
The revised test P7R (`docs/P7R_PREREGISTRATION.md`) allowed three fixes, now in the code: the shunting-loco count is
an input (`p5.shunting_locos`), the P4 flow-range check uses the LP's relative tolerance, and P2 / P3 report the
rail-cheaper intervals (`c2.rail_cheaper_intervals_km`, `P3_rail_intervals.csv`) where the curves cross more than once.
With them, coal runs P0-P5 and every generic check passes (G1-R MET). Part II checks on cement: 109.

## 2. How the pieces connect

### 2.1 Import graph (arrows = "imports")
```
config ──► distributions
eventlog
terminal ──► config, distributions, eventlog            (lazily: admin, trucks inside simulate())
accounting ──► config, eventlog
policies ──► config, terminal                           (lazily: optimiser.cnp_policy)
admin ──► distributions, eventlog
trucks ──► distributions, eventlog
optimiser ──► config, terminal  (+ ortools.sat)
experiment ──► config, distributions, terminal, accounting, policies
verify_* ──► the modules they test
experiments/*.py ──► rtsim.*  (nothing imports the experiments)
```
**Rule:** admin, trucks and policies never talk to each other. They only connect through
`terminal.py`. That is why any one of them can be swapped or switched off without touching the others.

### 2.2 One replication: `terminal.simulate(cfg, policy, seed, rakes=None, admin_steps=None, tas_rule=None)`
```
RandomStreams(seed)                                   distributions.py
   └─ generate_rakes(cfg)  -> list[Rake]              terminal.py   (all randomness drawn up front -> CRN)
Terminal(env, cfg, log, policy, admin)                terminal.py
   ├─ admin_steps given  -> AdminChain                admin.py      (Layer 1 on)
   └─ tas_rule given     -> generate_trucks, allocate_slots, RoadSide, feed_trucks   trucks.py (Layer 2 on)
feed(...)  or  feed_with_admin(...)                   terminal.py   (arrival process = output of M1 chain)
env.run()                                             SimPy next-event clock (VTIM)
returns (EventLog, rakes, terminal)
   └─ accounting.rake_table(log, cfg)  -> one row per rake: durations, detention, demurrage, P&L
   └─ accounting.kpis(rt, term, cfg)   -> scalars (mean detention, breaches, utilisation ...)
```

### 2.3 The rake's event chain and where the admin steps gate it
```
booking ─► [M1 allotment] ─► transit (+lateness) ─► rake_arrive
   └─► [M2 stacking permission] runs in PARALLEL from booking ───────────────┐
rake_arrive ─► [M3 forwarding note] ─► queue_start ─► (_dispatch awards a line)
   ─► placement_start ─► placed ═══ FREE-TIME CLOCK STARTS
   ─► [M4 placement advice] ─► join M2 ◄──────────────────────────────────────┘
   ─► loading_start ─► loading_end ─► start [M7 RR+payment] in PARALLEL ──────┐
   ─► [M5 weighment] ─► [M6 release reporting] ─► released ═══ CLOCK STOPS   │
   ─► removal_start ─► removed (line freed, _dispatch re-runs) ─► join M7 ◄───┘ ─► departed
```
Detention = `released − placed` (IR 2.2.2(a)). Dwell = `removed − rake_arrive`. Cycle = `departed − rake_arrive`.
Resource discipline: the LINE is held placement_start → removed; the LOCO is held only during
placement and during removal; the line is always acquired before the loco, so deadlock is impossible.

### 2.4 Where randomness comes from (common random numbers)
`RandomStreams.get(name)` derives an independent `random.Random` per *name* from a BLAKE2b digest
of (seed, name), so it is reproducible across processes. Names are keyed on the **entity**
(`admin_M5#rake17`, `rework_M5#rake17#2`, `gate#t401`). A rake therefore gets identical draws
under every policy and scenario. **Never** draw from a shared stream in execution order. That bug
confounded all paired comparisons once (`verify.py` check 8c guards it).

---

## 3. Module reference (what to look at, what to edit)

| File | Key objects | Edit it when you want to… |
|---|---|---|
| `config.py` | `ResourceConfig` (lines, locos, crews, shifts), `RakeConfig` (wagons 58, t/wagon 58.08, arrival gap exp mean 30 h, load rate logn 900/250, transit, lateness/no-show), `ShuntingConfig`, `TruckConfig`, `ChargeConfig` (free time 5 + 2 + 1, graded bands, penal ×, engine-hour cost, shunting, freight/t, idle cost), `CoordinationConfig` (ageing 0.5), `RunConfig` (n_rakes 50, reps 30, warm-up 5, seed 1000); `scenario(base, label, **{"section.field": v})` | change any number. **No numeric constant may live anywhere else** |
| `distributions.py` | `Dist(kind, mean, sd, …)`, `RandomStreams` | add a distribution type |
| `eventlog.py` | `EventLog.add/to_frame/pivot_rakes`, party and kind constants, `RAKE_EVENT_ORDER` | add an event name or a party |
| `terminal.py` | `Rake`, `generate_rakes`, `Terminal.handle` (lifecycle), `_dispatch` (Contract-Net style call for proposals: lowest bid wins, tie on id), `_gate` (only coupling to admin), `feed`, `feed_with_admin`, `simulate` | change the physical process or where a gate sits |
| `accounting.py` | `graded_demurrage`, `rake_table`, `kpis`, `attribution`, `_time_weighted_mean` | change an objective, a charge, a KPI. The model never reads this file, so the objective can change freely |
| `policies.py` | `fcfs, spt, lpt, cost_priority, cnp`, `REGISTRY`, `build` | add a dispatch rule (return a float; lower = served first) |
| `experiment.py` | `ci95`, `run_policies`, `summarise`, `paired`, `print_summary` | change replication/CI reporting |
| `admin.py` | `Calendar` + `CAL_*`, `AdminStep`, `default_steps()` (M1–M8 table in PROJECT_STORY §3.2), `AdminChain._work` (calendar-bounded work, the dominant mechanism), `run_step` (rework loop), `start_parallel`; helpers `ablate, digitalise, all_disabled, halve_mean, halve_variance, remove_calendar, no_rework` | change a step's duration, calendar or rejection rate; add a step |
| `trucks.py` | `Truck`, `generate_trucks` (ceil(tonnes/35 t) trucks per rake, anchored on the *expected* rake arrival), `deviation_cost` (exp, scaled), `allocate_slots` (NONE/FCFS/MINMAX, gate hours), `RoadSide` (gate servers, lane capacity 1 = one-way blocking, stockyard) | road-side changes |
| `optimiser.py` | `optimal_sequence` (CP-SAT, NoOverlap/Cumulative, integer minutes `SCALE=60`), `cpsat_policy`, `waiting_lower_bound` (reads `BestObjectiveBound` on min-hold durations), `cnp_policy` (bid = demurrage + occupancy − ageing), `captured_gain`; unused draft `time_indexed_bound` (§7) | change the bound or the Contract-Net bid |
| `calibration.py` | `REGISTRY` of `Param(path, value, status, source, note)`, `report()` | **every time** a parameter changes source or value |

---

## 4. Running and verifying

```bash
pip install -r requirements.txt
bash run_all.sh quick          # 70 integrity checks + provenance table  (~1 min)
bash run_all.sh                # everything into results/                (~15 min on 2 cores)
python experiments/run_layer5_sensitivity.py [quick]   # per-parameter bounds (~10 min)
python tools/analyse_rr_register.py                    # field data (needs data/raw)
python experiments/run_layer6_commodities.py [quick]   # multi-commodity (~6 min)
python experiments/run_layer7_sufficiency.py [quick]   # sufficiency stress test (~2 min)
python experiments/run_layer5b_hours_sweep.py [quick]  # detention vs terminal hours 8-24 h (~15 s)
python experiments/run_layer8_breakdown.py [quick]     # breakdown + wagon damage (~40 s)
python experiments/run_layer9_capacity.py              # capacity of the siding (several minutes)
python -m rtsim.verify_damage                          # 13 damage-module checks
python tools/verify_extensions.py                      # 37 extension checks
python experiments/run_layer1.py   # any single layer (works from any folder)
python tools/dry_run_two_rakes.py  # see one replication event by event
python -m rtsim.calibration        # parameter provenance
bash run_all.sh part2              # Part II only: fetch public data, P0 + P1 + P2 + P3 + P4 + P4b + P5 + P6 tables and figures, 107 checks (~5 min)
```

| Suite | Checks | Guards (examples) |
|---|---|---|
| `verify.py` | 18 | conservation; monotone event chain; no negative durations; line capacity; detention = release − placement; demurrage iff free time exceeded; graded table reproduced; marginal rate non-decreasing; free time = 5 + 2 + 1; Little's Law within 5%; byte-identical log for a seed; process-independent sub-seeds (`substream_seed(1000,'loading')=1948952355`); **physical durations identical across policies**; **admin time schedule-dependent (up to 8 h)**; CRN across runs; policy hook changes outcomes; SPT < LPT; all policies serve the same rakes |
| `verify_admin.py` | 13 | all steps disabled reproduces L0 exactly; calendar truncation (1 h task at 17:30 → 17 h); 24/7 costs exactly 1 h; weekend skip; removing rework reduces detention; ablating M6 cuts detention; M7 changes cycle but not detention/dwell; digitalising M5 + M6 reduces detention; every admin event has an owner; chain monotone with gates; deterministic; non-physical time is the majority of dwell (88.5%); **detention inside TERI 14–17 h** |
| `verify_trucks.py` | 12 | rake chain unchanged when road side added (A1 on); truck conservation; one-way lane never holds two trucks; queued lane allows concurrency; quota respected; appointments flatten the peak (80 → 10); deviation cost convex; MINMAX lowers worst-off company cost at the test point; hard infeasibility measured; more gate servers shorten the queue; A1 off makes material bind; M8 fires for trucks |
| `tools/verify_extensions.py` | 37 | Layer 5 base = Layer 1 baseline; every parameter at base reproduces base; commercial parameters never move time; demurrage linear in rate; M7 never touches detention; terminal hours monotone; envelope brackets base; Morris top-3 = OAT top-3; Layer 6 free time per IR rule; free-time cut moves bill not time; precise loading helps most where overload is highest; loading-rate gain correlates with loading hours; silo lever only for mechanised bulk and beats +50 % rate; C5 consistent with C4; hour sweep reproduces Layer 5 levels; every extra terminal hour strictly shortens detention; Layer 7 base = Layer 5 base; Layer 8 base = Layer 6 coal base; billed hours split exactly; IR bands sum to demurrage; Shapley shares sum to each package saving; returning a rake ties up more wagon time than detaching; every omitted factor slows the base; Layer 9: line hold at 292 within 3 % of Layer 8, queue never shrinks with more traffic, ceiling Today < A < B < C, 2nd line gives 1.8–2.1× ceiling, same-service capacity < ceiling, throughput within 5 % of offered when line utilisation < 0.8, PK ratio 0.85–1.15 with offices open and utilisation < 0.8; field: no sub-totals, tonnage conserved, OTC/DTC = ₹20/t, DPO = 15 %, coal exempt, groups cover ≥ 95 % (field checks SKIP without data/raw) |
| `verify_optimiser.py` | 14 | CP-SAT returns a valid permutation; no placement before arrival; no line overlap; reproduces SPT when all jobs are at t = 0; offline optimum ≤ every online rule (checks 1–12 run on the physical model, no admin); CNP < FCFS on waiting; CNP bid uses only rake + clock; ageing reduces worst wait; heavy ageing collapses onto FCFS; captured-gain scale anchored; identical rakes/revenue across policies; 60-rake solve within 20 s; **13: lower bound never violated by any policy**; **14: executing the relaxed plan (89.48 h) is worse than the bound (37.59 h), so the bound must be read, not simulated** |
| `tools/verify_part2.py` (Part II) | 28 (P0) | register totals, 6,454 ODs, conservation of RRs/tonnes/freight; concentration and RR-median Rs/t-km = 27-Nov; rate definition D1 recomputed exactly (JCWS -> CED 1,401.3 vs all-RR 1,397.4; cement Rs/t-km); nominal-freight RRs out of rates only; cement 26.9 Mt / 27 destinations / 24 multi-origin, goods-shed share by raw and back-filled field; cement lead shares; Nuvoco 73 = 58 + 15 ODs; P1 pair JBCT -> CED facts; locations inside India; cement cluster located (27/27 destinations, >= 80 % origin tonnes); location-check violations < 1 % of tonnes; grade-X stations independently corroborated; PIN method median error <= 10 km; threshold above A-A circuity p99 in every band; haversine unit test; planted-error test; consignors graded; no coordinates in committed outputs; `rtsim/` identical to main |
| `tools/verify_part2.py` (Part II) | 24 (P1) + 1 | every cost item and stress factor sourced and tagged; rail total = sum of items, common items in neither total; CWC transfer = wagon-to-stack + stack-to-truck (16 RWCs), base Dankuni 182, East low/high; band rates as cited (v9: NCAER classes below 200 km) and gap-free; each leg from its own source in every scenario row (city truck = 80/20 small/medium mix x 10/20/30 km); 27 markets typed, metro = Kolkata Police markets (TP/25); rail freight = register D1 (498.65, ex-GST) and its heads add up, recomputed from raw; monotone in last-mile km, road km, detention; W_a = Part I Layer 6, W_b by hand = rtsim graded demurrage; hand check of the base case; break-even crossings = the sign changes recomputed on the 1 km grid; cement freight fit; road km plausible; OSRM road km cover exactly the frozen scope (144 located non-metro 100-500 km ODs), road >= straight line, no coordinates; V1 coverage (324 scenarios x 427 ODs) and OD-by-OD recomputation with the OSRM basis; payer view recomputed OD by OD; the three v9 groups partition the ODs, in-sample group V1 recomputed and out-of-sample group V1 adds up to the LOMO value; V2 two-sided (always-rail and always-road models fail, a 400 km step passes); V2 flags follow the published thresholds; leave-one-market-out covers 27 markets per basis; folds with no V2-passing specification use the documented base fallback and are counted; stress S0 = base and limits carry no numbers; no coordinates; **figure files**: no timestamp or version string |
| `tools/verify_part2.py` (Part II) | 6 (P2) | 427 ODs / 27 markets / all tonnes covered; rail, road and ends recomputed per OD; verdicts equal the P1 v9 base per OD and per group; reporting rule (status from the P1 group V1, non-metro < 300 km = direction only); C1 share and market-group aggregates recomputed; no coordinates |
| `tools/verify_part2.py` (Part II) | 8 (P3) | design as declared (ranges from their sources, draws regenerated from the seeds, one draw per Latin-hypercube stratum); base point reproduces P2 per OD; three draws recomputed OD by OD with scalar rates (group shares, rail - road, Kendall tau); four break-evens recomputed with `cost.crossings`; per-OD and group robustness shares recomputed; decision labels follow the declared rules (C2 with the Monte Carlo 95 % interval rule of 21-Dec-2026, under both seeds); C2 seed check (declared seed 20261219 regenerated, three break-evens recomputed); no coordinates |
| `tools/verify_part2.py` (Part II) | 14 (P4) | arcs, runs and k_r as pre-registered (505 + 309 within-firm, 427 + 592 system-wide, 72 LPs); hand-solved 2 x 2 transport case; baseline = today's tonnes x P2 rail cost in every run; every LP optimal, saving >= 0, S >= W, M >= R, non-decreasing in headroom, strong duality; main flows meet every cell's demand and respect every cap, objective recomputed; rail cost identical under both schedules, M arc cost = min(rail, road) from P2; three estimated arcs recomputed from the station master; C3 label, gap and robust re-assignment recomputed; post-run additions: saving in Rs/t and % of door-to-door recomputed, flow ranges over all optima ordered and labelled, LP rebuilt in the checker with a forcing test, freight-basis tags, destination caps recomputed from the register and non-binding, forced moves under both schedules; no coordinates |
| `tools/verify_part2.py` (Part II) | 7 (P4b) | all 24 cement consignor codes mapped, merged codes (ACC/AMBC/ACCS, NVCL/EMAC, DALM/DCNL) sourced; date-aware rule gives two periods on a synthetic case and one in this window; W-firm <= W-group <= S with W-firm and S equal to P4 and the parts adding up to the gap; W-group rebuilt with an LP in the checker; class 140A rate distance-only, FOIS slabs equal the register's applied rates, V-T1, ratios and both MAPEs recomputed, reliability label; tariff re-run taus and C3 label recomputed; no coordinates |
| `tools/verify_part2.py` (Part II) | 11 (P5) | `rtsim/` unchanged against main; calibration rate = the grid value closest to E23's midpoint, detention inside E23's band; every fitted cost curve recomputed from the sweep (increasing, convex, cost per rake non-decreasing) and >= 95 % of sweep points within their 95 % interval; lines per shed = fewest stable at the busiest month; run 1 = P4 main, run 3 saves the same, switching never raises the optimum; hand-solved two-shed case (18 without congestion, 19 with); main plan rebuilt from the flows (objective, 30 km rule, switching cost from the station master, stable range, demand); C4 moved share and label recomputed; validation reported shed by shed; F2 (post-run): switching gain, its observed-routes part, the slab/charges split and the register's DKAE vs SPGJ comparison recomputed; no coordinates |
| `tools/verify_part2.py` (Part II) | 8 (P6) | lot sizes and cell demand recomputed from the register, `rtsim/` unchanged; inventory term, best option and recovery recomputed by hand for three cells, low-volume shares recomputed; game: v(all) = P4 system-wide saving, two stand-alone costs rebuilt with an LP here, Shapley over all 720 orders, EPM inside the core; hand-solved symmetric 3-player game; tariffs: base reproduces P2/P3/P4, T1 recomputed from the busy-season head, T2 zero exactly when every OD within 90 km has a rebate; C5 label; post-run labels (transfers vs real recomputed, 9 value x rate rows recomputed by rescaling); no coordinates |
| `verify_damage.py` | 13 | enabled with p = 0 reproduces L0 and L1 exactly; repairs raise detention and the pre-loading gap; repairs run in parallel with M4; detach removes every unfit wagon, inside the billed window; return-rake: wait rises by at least the lead time, free-time clock starts after the rejected visit; event chain in order; line never over capacity incl. rejected visits; loading damage repaired between loading end and release; detention rises with damage rate; every damage event has an owner |

**Regression rule.** Before trusting any change, run the experiments into a fresh folder and run
`python tools/compare_outputs.py <old_results> <new_results>`. A refactor must report `ALL IDENTICAL`.
This repo was itself checked this way against the replayed original code (§7).

---

### Rebuilding the report and the deck
```bash
cd thesis/mtp1 && python figures/gen_figs.py ../../results && python audit_numbers.py ../../results \
  && latexmk -pdf main.tex                         # 41 pages, 122/122 numbers
cd presentation/mtp1 && node build_deck.js         # needs pptxgenjs; PPTX_SKILL_DIR=<pptx skill> also applies the theme
```

## 5. Experiment → output map

| Runner | Experiments | Outputs in `results/` |
|---|---|---|
| `run_layer0.py` | policy comparison; attribution; load sweep; line sweep; free-time sweep | `layer0_results.png`, `layer0_policy_summary.csv`, `layer0_attribution.csv`, `layer0_capacity_sweep.csv`, `layer0_freetime_sensitivity.csv`, `layer0_load_sweep.csv`, `l0.log` |
| `run_layer1.py` | calibration; E1 ablation; E2 digitalisation; E3 mechanism (on M6); attribution | `layer1_results.png`, `layer1_E1_ablation.csv`, `layer1_E2_digitalisation.csv`, `layer1_E3_mechanism.csv`, `layer1_attribution.csv`, `l1.log` |
| `run_layer2.py` | E4 lane; E5 appointments × gate servers; E6 fairness; E7 M1 variance → hard infeasibility | `layer2_results.png`, `layer2_E4_lane.csv`, `layer2_E5_appointments.csv`, `layer2_E6_fairness.csv`, `layer2_E7_stochastic_rake.csv`, `l2.log` |
| `run_layer3.py` | E8a control (calendars off); E8b ladder FCFS/SPT/COST/CNP/CP-SAT; E9 disruption; E10 ageing weight | `layer3_results.png`, `layer3_E8_ladder.csv`, `layer3_E9_disruption.csv`, `layer3_E10_fairness.csv`, `l3.log` |
| `decompose.py` | E11 decomposition with the valid lower bound | `layer3_E11_decomposition.csv`, `decompose.log` |
| `run_layer4.py` | E12 nine interventions; E13 terminal type; E14 free time × penal; E15 break-even | `layer4_results.png`, `layer4_E12_interventions.csv`, `layer4_E13_terminal_type.csv`, `layer4_E14_pricing.csv`, `l4.log` |
| `run_layer5_sensitivity.py` | S1 OAT bounds (39 params x 5 levels); S2 27 conditions; S3 Morris (20 trajectories); S4 envelope | `layer5_results.png`, `layer5_tornado_cost.png`, `layer5_S1_oat_levels.csv`, `layer5_S1_bounds.csv`, `layer5_S2_conditions.csv`, `layer5_S3_morris.csv`, `layer5_S4_envelope.csv`, `l5.log` |
| `tools/od_table.py` (Part II P0) | OD table, station master, cement markets | `results/part2/P0_*.csv`, `P0_summary.json`, `p0.log`; cache `data/processed/part2_station_master.csv` |
| `part2/p1_jbct_ced.py` (Part II P1) | door-to-door cost JBCT -> CED, rail vs road; V1, V2, LOMO, stress test | `results/part2/P1_cost_items.csv`, `P1_scenarios.csv`, `P1_oat.csv`, `P1_breakeven.csv`, `P1_v1_validation.csv`, `P1_v1_by_lead.csv`, `P1_v1_by_market.csv`, `P1_v1_road_km.csv`, `P1_v1_groups.csv`, `P1_v9_sensitivities.csv`, `P1_v2_curve.csv`, `P1_v2_bands.csv`, `P1_lomo.csv`, `P1_stress.csv`, `P1_summary.json`, `p1.log`; figures `fig_p1_door_to_door`, `fig_p1_validation` (.pdf/.png) |
| `part2/p2_cement_markets.py` (Part II P2) | the 27 cement markets on the P1 v9 base model, three groups, C1 and C2 | `results/part2/P2_od_costs.csv`, `P2_markets.csv`, `P2_groups.csv`, `P2_summary.json`, `p2.log`; figure `fig_p2_groups` (.pdf/.png) |
| `part2/p3_uncertainty.py` (Part II P3) | uncertainty over declared input ranges (inner and full; 2,000 Latin-hypercube draws each); C1 and C2 decided by the rules in `docs/P3_DESIGN.md` | `results/part2/P3_draws.csv`, `P3_groups.csv`, `P3_markets.csv`, `P3_od_robustness.csv`, `P3_c2_seed_check.csv`, `P3_summary.json`, `p3.log`; figure `fig_p3_uncertainty` (.pdf/.png) |
| `part2/p4_reassignment.py` (Part II P4) | 72 re-assignment LPs for claim C3 (W/S x R/M-East/M-National x OBS/EST p10-p90 x headroom 0/10/25 %) | `results/part2/P4_runs.csv`, `P4_markets.csv`, `P4_flows.csv`, `P4_duals.csv`, `P4_arcs.csv`, `P4_flow_ranges.csv`, `P4_dest_cap.csv`, `P4_summary.json`, `p4.log`; figure `fig_p4_reassignment` (.pdf/.png) |
| `part2/p4b_groups_tariff.py` (Part II P4b) | corporate groups (date-aware): W-firm, W-group, S for R / M-East / M-National; class 140A tariff validation and the tariff re-run of the W R ranking | `results/part2/P4B_groups.csv`, `P4B_group_runs.csv`, `P4B_tariff_slabs.csv`, `P4B_tariff_validation.csv`, `P4B_tariff_runs.csv`, `P4B_tariff_markets.csv`, `P4B_summary.json`, `p4b.log` |
| `part2/p5_goods_shed.py` (Part II P5) | goods-shed unloading profile (calibration, sweep for 1-2 lines x today / package A), convex cost curves, 12 LP runs (5 main runs, 5 ranges, 2 system-wide context), C4 measures, flow ranges, validation | `results/part2/P5_calibration.csv`, `P5_sweep.csv`, `P5_curves.csv`, `P5_sheds.csv`, `P5_runs.csv`, `P5_flows.csv`, `P5_flow_ranges.csv`, `P5_validation.csv`, `P5_f2_switched_flows.csv`, `P5_f2_dkae_spgj_register.csv` (post-run), `P5_summary.json`, `p5.log` |
| `part2/p6_levers.py` (Part II P6) | levers for C5: inventory per firm-market cell with four lot options, 64-coalition cost-split game (Shapley, EPM, core), 8 tariff scenarios | `results/part2/P6_cells.csv`, `P6_game.csv`, `P6_allocation.csv`, `P6_tariffs.csv`, `P6_transfers_vs_real.csv`, `P6_value_range.csv` (post-run), `P6_summary.json`, `p6.log` |
| `tools/analyse_rr_register.py` | F0 code tables; F1 commodity profiles; F2 charges; F3 monthly tonnes; F4 model parameters; F5 coal by wagon type | `results/field/*` + `data/processed/terminal_*.csv` (git-ignored) |
| `run_layer5b_hours_sweep.py` | detention, demurrage, breach for 8, 9, …, 24 terminal hours a day | `layer5b_hours_sweep.csv`, `layer5b_hours_sweep.png`, `l5b.log` |
| `run_layer6_commodities.py` | C1 baseline per commodity; C2 8 levers x 10 commodities + classes (S3 silo for bulk only); C3 per-commodity tornado; C4 labour break-even; C5 labour cost vs demurrage (published handling rates, two pay models) | `layer6_results.png`, `layer6_C1_..C5_*.csv`, `l6.log` |
| `run_layer7_sufficiency.py` | O1 saving per intervention with each omitted factor; O2 rank stability (Kendall τ, top-3, procedure/capital) | `layer7_results.png`, `layer7_O1_sufficiency.csv`, `layer7_O2_rank_stability.csv`, `l7.log` |
| `run_layer8_breakdown.py` | B1 segments; B2 cause split of the billed window; B3 money (IR bands, data leak, per year, wagons, capacity); B4 Shapley; B5 2^5 factorial; B6 parties; B7 wagon damage; B8 RR + payment digital | `layer8_B0..B8_*.csv`, `layer8_results.png`, `l8.log`, `prof/Fig8-10` |
| `run_layer9_capacity.py` | K1 traffic sweep (6 configs × 292, 250–1600 rakes/yr; 200 rakes, warm-up 20, 30 reps); K2 ceiling Λ = 8760/H̄, same-service capacity R* (wait ≤ today's at 292), utilisations; K3 Pollaczek–Khinchine check (as modelled and offices all open) | `layer9_K1_traffic_sweep.csv`, `layer9_K2_capacity.csv`, `layer9_K3_queue_check.csv`, `layer9_results.png`, `l9.log` |
| `tools/make_slide_charts.py` | slide figures | `slide_decomposition.png`, `slide_calibration.png`, `slide_procedural_vs_capital.png` |

Operating points: L0/L1 use the default 50 rakes, 30 reps, arrival gap exp(30 h).
L3, L4 and E11 use 25 rakes, gap 22 h (measured line hold 17.9 h, so ρ ≈ 0.8: contended but stable). At 18 h the line saturates (ρ ≈ 1.07).
L5–L8 use 50 rakes (warm-up 5), 30 reps, gap exp(30 h) = 292 rakes/yr. L9 uses 200 rakes (warm-up 20), 30 reps, gap exp(8760/R) for R = 292 and 250–1600 rakes/yr.

---

## 6. Recipes: where a new feature goes

| Want to… | Do this | Do NOT |
|---|---|---|
| change a rate or duration | edit `config.py` / `admin.default_steps()`, update `calibration.py` status, re-run `run_all.sh quick` | hard-code a number in a runner |
| add a dispatch rule | write `def myrule(cfg): def f(rake, ctx): return score` in `policies.py`, add to `REGISTRY` | use `simpy.PriorityResource` (freezes bids) |
| add a scenario | in a runner: `scenario(cfg, "label", **{"resources.crews": 2})` or an admin helper (`digitalise([...])`) | copy the model |
| add a parameter to the sensitivity | one `add(...)` line in `catalogue()` of `run_layer5_sensitivity.py` (id, group, label, unit, status, base, 5 levels, apply-function, range basis) | forget to include the base value among the levels (check 2 relies on it) |
| **cost–benefit / labour vs demurrage** | add cost fields (crew cost/h, capital annuities) to `ChargeConfig` tagged ASSUMED; compute net = Δdemurrage + Δidle − Δlabour in `accounting` or the runner; report break-even cost per lever | invent a capital cost without tagging it |
| **scaling (more ore)** | sweep `rake.arrival_gap` mean (×1.0 → ×2.0 volume) × resources; log utilisation of line/loco/crew/gate/stockyard/admin offices; report which saturates first | read "more rakes" as the only change; commodity mix shifts too |
| add / change a commodity | one dict in `PROFILES` of `run_layer6_commodities.py` (data fields refresh from `results/field/` automatically); for a MIXED terminal later: add `commodity` to `Rake` and draw it from the field mix | branch on commodity inside `terminal.handle` with magic numbers |
| **field data** | `tools/rr_register.py` (decode; fix a code by editing its table) → `tools/analyse_rr_register.py` → use `results/field/F4_model_parameters.csv` values in profiles/config with status EMPIRICAL in `calibration.py`; keep the TERI guard until detention data exists | hand-edit decoded values in results/ (raw data itself is committed, not confidential) |
| **wagon damage** | `scenario(cfg, 'dmg', **{'damage.enabled': True, 'damage.p_defect_per_wagon': 0.01, 'damage.unfit_policy': 'detach'})`; all rates in `DamageConfig` are ASSUMED until field data exist | put damage logic in `terminal.handle` outside the `if self.damage` branches (keeps outputs byte-identical when off) |
| **add a Part II layer (P1+)** | module in `part2/`; checks as a new function in `tools/verify_part2.py`; outputs in `results/part2/`; one step in `run_all.sh` `part2()`; inputs tagged REGISTER / COSTDATA / RULE / RTSIM / CITED / ASSUMED | edit anything under `rtsim/` (use its public functions) or commit coordinates from `data/external/` |

---

## 7. Provenance of this repository (how it was rebuilt)

- The original work happened in a claude.ai chat. On 22-Oct-2026 the code was **replayed from
  that chat's tool calls in order** (create-file and patch steps of turns 61–91). It was checked
  at waypoints: detention 15.70 ± 0.31 h after turn 67 and the E11 decomposition after turn 73
  both matched the chat to two decimals.
- The chat's last full export (turn 75, `outputs/rtsim/`) was then recovered and used as the
  authority. **15 of 16 package files are byte-identical to it.** `calibration.py` differs only
  by the later turn-91 label fix ("5:00 + 2:00 + 1:00 = 8:00"). `optimiser.py` is the original
  verbatim, including an **unused draft `time_indexed_bound()`** (see below). The six runners
  differ only by one added line (`import _bootstrap`), which relocates outputs to `results/`.
- Against that export's CSVs: Layer 0, E9, E10, E11 and all Layer 4 tables are **bit-identical**.
  Layer 1–2 tables differ (they predate two later fixes, see below).
- Full re-run of the final code reproduces Layer 3, Layer 4 and E11 **exactly** (E8a 10.37/10.64,
  E10 161.2 → 108.1, the whole E12 table, 41.43/11.07/36.90/9.18/5.84).
- Clean repo vs replayed original, every CSV compared with `tools/compare_outputs.py`:
  **19 of 20 tables bit-identical**. The one exception is the **CP-SAT row of E8b**
  (`layer3_E8_ladder.csv`: 40.38 vs 40.08 h), explained in the next item.

### Known non-determinism (inherited from the original code; not a refactor effect)
`optimal_sequence()` runs CP-SAT with a **wall-clock** limit (`max_time_in_seconds`, 4–6 s in
`run_layer3.py`) and **8 parallel workers**. When the solver stops at FEASIBLE rather than
OPTIMAL, the incumbent depends on machine speed and thread timing. Solving the same instance three
times in one process gave two different schedules. Effects:
- E8b CP-SAT row and E9 CP-SAT values may move slightly between runs and machines. Neither is
  quoted, because with calendars on CP-SAT is *not* a bound (that is the finding).
- `waiting_lower_bound` reads `BestObjectiveBound`, and E8a/E11 solved to OPTIMAL, so the quoted
  bound results are stable.
- If bit-reproducibility of those rows is ever needed: `num_search_workers = 1`, a fixed
  `random_seed`, and `max_deterministic_time` instead of wall time. This changes those rows once,
  so record it as a deliberate change.
- Layers 1–2 regenerate slightly differently from the mid-term charts. Those charts were made
  in turn 67, before the BOXN 58.08 t fix (turn 69) and the entity-keyed RNG fix (turn 71), and
  never refreshed. Use the regenerated `results/` versions (details in PROJECT_STORY §7.2).

### Unused draft in `optimiser.py`
`time_indexed_bound()`, `_hold_if_placed_at()`, `_calendar_elapsed()`, `extract_admin_work()`
and `_work_in_span()` (bottom of the file) are a **draft calendar-aware, time-indexed CP-SAT
model**: an hourly grid, with duration a function of start time via `AddElement`. No experiment
or check calls them, and they are unverified. As written, the function returns a *schedule*
(ranks) rather than a proven bound. It is the natural starting point for the "tight bound"
future work, but needs its own verification checks (bound ≤ every policy; agreement with
`waiting_lower_bound` when calendars are 24/7) before any number from it is quoted.

### Old files you can now discard
`siding_sim*.py` (kept once in `archive/prototypes/`), `siding_rake_log_*.csv`, `summary_v*.csv`,
`reps*_*.csv`, `siding_*comparison.png`, `siding_v3_optimal.png` (pre-rtsim prototype outputs);
every earlier `README.md` / `README (1).md` / `calibration_report.txt` copy (stale counts such as
"13.6 h", "16 CITED, 2 TYPICAL", "Layers 0, 1 and 2"); per-layer zips from the chat. The single
source of truth is this repository.

### Known cosmetic drift (no effect on results)
- `AdminStep.gates` strings for M2 ("loading_start") and M7 ("removal_start") are documentation
  only. The real join points are in `terminal.py` (M2 after M4; M7 after removal → departed).
- `policies.py` docstring says "Layer 4 will add CP-SAT…". These were added in Layer 3 (`optimiser.py`).
- `admin.py` header lacks the calibration note that the chat intended to add (that patch never
  matched). The note is in PROJECT_STORY §0 item 4.
