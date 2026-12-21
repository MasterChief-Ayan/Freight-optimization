# P5 pre-registration: goods-shed congestion and shed switching (claim C4)

**Status: DRAFT, 21-Dec-2026.** Not frozen; no P5 code and no run. Ayan settles the open decisions in section 7,
then this file is frozen before any code, as for P4.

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
- **Sweep (Layer 9 method):** rakes/day on a grid from 0.1 to the saturation point, per line count and per package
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

## 5. C4 decision rule (draft; same pattern as C3)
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
- **D4 rupee value of waiting: decided as "payer's view (demurrage + stabling), wagon time as a range", then
  REOPENED** by the stabling finding in section 2: stabling does not apply to railway-owned BCN wagons, so the payer's
  view prices only demurrage after placement, and the queue before placement (where congestion shows) gets no
  rupee value. Asked again before freezing.
- **Cost of the sweep:** about 2 line counts x 2 packages x 15 rates x 30 replications; minutes on this machine.
