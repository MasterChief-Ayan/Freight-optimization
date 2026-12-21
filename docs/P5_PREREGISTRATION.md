# P5 pre-registration: goods-shed congestion and shed switching (claim C4)

**Status: FROZEN, 21-Dec-2026**, after Ayan's decisions D1-D4 (section 7) and before any P5 code or run. Section 8
fixes the details. One run; results are reported as they come.

**Claim C4 (H5, H10):** receiving-terminal waiting, convex in rakes/day and taken from an rtsim goods-shed unloading
profile, spreads the cost-optimal flow across goods sheds; Part I's procedural package raises the throughput at which
this happens.

## 1. Data facts (REGISTER; computed before drafting, 21-Dec-2026)
- Scope as P2-P4: 17,601 cement RRs to the 27 goods-shed markets, 2022-01-01 to 2026-08-31 (1,704 days).
- **An RR is not a rake.** Median 21 wagons per RR. Same-day RRs on one OD form 12,900 groups; their most common size
  is 42 wagons (3,884 groups), the BCN rake. Unit used: **rake-equivalent = wagons / 42** (DERIVED).
  9,714.5 rake-equivalents, 5.70 per day in all.
- **Rate per shed (rake-equivalents per day, whole window / busiest month):** CED 1.00 / 1.60; DKAE 0.77 / 1.17;
  TKLE 0.64 / 0.98; MLDT 0.59 / 1.07; NACC 0.48 / 0.93; SGV 0.44 / 0.74; KNJ 0.375 / 0.70. The other 20 sheds take
  0.22 per day or less.
- The RR date is the booking date at the origin. Arrival at the shed is not in the register (no timestamps), so the
  arrival process at a shed is ASSUMED: Poisson, as Part I measured at receiving sidings (VMR 0.7-1.7).
- **Neighbouring sheds** (straight-line km between station points, DERIVED from the station master; coordinates are
  not committed):
  - 18 of the 27 sheds have another within 30 km; they take 71.4 % of the rake-equivalents.
  - Within 50 km: 25 sheds, 93.6 %.
  - Kolkata cluster: CED-DKAE 12.2, CED-NACC 13.7, DKAE-NACC 19.0, CED-SPGJ 12.0, DKAE-SPGJ 1.1, CED-BT 14.6 km.

## 2. Goods-shed unloading profile (new module `part2/p5_goods_shed.py`; rtsim public API only)
- `rtsim/` stays byte-identical (checked by `git diff --stat rtsim/`); the 107 Part I checks stay green.
- **One rake:** 42 covered wagons (BCN), tonnes per wagon from the register (cement median).
- **Unloading:** manual, rate ASSUMED as in Part I Layer 6 for bagged cement (300-350 t/h).
- **Free time and charges (RULE):**
  - unloading free time 9 h, removal free time 12 h (Railway Board Corrigendum No. 47, as in `part2/cost.py`);
  - graded demurrage (rtsim `graded_demurrage`, Compendium 03.04.2024);
  - stabling: Corrigendum No. 52 (07.03.2024; opened 21-Dec-2026) sets Rs 650 per wagon per day or part, for
    **privately owned wagons only**. Cement reaches goods sheds in railway-owned covered wagons (BCN), so it does not
    apply. No opened rule charges the consignee for a railway-owned rake that waits to be placed. **So in the
    payer's view, queue time before placement costs the payer nothing; it falls on IR's wagon time** (see D4).
- **Admin chain and labour calendar:** Part I defaults (`rtsim/admin.py`), labour in daylight shifts (ASSUMED).
- **Evacuation by truck (H10):** rtsim's L2 pickup trucks after unloading; truck arrival rate ASSUMED, swept as a
  sensitivity.
- **Sweep (Layer 9 method; grid fixed in section 8):** rakes/day up to the saturation point, per line count and per package
  (today; Part I package A = paperwork 24/7 + digital release). 30 replications, 200 rakes, 20 warm-up, as Layer 9.
