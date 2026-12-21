# Freight-optimization: rake detention at an Indian Railways freight terminal

M.Tech (Industrial & Systems Engineering) thesis project, IIT Kharagpur. Ayan Ahmed (22MF3IM04),
supervised by Prof. Biswajit Mahanty. *Analysis of operational, commercial and managerial
constraints at a freight terminal, and solutions for quick release of rolling stock.*

**Question.** A rake (a train of 50–58 wagons) waits at a private siding much longer than its
loading takes. Where does that time go, who causes it, what does it cost, and which fix pays most?

**Method.** We built a discrete-event simulation (Python + SimPy) of a coal loading siding. It
follows IR rules exactly (MoR Demurrage Compendium, 03.04.2024). It is built in layers, and every
layer is checked before the next is added. Detention is calibrated to TERI's 14–17 h benchmark
(calibrated, not yet validated: siding time logs are awaited). Commodity profiles come from Eastern
Railway's inward freight register: 220,395 consignments, Jan 2022 – Aug 2026.

---

## What we found

| # | Finding | Number | Where |
|---|---|---|---|
| 1 | The calibrated model lands in the published detention band | **15.53 ± 0.33 h** per rake (TERI benchmark 14–17 h); physical work alone is only 4.05 h | `results/l1.log` |
| 2 | Paperwork is the main cause, not track or equipment | admin **78%** of waiting (office hours 73%, rework 11%), sequencing ≤ 8%, irreducible 14% | `layer3_E11_decomposition.csv` |
| 3 | Procedure beats capital | digitalising admin saves 8.98 h/rake; a 2nd line + 2nd crew saves 0.58 h → **≈ 15.5×**; a 2nd line alone does not help (+0.28 h, n.s.) | `layer4_E12_interventions.csv` |
| 4 | The client pays for others' delay | rake time: terminal 73.5%, client 23.7%, railway 2.9%, yet the client pays the demurrage | `layer1_attribution.csv` |
| 5 | Single biggest factor | terminal hours 8 → 24 h/day: **31.9 → 10.7 h**; each hour from today's 16 h: −1.2 h (diminishing); loading rate over its published range (payloader → silo) 17.7 → 11.1 h; all factors together: 3.5–51.4 h | `layer5_S1_bounds.csv`, `layer5b_hours_sweep.csv` |
| 6 | Pricing changes the bill, not the time | free time / penal rate: ₹1.77 → 3.54 M, detention unchanged (0 h) | `layer4_E14_pricing.csv` |
| 7 | General vs material-specific levers | 24/7 terminal and digital release help **all 10 materials** (−4 to −6 h); precise loading and silo loading (−4.3 to −5.0 h) matter only for bulk | `layer6_C2_levers.csv` |
| 8 | When extra labour pays | 50% faster loading is worth **₹10.5k–35.6k per rake** in demurrage = ₹5.5/t (bulk), ₹9/t (bagged): pays if labour is paid per tonne; per full shift only bulk ≈ breaks even | `layer6_C4_…`, `layer6_C5_labour_vs_demurrage.csv` |
| 9 | Fair dispatch is free | Contract-Net ageing cuts the worst-case wait by 33% (161 → 108 h) at ≈ 0 cost to the mean | `layer3_E10_fairness.csv` |
| 10 | The variable set is sufficient for ranking | 8 omitted-factor stress tests (extra delays, +50% traffic, disruptions, errors ×2, all together): ranking of all 6 interventions unchanged (Kendall τ = 1.00) | `layer7_O2_rank_stability.csv`, `docs/VARIABLE_SELECTION.md` |
| 11 | Where the 17 h come from (coal) | 4.7 loading + 5.9 paperwork work + 1.1 rework + **5.4 waiting for the office to open**; package A (24/7 + digital release) → 9.5 h, demurrage ₹89.8k → ₹19.7k per rake | `layer8_B2_cause_split.csv`, `layer8_B3_money.csv` |
| 12 | Damaged wagon: detach, don't return | sending the whole rake back ties up 2.3–2.6× the wagon time of detaching the bad wagon (damage rates ASSUMED) | `layer8_B7_damage.csv` |
| 13 | Procedure also adds capacity; a second line adds more | at today's 35 h wait the coal siding takes **292 rakes/yr today, 556 with package A (+90 %, no construction)**, 732 with C, 710 with a 2nd line + crew, 1,262 with A + 2nd line; the line is the bottleneck throughout (crew ≤ 34 %, loco ≤ 29 %); simulated queue matches Pollaczek–Khinchine (0.91–1.03) when offices are open | `layer9_K2_capacity.csv`, `layer9_K3_queue_check.csv` |

