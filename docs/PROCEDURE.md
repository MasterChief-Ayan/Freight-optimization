# Procedure: cutting the door-to-door cost of rail freight at a terminal (DRAFT, 21-Dec-2026; P6 added; checked on coal, P7)

**Status: DRAFT** (built from Part II layers P0-P6 on ER cement and re-run on an ER coal cluster of 14 destinations, P7).
Asked for by the supervisor as "a procedure worth applying". Steps 1-8 say what to do, the rule for reading the result,
what the step showed for Eastern Railway (ER) cement delivered through 27 goods sheds, 2022-26 (and, where there is
one, the tool in this repository); step 9 gives the decision order and step 10 the checks.

**How to read the numbers.** They come from `results/part2/` (file and field named next to each number). Rupee figures that
rest on an ASSUMED input are directions and rankings, not exact values. Every input carries a tag: REGISTER, COSTDATA,
RULE (MoR Compendium, rate circulars), RTSIM, CITED or ASSUMED.

**Who uses it.**
- Shipper (logistics manager of a cement firm or group, or of a coal buyer): steps 1-6, 8 and 9.
- Terminal operator / goods-shed manager and the railway division (commercial): steps 7, 8 and 9.
- Analyst (thesis, consultant): every step, with the checks in step 10.

---

## Step 1. Build the flow table from the Railway Receipt register (P0)
- **Do:** decode the register; one row per origin-destination (OD) pair with tonnes, charged km and freight per tonne.
  Use one rate definition everywhere: Rs/t = sum of total freight / sum of tonnes (D1). Locate the stations.
- **Tool:** `tools/od_table.py` -> `results/part2/P0_*`.
- **Rule:** totals must reconcile with the register before anything else is used.
- **ER cement:** 26.9 Mt from 66 origins to 27 goods-shed markets, 24 consignor codes (`P0_summary.json` ->
  `cement`); 427 ODs with valid rates (`P2_summary.json` -> `population`).

## Step 2. Price the door-to-door chain for each OD, rail and road (P1-P2)
- **Do:** rail = waiting at loading + rail freight + goods-shed transfer + waiting at unloading + city truck leg;
  road = long-haul truck (+ depot and city leg in a metro). Price each leg from its own source.
- **Tool:** `part2/cost.py`, `part2/p1_jbct_ced.py`, `part2/p2_cement_markets.py`.
- **Rule:** compare per tonne and report the leads where rail is cheaper. Where the two curves cross more than once,
  give the intervals, not one break-even lead.
- **ER cement:** with a 10-30 km last mile, the two ends cost 326 / 412 / 509 Rs/t (5th / 50th / 95th percentile
  over the input ranges) against a tonne-weighted rail freight of 749 Rs/t: **rail freight, not the ends, dominates**
  (`P3_summary.json` -> `c1.plain`).
- **ER coal:** rail is cheaper than direct road only from 285 to 721 km (apart from a touch at 96 km, a seam between
  truck-rate bands); beyond that road is cheaper again, so there is no single break-even (`results/part2_coal_mtps14/P2_summary.json` -> `c2.rail_cheaper_intervals_km`).

## Step 3. Check the model against what shippers actually do (P1 validation)
- **Do:** compare the model's cheaper mode with the mode shippers chose (revealed preference) and with published
  thresholds; leave one market out at a time.
- **Rule:** trust a verdict only in a group where the check passes; elsewhere report a direction.
- **ER cement:** below about 300 km in non-metro markets rail and road are near cost parity, and non-cost factors
  (sidings, dealer networks, rake contracts) likely decide the mode (finding F1).