- **W(lambda):** mean hours from arrival to removal, split into queue, placement-to-release and removal. Fitted as a
  convex piecewise-linear curve (lower convex envelope of the sweep means).

## 3. Model: P4 LP plus shed choice and congestion
- **Base = the P4 main setting:** W (within-firm), rail only, observed arcs, no spare origin capacity. The P4b
  tariff (RULE at DERIVED distance) prices any origin-shed pair without register freight.
- **Customers of market m may receive at shed s** within the switching set (decision D1). Extra cost per tonne =
  city-truck rate (`part2/cost.py`) x extra road km from s to m (DERIVED: straight-line km x a road factor).
- **Congestion at shed s:** cost per rake-equivalent = rupee value of W(lambda_s) (decision D4), entered as convex
  piecewise-linear segments, so the problem stays an LP.
- **lambda_s** = rake-equivalents per day at shed s under the plan (decision D2).
- **Shed capacity** = the line count of each shed's profile (decision D3).

## 4. Runs
1. No switching, no congestion: must equal P4 main (Rs 12.49 cr/yr).
2. Switching, no congestion.
3. Congestion, no switching (origins only, as P4 + W).
4. **Main:** switching + congestion.
5. Main with Part I package A at every shed.
6. Ranges: the D1, D2 and D4 alternatives; truck evacuation rate.
- **Validation:** one rtsim run per shed at the main optimum's lambda_s; the simulated W must lie within the
  replication 95 % interval of the fitted curve.

## 5. C4 decision rule (frozen; same pattern as C3)
- **Measures (main vs run 2):**
  - share of tonnes whose shed changes when congestion is added;
  - concentration of shed tonnes (Herfindahl index) with and without congestion;
  - cost of the no-congestion plan evaluated with W(lambda), minus the main optimum, as % of the freight bill.
- **SUPPORTED** if congestion moves >= 5 % of tonnes AND the no-congestion plan costs >= 1 % of the bill more once
  waiting is counted.
- **DROPPED** if it moves < 1 % of tonnes and the cost gap is < 0.25 % of the bill.
- **Otherwise WEAKENED.**
- **Part I link (reported, no threshold):** the lambda at which W reaches its free time plus 1 h, today vs package A.

## 6. Checks (planned, `tools/verify_part2.py`, p5)
- `rtsim/` unchanged; profile at today's rate per shed gives E23-order unloading detention (14:34-18:40 h) as
  calibration, not validation;
- W(lambda) monotone and convex; the fitted curve within each sweep point's 95 % interval;
- run 1 equals P4 main; congestion and switching never raise the optimum;
- a hand-solved two-shed case;
- the LP rebuilt in the checker; validation runs within their intervals; no coordinates.

## 7. Decisions (Ayan, 21-Dec-2026)
- **D1 switching set: DECIDED.** Sheds within 30 km straight-line of the market (main); 50 km as a range.
- **D2 rate basis for lambda: DECIDED.** Whole-window average (main); the busiest month as a range.
- **D3 shed capacity: DECIDED.** Per shed, the fewest unloading lines that keep its busiest month stable in the
  profile; the same labour profile everywhere; calibrated to E23 unloading detention (14:34-18:40 h).
- **D4 rupee value of waiting: DECIDED (second answer).** First answer "payer's view, wagon time as a range"; reopened
  by the stabling finding in section 2 (stabling does not apply to railway-owned BCN wagons, so the payer's view
  would leave the queue before placement unpriced). **Final: system view main** = demurrage + every hour from
  arrival to removal at rtsim's rake idle cost; payer's view (demurrage only) as a range. Results resting on the idle
  cost are directions and rankings.