Rule for quoting: a number that depends only on CITED or DERIVED parameters is a figure. A number
that touches an ASSUMED parameter (admin durations, truck volumes) is a direction or ranking only.
`python -m rtsim.calibration` lists all 29 parameters (18 cited, 1 derived, 10 assumed).

---

## How the code is organised

```
rtsim/          the model (an importable package)
experiments/    one script per layer; each writes its CSVs/PNGs to results/
tools/          field data decoding, figures, checks
data/raw/       ER RR register 2022–26 (56 monthly FOIS exports)
results/        every output, committed so it is viewable on GitHub
docs/           project story, codebase guide, git workflow
archive/        Phase-1 prototypes (history only, not used)
```

### `rtsim/`: the model

| File | Layer | What it does |
|---|---|---|
| `config.py` | 0 | every parameter as frozen dataclasses; `scenario()` builds variants |
| `distributions.py` | 0 | duration distributions; per-entity random streams (common random numbers) |
| `eventlog.py` | 0 | event log: the single source of truth for every timestamp and responsible party |
| `terminal.py` | 0 | rakes, lines, locos, crews; arrive → place → load → release → remove; `simulate()` |
| `accounting.py` | 0 | durations, graded demurrage, IR charges, P&L, attribution, KPIs |
| `policies.py` | 0/3 | dispatch rules: FCFS, SPT, LPT, cost-priority, Contract-Net (`cnp`) |
| `experiment.py` | 0 | replications, paired comparisons, 95% CIs |
| `admin.py` | 1 | paperwork steps M1–M8 with office-hour calendars and rework loops, gating the physical chain |
| `trucks.py` | 2 | road side: trucks, gate, one-way lane, appointment system, M8 |
| `optimiser.py` | 3 | CP-SAT optimal sequence and valid lower bound |
| `damage.py` | opt. | wagon damage at the siding (minor / repaired / unfit → detach or return rake); OFF by default |
| `calibration.py` | – | provenance table: each parameter's value, source and status |
| `verify*.py` (5 files) | – | 70 integrity checks (18 + 13 + 12 + 14 + 13 damage) |

### `experiments/`: one script per question

| Script | Answers |
|---|---|
| `run_layer0.py` | Physical only: capacity, load rate, free-time and dispatch sweeps |
| `run_layer1.py` | Add paperwork: baseline 15.53 h, ablation, digitalisation, attribution |
| `run_layer2.py` | Add trucks: lane, appointments, fairness, stochastic rakes |
| `run_layer3.py` + `decompose.py` | Optimiser ladder, disruption, fairness, waiting decomposition (E11) |
| `run_layer4.py` | Nine interventions, terminal types, pricing levers (E12–E14) |
| `run_layer5b_hours_sweep.py` | Detention for every length of the terminal day, 8–24 h (Fig. 7) |
| `run_layer5_sensitivity.py` | Each of 39 parameters and 27 conditions alone: bounds, Morris screening, envelope |
| `run_layer6_commodities.py` | 10 materials from field data: which levers are general vs material-specific; labour break-even and labour cost (C5) |
| `run_layer7_sufficiency.py` | Are the variables enough? Adds omitted factors and checks whether the ranking of interventions changes |
| `run_layer8_breakdown.py` | **Breakdown**: every hour and rupee per package (segments, causes, IR bands, Shapley split, parties, wagons, capacity) + wagon-damage scenarios |
| `_bootstrap.py` | Path helper (repo root on `sys.path`, output to `results/`) |

### `tools/`: data and figures