- **Classify the receivers first.** Where the receiving end takes rakes only, the road comparison and this check do
  not apply. **ER coal:** the four DVC and NTPC power stations (69.9 % of the cluster's tonnes) receive rakes through
  track hoppers or wagon tipplers (CEA's design criteria have no provision for road receipt) at several rakes a day
  (MTPS 9.08 on average); there, compare rail options only (`P7R_receivers.csv`).

## Step 4. Test the verdicts over the input ranges (P3)
- **Do:** draw the uncertain inputs over their declared ranges (Latin hypercube); count how often each verdict holds.
- **Tool:** `part2/p3_uncertainty.py`.
- **Rule:** a verdict counts if it holds in >= 80 % of draws; a share near a decision line needs its Monte Carlo
  interval.
- **ER cement (full ranges):** the base verdict (rail or road) holds in >= 80 % of draws for 100 % of Kolkata tonnes,
  92 % of non-metro >= 300 km tonnes and only 44 % of non-metro < 300 km tonnes (`P3_summary.json` -> `groups`); rail
  is cheaper in >= 80 % of draws for 99.5 %, 92.4 % and 17.1 % of them (`P3_od_robustness.csv`). The break-even lead (median 261 km)
  is borderline against the 250-700 km band (C2 undecided).

## Step 5. Re-assign origins to markets inside the firm, then inside the corporate group (P4, P4b)
- **Do:** solve a transport LP: each firm (or group) serves its own markets from its own origins at least cost;
  compare with today's flows. Report only moves that are in every optimal solution.
- **Tool:** `part2/p4_reassignment.py`, `part2/p4b_groups_tariff.py`.
- **Rule:** a saving below 1 % of the freight bill is not worth a plan; report the market ranking only if it is
  stable when estimated routes are added (Kendall tau >= 0.7).
- **ER cement** (rail only, observed routes, today's origin tonnes; freight bill Rs 431.7 cr/yr):
  - within each firm: Rs 12.5 cr/yr = 2.9 % of the bill = Rs 21.7/t; firms are near-optimal in their own choice;
  - within each corporate group (Ambuja-ACC, Nuvoco, Dalmia merged): Rs 15.1 cr/yr = 3.5 %;
  - the market ranking is not stable (tau 0.670 with tariff-priced estimated routes): name the total, not the
    markets (`P4_summary.json`, `P4B_summary.json`).
- **ER coal** (rail only; coal re-assigned only within one coal company, captive coal only to its owner; bill
  Rs 2,216.4 cr/yr): within each owner Rs 51.94 cr/yr = 2.34 % of the bill; system-wide 7.91 %. Grade / GCV is not
  in the register: check GCV equivalence before any swap.

## Step 6. Price routes nobody uses yet with the IR tariff, and treat them as hypotheses (P4b, P5 F2)
- **Do:** class-140A slab rate x chargeable-weight ratio x (1 + other-charges ratio). The register charges every
  rate-valid cement 140A tonne exactly at the slab rate, so the slab is reliable.
- **Rule:** route-specific charges (rebates, surcharges, busy-season charge) are unknown for an unused route. Any
  gain that rests on such a route is a hypothesis: check it against the register's charges for the same origin to
  a nearby terminal, or with one trial consignment, before acting.
- **ER cement (the lesson of F2):** the model's Rs 2.5 cr/yr from switching goods sheds is 91 % on estimated routes.
  For DKAE vs SPGJ (1.1 km apart) the register shows SPGJ charged 7-8 km more from four of the five common origins
  (3 km less from the fifth) and Rs 24-110/t dearer from all five; the model saw SPGJ as cheaper only because unused routes carry the average other-charges ratio (21 %)
  while the real routes to DKAE pay 34-35 % (`P5_summary.json` -> `f2`).

## Step 7. Check the receiving terminal: congestion and paperwork (P5)
- **Do:** build an unloading profile of the goods shed in the simulation (rtsim): lines, labour shifts, free time,
  admin steps. Find the fewest lines that keep the busiest month stable. Turn waiting into a cost curve per shed.
- **Tool:** `part2/p5_goods_shed.py` (rtsim public API).
- **Rule:** if waiting changes the optimal plan, plan terminal choice with it; if not, attack the waiting itself.
  Take the terminal's resources (lines, crews, shunting locos) from the terminal: one shunting loco caps a siding at
  about 12 rakes a day whatever the number of lines (coal, P7).
- **ER cement:**
  - at today's volumes waiting does not change the plan (0.011 % of tonnes move; C4 dropped);
  - **key finding (direction, ASSUMED rake idle cost Rs 3,000 per rake-hour):** Part I's procedural package A
    (paperwork for placement advice and release on 24/7 calendars + digital release reporting) cuts the waiting
    cost at the 27 sheds from Rs 24.9 to 13.4 cr/yr, a cut of Rs 11.5 cr/yr, close to what within-firm re-assignment
    saves (Rs 12.5-15 cr/yr). In the payer's view (demurrage only) the cut is from Rs 11.8 to 4.2 cr/yr;
  - package A also raises the rakes per day one unloading line can take steadily from 0.85 to 1.40.
- **ER coal** (direction; 2 shunting locos ASSUMED): package A cuts the waiting cost at the 14 destinations from Rs 99.9 to
  43.0 cr/yr (payer view Rs 54.1 -> 13.8), about the size of within-owner re-assignment (Rs 51.9 cr/yr).

## Step 8. Size the lots and price the commercial levers (P6)
- **Do:** for each firm-market cell, compare the stock that a full-rake lot leaves at the receiving end
  (value x holding rate x lot / (2 x yearly demand)) with a mini rake, a two-point rake and a rake shared with another
  firm, each with its supplement. Price the tariff levers on today's flows. For cooperation, compute what each
  coalition of firms saves and split it so that no group of firms would do better alone (core; Shapley, Equal Profit
  Method).
- **Tool:** `part2/p6_levers.py`.
- **Rules for reading the levers:**
  - a tariff cut on today's tonnes is a **transfer** from the railway to shippers, not a saving for the system; count
    as real only what it changes (traffic won from road, smaller lots and the stock they save);
  - value stock at a stated basis (ex-plant ex-GST up to retail incl. GST) and a carrying-cost rate with its source
    (cost of money from the RBI lending rate, plus assumed storage, insurance and losses), and report the range;
  - cooperation between competing firms is limited to logistics (origin swaps, shared rakes) arranged through a
    neutral party such as the railway's rake allotment, with no exchange of prices, volumes, capacity or dispatch
    plans; it needs a competition-law review first (the CCI fined major cement firms for a cartel in 2012 and 2016).
- **ER cement** (directions):
  - 145 of 195 firm-market cells get less than one full rake a month (21.5 % of tonnes). The stock a full-rake lot
    leaves costs 4-16 % of door-to-door cost (tonne-weighted, from ex-plant value at 10 % to retail value at 20 %);
  - under today's 5 % supplements, mini and two-point rakes recover only 7-27 % of it; without the supplements, 49 %;
  - waiving the supplements moves Rs 5.0 cr/yr from the railway to shippers and saves about Rs 3.8 cr/yr of real
    stock cost (before the railway's extra cost of small rakes);
  - waiving the busy-season charge moves Rs 38.7 cr/yr from the railway to shippers; its real effect (traffic won
    from road) is about Rs 0.7 cr/yr; it pulls the non-metro break-even lead from 165 to 156 km;
  - logistics-only cooperation between the five largest groups and the rest is worth Rs 19.9 cr/yr, and a split
    that no group of firms can improve on alone exists (the core is non-empty).

## Step 9. Decide, in this order
1. **Fix the paperwork at the receiving goods sheds first** (24/7 placement advice and release; digital release
   reporting). No capital, no change of route or partner; it saves about as much as within-firm re-assignment
   (step 7).
2. **Re-assign origins to markets within the firm, then within the group** (step 5): moves that are in every optimal
   solution only.
3. **Logistics-only cooperation between independent firms** (origin swaps, shared rakes through a neutral party):
   Rs 19.9 cr/yr among the five largest groups and the rest, with a stable cost split (step 8); only after a
   competition-law review, and never sharing prices, volumes or dispatch plans.
4. **Small firm-market cells:** use two-point rakes within the firm where a second market lies on the same corridor
   that day; ask the railway to review the 5 % mini / two-point supplement, which blocks most of the saving (step 8).
5. **Treat tariff concessions as transfers:** lobby for them only where they change behaviour (lot size, mode).
6. **Do not switch terminals or routes on estimated prices** (step 6); verify the charges first.
7. **Below about 300 km in non-metro markets**, do not move tonnes between rail and road on cost grounds alone
   (step 3); where the receiver takes rakes only (coal power stations), do not compare with road at all.

## Does it carry to another commodity? (P7, ER coal)
The same code, with the case values in an input file, ran on 14 coal destinations (166.3 Mt; plant sidings and one goods shed) after three declared fixes
(`docs/P7R_PREREGISTRATION.md`). The pattern repeats:

| | Cement (27 goods sheds) | Coal (14 destinations) |
|---|---|---|
| Re-assignment within the firm / owner, rail only | 2.9 % of the rail bill | 2.34 % |
| System-wide benchmark | 8.8 % | 7.91 % |
| Share of the gap that needs cooperation between independent firms / owners | 89.6 % | 82.7 % |
| Part I package A, cut in waiting cost (system view, direction) | Rs 11.5 cr/yr | Rs 56.9 cr/yr |

Firms are near-optimal within their own origins; most of what is left needs cooperation, limited by competition law
(cement) or by GCV and sector rules (coal); the receiving-end paperwork is a lever of the same size as
re-assignment.

## Step 10. Checks before anything is reported
- Every number is regenerated by code; the integrity checks pass (`tools/verify_part2.py`; Part I `run_all.sh`).
- Rules from the MoR Compendium and rate circulars are tagged RULE; anything assumed is tagged and reported as a
  direction.
- Every decision rule is written down before the run that tests it (pre-registration in `docs/`).

---

**Open:** P8 (practitioner review, write-up).