## 8. Fixed details (frozen)
- **Profile inputs** (one per line count L and package; all via rtsim's public API, `rtsim/` unchanged):
  - rake: 42 wagons, 65.66 t/wagon (Part I Layer 6 bagged-cement BCN profile, REGISTER-refreshed there);
  - unloading: manual, lognormal, mean = the calibration value below, coefficient of variation as Part I's
    loading rate (250 / 900); floor 300 t/h is replaced by 0.8 x mean;
  - free time 9 h (RULE, Corrigendum 47), no siding or tarpaulin extra; graded demurrage at Rs 150/wagon-hour
    (RULE, rtsim `ChargeConfig`); penal multiplier 1;
  - admin chain: Part I `default_steps()` with the loading-only steps switched off: M1 (allotment; the arrival process
    replaces it), M2 (stacking permission), M3 (forwarding note), M5 (weighment). M4 placement advice and M6 release
    reporting stay; M7 (RR and payment) stays, joined before removal;
  - arrivals Poisson at rate lambda (rakes/day); one labour gang per line (crews = L, same labour profile everywhere);
    shunting, transit and locos as Part I defaults; FCFS;
  - Layer 9 run sizes: 200 rakes, 20 warm-up, 30 replications; seeds from rtsim's `RunConfig`.
- **Calibration (not validation):** one parameter, the mean unloading rate, is set within its ASSUMED 300-350 t/h
  range (5 t/h grid) so that a shed with L = 1 at 0.5 rakes/day (ASSUMED calibration point) gives mean detention (placement to
  release) closest to the E23 midpoint 16:37 h. If no value in the range lands inside 14:34-18:40 h, the nearest end
  is used and the gap is reported.
- **Lines per shed (D3):** the smallest L in 1..6 whose profile is stable at the shed's busiest-month rate: mean
  queue wait < 24 h and simulated throughput within 5 % of the offered rate (the Layer 9 stability test).
- **Package A** (Part I): M4 and M6 on 24/7 calendars + M6 digitalised (`experiments/run_layer8_breakdown.apply`,
  levers "HD").
- **Sweep grid:** lambda (rakes/day at the shed) from 0.05 in steps of 0.05 up to the first unstable point, for
  L = 1..max needed and both packages.
- **Truck evacuation (H10):** a range only if rtsim's public L2 API can represent pickup trucks after unloading
  without edits to `rtsim/`; otherwise dropped, and recorded as a limit.
- **Cost per rake c(lambda)** = mean graded demurrage + idle cost x mean hours from arrival to removal. Idle cost =
  rtsim `ChargeConfig.idle_cost_per_hr` = Rs 3,000 per rake-hour (ASSUMED in Part I). Ranges: 0 (payer's view) and
  Rs 6,000.
- **Shed cost per day F_s(lambda) = lambda x c(lambda)**, fitted as the lower convex envelope of the sweep points
  (piecewise linear, through the origin), defined up to the last stable sweep point; above it the shed is closed
  (capacity constraint).
- **From tonnes to lambda:** lambda_s = tonnes into shed s / (t per rake-equivalent) / 1,704 days, with t per
  rake-equivalent = all cement tonnes / all rake-equivalents (REGISTER, DERIVED).
- **Switching cost (D1):** extra Rs/t = city-truck rate (`part2/cost.py`, CITED) x straight-line km(s, m) x road
  factor; road factor = median of OSRM road km / straight-line km over the 144 measured ODs of P1 (DERIVED).
  The base city leg (20 km) is common to every shed and cancels.
- **Arcs:** P4 main arcs (each firm's own origins and markets, observed freight). With switching, a firm's demand
  at market m may arrive at any shed within the radius from any of the firm's origins; freight = register (D1) where
  the origin-shed pair was used by any firm, else the P4b tariff (class 140A slab x weight ratio x surcharge ratio)
  at straight-line km x k_r p50 (RULE at DERIVED distance). Observed-only switching is a range.
- **Baseline:** today's flows, with today's lambda_s and F_s(lambda_s) added to P4's baseline cost. Savings are
  against that baseline, in Rs cr/yr, Rs/t and % of the freight bill (Rs 431.7 cr/yr).
- **Runs (all W within-firm, rail only, h = 0):** run 1 (no switching, no congestion) must equal P4 main; run 3
  (congestion, no switching) changes no shed's lambda, so it equals P4 main's saving (check); runs 2, 4 and 5 as in
  section 4. Context: S (system-wide) for run 4. Ranges: 50 km radius; busiest-month lambda (F_s evaluated at the
  busiest-month rate scaled to the plan); idle cost 0 and Rs 6,000; observed-only switching.
- **C4 measures:** as in section 5. "Tonnes whose shed changes" = tonnes delivered to a shed other than run 2's for
  the same firm and market, from one optimal solution, with flow ranges over all optima (P4 method) to say which
  moves are forced.
- **Validation:** for each shed with lambda_s > 0 in run 4, one fresh 30-replication rtsim run at lambda_s; pass if
  the fitted F_s(lambda_s) / lambda_s lies within the replications' 95 % interval of c(lambda_s). Reported shed by
  shed; a failure is reported, not tuned.
- **Cost of the sweep:** about 2 line counts x 2 packages x 15 rates x 30 replications; minutes on this machine.

## 9. Implementation notes (written with the code, before the run; no rule changed)
- Labour "in daylight shifts" (section 2) = rtsim's crew shift window (`crew_shifts_enabled`, 06:00-22:00, Part I
  default window). M4 and M6 keep their Part I calendars (terminal shift); package A moves them to 24/7.
- A shed's line count L comes from the today-package sweep; package A uses the same L (lines are physical).
- Evaluating the run-2 plan with congestion (C4 cost gap): if a shed's rate under run 2 exceeds its last stable
  sweep point, F_s is extended linearly with its last segment's slope. That understates the true cost (the queue
  grows without bound), so the gap is then a lower bound, and it is flagged.
- Part I link: besides the frozen measure (the rate at which mean hours from arrival to removal reach free time
  + 1 h = 10 h; "none" if they exceed 10 h at every rate), the Layer 9 measures are reported for the record: the
  ceiling L x 24 / mean line hold at the lowest swept rate, and the last stable swept rate, today vs package A.

## 10. Results of the single run (21-Dec-2026)
Numbers from `results/part2/P5_summary.json` and `P5_runs.csv`. Results resting on the ASSUMED idle cost are directions.

**Profile.**
- Calibration: 350 t/h (the top of the range) gives 17.06 h mean detention at 0.5 rakes/day, inside E23's band.
- Lines per shed (D3): 2 at CED, DKAE, MLDT, NACC, TKLE; 1 at the other 22.
- Last stable rate (rakes/day): 1 line 0.85 today, 1.40 with package A; 2 lines 2.10 today, 3.15 with A.
- Detention at the lowest rate: 16.9 h today, 11.7 h with package A.
- Frozen Part I measure: hours from arrival to removal exceed 10 h at every rate, so "none".
- Layer 9 ceiling: 1.27 rakes/day per line today, 1.75 with A.

**LP runs (within-firm, rail only, h = 0; Rs cr/yr):**

| Run | Saving | % of bill | Tonnes at another shed |
|---|---|---|---|
| 1 no switching, no congestion (= P4 main) | 12.49 | 2.89 | 0 |
| 2 switching, no congestion | 14.95 | 3.46 | 3.96 % |
| 3 congestion, no switching | 12.49 | 2.89 | 0 |
| 4 MAIN switching + congestion | 15.00 | 3.48 | 3.95 % |
| 5 main with package A | 14.97 | 3.47 | 3.94 % |

- Today's waiting cost at the 27 sheds: Rs 24.9 cr/yr (system view); Rs 11.8 cr/yr demurrage only (payer view);
  Rs 13.4 cr/yr with package A.
- Switching moves 1.06 Mt in the main run, mostly DKAE <-> SPGJ (1.1 km apart). With observed routes only, it adds
  Rs 0.22 cr/yr instead of Rs 2.5 cr/yr, so most of the switching gain rests on tariff-priced estimated routes
  (explained in section 12: an estimation artefact).
- Ranges: a 50 km radius changes nothing; busiest-month rates 14.70; idle cost 0 / Rs 6,000: 14.95 / 15.05;
  system-wide with switching and congestion 40.85 (37.94 without).

**C4: DROPPED.** Congestion moves 0.011 % of tonnes (0.008 % forced over all optima); the run-2 plan costs nothing
measurable more once waiting is counted (gap rounds to Rs 0.0000 cr/yr); Herfindahl 0.0920 with and without
congestion. Reading: with the lines that today's busiest months need, the marginal waiting cost at the sheds is far
below the extra truck cost of moving to another shed, so shed choice is decided by freight and distance, not waiting.

**Validation:** 26 of 27 sheds within the 95 % interval at the main optimum (BT, at 0.002 rakes/day, is outside).

## 11. DEVIATION from the frozen checks (confirmed by Ayan, 21-Dec-2026 12:40; kept on record)
- Section 6 says "the fitted curve within each sweep point's 95 % interval". With 95 % intervals, about 5 % of points
  fall outside by chance even for the true curve, so the check counts the share: 148 of 150 stable sweep points are
  within (98.7 %), and the check requires >= 95 %. The strict count is reported here. This is a deviation from the
  frozen wording, not a change of any result.
- "Validation runs within their intervals" is reported shed by shed (26 of 27), as section 8 states.

## 12. Post-run addition: F2 explained (Ayan, 21-Dec-2026 12:40; descriptive, no frozen result changed)
Question: the main run switches DKAE <-> SPGJ, 1.1 km apart. Is the switching gain real logistics, tariff arbitrage
(different chargeable distances or slabs), or a product of the estimated routes? Code: the "F2" block of
`part2/p5_goods_shed.py`; outputs `P5_f2_switched_flows.csv`, `P5_f2_dkae_spgj_register.csv`, `P5_summary.json` -> `f2`.
The other P5 outputs are byte-identical to the run of section 10.

- **Exact split (LP runs):** switching gain Rs 2.512 cr/yr (run 3 -> run 4). With observed routes only it is
  Rs 0.217 cr/yr, so **Rs 2.295 cr/yr (91.4 %) rests on estimated routes**. Blocking DKAE <-> SPGJ alone removes
  Rs 0.710 cr/yr (28.3 %).
- **The register says SPGJ is dearer than DKAE, not cheaper.** For the 5 origins that ship to both, SPGJ is charged
  7-8 km more (one origin 3 km less) and Rs 24-110 per tonne more.
- **Why the model moves DKAE tonnes to SPGJ:** JBCT and ACCJ have never shipped to SPGJ, so those routes are priced
  with the tariff at the pooled ratio of other charges (21.3 % of basic freight). Their real routes to DKAE pay
  35 % and 34 %. The estimated and observed distances fall in the same slab (slab difference 0), so the whole
  Rs 56-60/t gap is route-specific charges that the estimate cannot know.
- **Per-flow split of the gross freight gap** (switched flows with a same-origin comparison, before truck cost):
  slab and distance Rs 0.353 cr/yr; route-specific charges Rs 1.404 cr/yr. The slab part itself comes from
  estimated distances (PBJT, PSMM, LKA, ACSY routes are estimated).
- **Real register differences on observed routes (small):** MCCS -> CSZ instead of SGV (84 kt): same slab, but CSZ
  carries net rebates (other charges -23 % of basic) and SGV +8 %, a charge difference, not logistics. SCGR -> CED
  instead of NACC (2.6 kt): the NACC route's other charges are 7.1 times basic freight, an outlier.
- 132 kt switch together with an origin change (no same-origin comparison).
- **Label: F2 = ESTIMATION ARTEFACT.** The shed-switching gain is not logistics and not slab arbitrage; 91 % of it
  rests on estimated routes priced at average charges, and the register shows the opposite price order for
  DKAE vs SPGJ. The real part (Rs 0.22 cr/yr) is charge differences (rebates, an outlier route). Terminal choice (H3)
  is not supported by P5.