| File | What it does |
|---|---|
| `rr_register.py` | Loads, cleans (rules C1–C5) and decodes the FOIS register; code tables graded A/B/C |
| `analyse_rr_register.py` | Per-commodity profiles and model parameters → `results/field/F0–F5` |
| `verify_extensions.py` | 37 checks on Layers 5–9 and the field data |
| `make_slide_charts.py` | Mid-term slide figures |
| `make_prof_charts.py` | Ten supervisor figures (Fig1–Fig10) → `results/prof/` |
| `compare_outputs.py` | Proves a refactor changed no number (`ALL IDENTICAL`) |
| `dry_run_two_rakes.py` | Prints one replication event by event (for understanding/debugging) |

### How the pieces connect

```
config ─► terminal (+admin, +trucks) ─► eventlog ─► accounting ─► experiment ─► experiments/*.py ─► results/
               ▲                                                       ▲
           policies / optimiser                         data/raw ─► rr_register ─► analyse_rr_register ─► Layer 6
```

---

## Run it

```bash
pip install -r requirements.txt
bash run_all.sh quick               # 70 model checks + provenance table (~1 min)
bash run_all.sh                     # regenerate everything in results/ (~15 min, 2 cores)
bash run_all.sh part2               # Part II on cement: P0-P6 tables and figures + 109 checks (~5 min)
bash run_all.sh part2-case <case>   # Part II on another case: inputs/<case>.json (same code; P7)
python tools/dry_run_two_rakes.py   # watch one simulation, event by event
```

Integrity: **107/107 checks pass** (70 model + 37 extensions); Part II adds its own checks in
`tools/verify_part2.py` (28 for layer P0, 24 for layer P1, 7 for layer P2, 9 for layer P3, 14 for layer P4, 7 for layer P4b, 11 for layer P5, 8 for layer P6, 1 for the figure files).

## Part II (MTP-2): door-to-door cost over origin-destination pairs

Which origin -> terminal -> market choices minimise door-to-door cost per tonne (truck first/last mile + terminal +
rail), how much could be saved against today's flows, and which levers matter most. First case: Eastern Railway
cement delivered through goods sheds; Part I's simulation enters as the terminal (congestion and capacity) module.
Layer P0 (done): `tools/od_table.py` builds the OD table of the register (6,454 pairs), a graded station master
(public sources, see `data/part2/README.md`) and the 27 cement goods-shed markets -> `results/part2/`.
Layer P1 (final round v9): `part2/cost.py` prices each leg from its own source (CWC
goods-shed transfer, NCAER small/medium-truck city delivery, NCAER/TERI long-haul distance classes, road alternative by market type from the Kolkata
truck-entry rule) and `part2/p1_jbct_ced.py` compares, per tonne, Nuvoco cement JBCT -> CED (Kolkata goods shed)
-> customer 10/20/30 km away by rail with the same trip by road, with truck size as a sensitivity. The same model is
validated on all 27 ER cement markets: V1 (revealed preference), V2 (two-sided, against published cement evidence),
leave-one-market-out, and an omitted-factor stress test -> `results/part2/P1_*`, figures `fig_p1_door_to_door.pdf`,
`fig_p1_validation.pdf`. Results rest on ASSUMED inputs in places, so they are directions, not exact rupees.
P1 tuning is closed after the final round v9 (stop rule). Its V1-vs-V2 conflict is reported as a finding: V1 (real ER
flows) passes for the Kolkata and non-metro >= 300 km groups and fails for non-metro < 300 km, while V2 (general
all-India thresholds, not ER-specific) puts the model's 50 % crossing at 170 km instead of 250 km. Below ~300 km in
non-metro markets rail and road are near cost parity (55 % of those tonnes within +/- 15 % of the road cost), so
non-cost factors (sidings, dealer networks, rake contracts; H8) likely decide the mode (claim ledger v9-v11).
Layer P2: `part2/p2_cement_markets.py` runs the v9 base model over all 427 cement ODs and 27 markets and
reports three groups separately; the non-metro < 300 km group is directions only -> `results/part2/P2_*`, figure
`fig_p2_groups.pdf`.
Layer P3 (uncertainty; design declared before running in `docs/P3_DESIGN.md`): `part2/p3_uncertainty.py` moves seven
inputs over their declared ranges (2 x 2,000 Latin-hypercube draws) and decides C1 and C2 by the declared rules:
C1 (ends >= line haul for most tonnes) is dropped: with a 10-30 km last mile the ends cost 326-509 Rs/t (P5-P95)
against a tonne-weighted rail freight of 749 Rs/t, so rail freight, not the ends, dominates. C2 (break-even lead in
the 250-700 km band) is BORDERLINE/UNDECIDED: 51.45 % of the full-range draws (95 % Monte Carlo interval 49.3-53.6 %)
under the run seed and 53.8 % (51.6-56.0 %) under the declared seed; median break-even 261-267 km, at the lower
edge of the band. The base verdict holds in >= 80 % of full-range draws for 100 % of the
Kolkata tonnes, 92 % of the non-metro >= 300 km tonnes and only 44 % of the non-metro < 300 km tonnes
-> `results/part2/P3_*`, figure `fig_p3_uncertainty.pdf`.
Layer P4 (re-assignment LPs for claim C3; pre-registered in `docs/P4_PREREGISTRATION.md` before any code):
`part2/p4_reassignment.py` solves 72 transport LPs on today's cement demand and origin tonnes. Re-assigning each firm's
own origins (rail only, observed arcs, no spare capacity) saves Rs 12.5 cr/yr = Rs 21.7/t, 2.9 % of today's
Rs 431.7 cr/yr rail freight bill and 1.9 % of door-to-door cost: firms are near-optimal in their own origin choice.
Pooling origins across firms saves 8.8 % (Rs 65.8/t); two-thirds of that needs inter-firm swaps (to C5) with firm = consignor code, 60 % with firm = corporate group (P4b). The optimal
flows are unique in practice (no arc can vary by more than 194 t across optimal solutions). Rail-only results do not depend on the truck schedule;
allowing road raises the within-firm saving to Rs 28-38 cr/yr (East / National), mostly from road below 300 km,
which is direction only. C3 is WEAKENED: the market ranking of the saving is not stable once estimated arcs are added
(min Kendall tau 0.63 < 0.7) -> `results/part2/P4_*`, figure `fig_p4_reassignment.pdf`.
Layer P4b (corporate groups and the IR tariff; pre-registered in `docs/P4B_PREREGISTRATION.md` before any code):
`part2/p4b_groups_tariff.py` merges consignor codes into corporate groups only where an opened source shows common
ownership (Ambuja-ACC, Nuvoco, Dalmia; date-aware, one period in 2022-26). Of the Rs 25.5 cr/yr cooperation gap,
Rs 2.6 cr/yr (10 %) lies within one group and Rs 22.8 cr/yr is truly inter-firm (the upper bound for C5). The class
140A slab rates (FOIS, cross-checked with the register) reproduce the charged rate of every rate-valid cement RR and predict OD freight
better than the P1 fit (MAPE 5.35 % vs 5.96 %); re-pricing estimated arcs with the tariff raises the Kendall taus
(min 0.67), so C3 stays WEAKENED -> `results/part2/P4B_*`.
Layer P5 (goods-shed congestion and shed switching, claim C4; pre-registered in `docs/P5_PREREGISTRATION.md`):
`part2/p5_goods_shed.py` builds an rtsim goods-shed unloading profile (42 BCN wagons, manual unloading calibrated to
TERI's 14:34-18:40 h unloading detention), fits the waiting cost per shed as a convex curve in rakes/day, and adds it
with shed switching within 30 km to the P4 LP. At today's volumes congestion barely changes the plan (0.01 % of tonnes
move; C4 DROPPED). The Rs 2.5 cr/yr that shed switching seems to add is an estimation artefact: 91 % rests on
estimated routes priced at average charges, and the register shows SPGJ dearer than DKAE. Key Part I link (direction,
ASSUMED rake idle cost): package A cuts the waiting cost at the 27 sheds from Rs 24.9 to 13.4 cr/yr, a cut of
Rs 11.5 cr/yr, close to what within-firm re-assignment saves (Rs 12.5-15 cr/yr) -> `results/part2/P5_*`.
Layer P6 (levers for claim C5; pre-registered in `docs/P6_PREREGISTRATION.md`): `part2/p6_levers.py`. For the 145
firm-market cells below one rake a month (21.5 % of tonnes) the full-rake inventory term is about 12 % of door-to-door
cost, but mini and two-point rakes recover only 22 % of it under today's 5 % supplements (49 % without them).
Cooperation between the top five groups and the rest adds Rs 19.9 cr/yr (87 % of the inter-firm bound) with a
non-empty core (Shapley and the Equal Profit Method both stable), framed as logistics-only swaps through a neutral
party after a competition-law review (CCI cement cartel orders 2012, 2016). Waiving the busy-season charge moves
Rs 38.7 cr/yr from IR to shippers (a transfer; its real effect is about Rs 0.7 cr/yr). C5 WEAKENED ->
`results/part2/P6_*`.
Layer P7 (one pair -> any pair; pre-registered in `docs/P7_PREREGISTRATION.md`). Step A: the case values
live in `inputs/<case>.json`, read through `part2/case.py` (two that P7 found still in the code were moved by P7R). Cement is
`inputs/cement_er.json` (all 85 cement outputs byte-identical after the refactor). Another case runs with
`PART2_CASE=<case>` or `bash run_all.sh part2-case <case>`; its outputs go to the case's `out_dir`, and the checker
records its case facts instead of asserting them. Step B (`docs/P7_PREREGISTRATION.md` section 10): the strict test on
14 ER coal destinations (166.3 Mt) was not met (one code change was needed and P5 stopped). The revised test
(`docs/P7R_PREREGISTRATION.md`) allowed three declared fixes (shunting locos as an input, a relative check tolerance,
break-even intervals) and passed: coal runs P0-P5 and every check passes -> `results/part2_coal_mtps14/`. Across both
commodities, re-assigning each firm's own origins saves 2.9 % (cement) and 2.34 % (coal) of the rail bill, and
89.6 % / 82.7 % of the system-wide gap needs cooperation between independent firms (finding K2, a direction).
Layer P8 (validation and synthesis; `docs/P8_PREREGISTRATION.md`): an independent re-derivation of the key numbers, an
audit of every number and count word in this README and the reporting documents (`tools/audit_part2_docs.py` ->
`results/p8/AUDIT.md`), the final claim ledger `docs/CLAIM_LEDGER.md` and a one-page summary
`docs/RESULTS_AND_LIMITS.md`.

## Data

`data/raw/RR_base_IN_freight_details/<year>/<Mon YY>.xls[x]` holds the Eastern Railway inward
freight register (RR base), Jan 2022 – Aug 2026: 56 files, 508.5 Mt. It gives money, volume,
commodity, wagon type and overloading. It has **no** placement or release timestamps, so it cannot
calibrate detention hours; for that we are waiting on terminal time logs. See `data/README.md`.

## Read next

- `docs/PROJECT_STORY.md`: how the project started, the mid-term, current state, next steps, numbers to quote.
- `docs/CODEBASE.md`: every file in detail, event chain, recipes for adding features.
- `docs/VARIABLE_SELECTION.md`: why these variables, where each candidate factor is, and the sufficiency test.
- `docs/BREAKDOWN_REPORT.md`: where every hour and rupee comes from, wagon damage, engine assessment.
- `docs/WORKFLOW.md`: branches, tags, how to save changes.
- `thesis/mtp1/`: the MTP Part I report (LaTeX, 41 pages, signed 12-Nov-2026), figure and number-audit scripts, errata.
- `presentation/mtp1/`: the MTP-1 final deck (13-Nov-2026), its generator, and the script and Q&A bank.

Milestone tags: `v1.0-midterm-model` (Layers 0–4) · `v1.1-sensitivity-commodities` (Layers 5–6 + field data).

**Next (MTP Part II):** validation against siding time logs, implementation cost and payback, capacity for other commodities, final thesis (fix the MTP-1 errata).
