# P6 pre-registration: levers - rake size and inventory, shared rakes with a cost split, tariff scenarios (claim C5)

**Status: FROZEN, 21-Dec-2026**, after Ayan's decisions D1-D4 (section 7) and before any P6 code or run. Section 8
fixes the details. One run; results are reported as they come.

**Claim C5 (H9):** for low-volume markets, rake-size lots add inventory cost that erodes rail's margin; mini,
two-point or shared rakes recover most of it. **Disproved if** (19-Dec ledger): the inventory term is < 5 % of
door-to-door cost for every market, or shared rakes never beat single-firm rakes. **Upper bound** for what
cooperation between independent firms can recover: Rs 22.8 cr/yr (P4b, rail only, observed routes).

## 1. Data facts (REGISTER; computed before drafting, 21-Dec-2026; cement to the 27 goods-shed markets)
- **Lot sizes** (tonnes per same-day group of RRs on one OD, median): full rake 2,603 t; mini rake 1,376 t;
  piecemeal 779 t. A full BCN rake at Part I's payload: 42 x 65.66 = 2,757.7 t.
- **Low volume:** 10 of the 27 markets receive less than one full rake a month on average over the 56 months
  (1.55 % of tonnes): BNJ, BT, DGCW, DGLE, DHAE, GZM, MDP, MHUR, PCLS, TAK; 14 markets less than two a month
  (5.46 %). Per firm and market: 145 of 195 cells are below one rake a month, with 21.5 % of tonnes.
- **Mini rakes** carry 10.8 % of the tonnes (rate-valid RRs); their supplementary charge (MNRK) is 5.0 % of basic
  freight. Mini-rake share in the 10 low-volume markets 11.7 %, elsewhere 10.7 %.
- **Two-point rakes:** the two-point combination charge (TPRC), 5.0 % of basic, is paid on 25 % of the tonnes.
  Same-origin, same-day groups carrying it: 2,947; 1,543 of them reach two or more destinations (most common pairs
  CED + NACC 181, DMSJ + TKLE 146, KNJ + SGV 127). **Only 4 groups carry two or more consignor codes**: two-point
  rakes are used within a firm, almost never shared between firms.
- **Other charges on cement (share of basic freight, whole scope):** busy-season charge (DPO) 10.9 % (15 % where
  charged; 74 % of RRs; charged in 11 calendar months); development surcharge (DS) 5.6 %; destination terminal charge
  (DTC) 3.25 %; TPRC 1.1 %; MNRK 0.3 %. Rebates are small (largest 0.4 % of basic).

## 2. Lever A: rake size and inventory (C5, part 1)
- **Inventory term (cycle stock at the receiving end, EOQ form, E04/E05):** Rs/t = v x r x q / (2 D), with
  v = cement value per tonne (CITED, decision D1), r = holding rate per year (ASSUMED range, D1), q = lot size per
  delivery (REGISTER, by rake type), D = annual demand of the firm-market cell (REGISTER). In-transit stock does not
  depend on the lot size and is left out.
- **Share of door-to-door cost:** the term over the P2 rail door-to-door cost per tonne of the cell's main OD.
- **Erosion of rail's margin:** the term against the P2 rail-over-road advantage of the same OD (only where P2 calls
  rail cheaper).
- **Options per cell:** full rake (q = full-rake median); mini rake (q = mini-rake median, +5 % of basic freight,
  RULE as charged); two-point rake within the firm (q halves only if the firm serves a second market on the same
  corridor the same day; +5 %); shared rake with another firm to the same market (q split, no supplement; the rule
  for multi-consignor rakes is to be confirmed in an opened IR source before freezing; the register shows only 4
  such groups).
- **Recovery:** the inventory cost saved by the best smaller-lot option net of its supplement, as a share of the
  full-rake inventory term.
- **Revealed check:** do cells where the model prefers smaller lots use mini or two-point rakes more today? (as V1).

## 3. Lever B: shared rakes and origin swaps between independent firms, with a cost split (C5, part 2)
- **Game:** players = corporate groups (P4b map). Value of a coalition S = the saving when the groups in S plan their
  origins jointly (P4b LP with S pooled, rail only, observed routes, no spare capacity); groups outside S plan
  alone. v(grand coalition) <= S-run saving (Rs 37.9 cr/yr); v(singletons) = W-group (Rs 15.1 cr/yr in all).
- **Players:** decision D2 (2^k coalitions; one LP each).
- **Splits:** Shapley value; Equal Profit Method (maximise the smallest relative saving, subject to the core);
  core non-empty or not; the largest difference between the two splits (E10: Shapley favours small partners;
  4-player cores can be empty).
- **Reported:** share of the Rs 22.8 cr/yr inter-firm bound that the grand coalition of the k players reaches; who
  gains; whether a stable split exists.

## 4. Lever C: tariff scenarios (A15)
Applied to today's flows and to the P4 within-firm optimum; rates from the register's charge heads (RULE as charged)
and CITED sources:
- **T1** busy-season charge off (DPO, 15 % of basic where charged);
- **T2** short-lead concession 50 / 25 / 10 % for 0-50 / 51-75 / 76-90 km (E24, TERI citing the IR rule; to be
  confirmed in an opened IR circular before freezing, else CITED) where the register shows it is not already given;
- **T3** mini-rake and two-point supplements off (5 % -> 0), feeding lever A;
- **T4** bulk cement 0.90 Rs/t-km (E28): bulk in tank containers only, so a context scenario on the share of tonnes
  that would have to convert (no conversion assumed in the main result).
- **Measures:** change in the rail freight bill (Rs cr/yr), in the rail-cheaper share of tonnes by P2 group, in the
  break-even lead, and in the P4 saving. Volume response with the CITED cement price elasticity -0.416 (E24) as a
  direction only.

## 5. C5 decision rule (draft)
- **SUPPORTED** if, in the low-volume cells (decision D4), the full-rake inventory term is >= 5 % of door-to-door cost
  for at least half of their tonnes AND the best smaller-lot or shared option recovers >= 50 % of it net of
  supplements AND the k-player grand coalition saves more than the players alone with a non-empty core.
- **DROPPED** if the inventory term is < 5 % of door-to-door cost in every cell, or shared rakes never beat
  single-firm rakes (no coalition saves more than its members alone).
- **Otherwise WEAKENED.**

## 6. Checks (planned, `tools/verify_part2.py`, p6)
- inventory term recomputed by hand for three cells; lot sizes and demand recomputed from the register;
- v(singletons) = P4b W-group per group, v(all groups) = P4 S-run; superadditivity reported, not assumed;
- Shapley shares sum to v(grand coalition); EPM inside the core when the core is non-empty; a hand-solved
  3-player game;
- each tariff scenario at zero change reproduces the base; T1 recomputed from the DPO head;
- C5 label follows the rule; no coordinates; `rtsim/` unchanged.

## 7. Decisions (Ayan, 21-Dec-2026)
- **D1 value and holding rate: DECIDED.** A published retail price; holding rate 10 / 15 / 20 % a year (ASSUMED;
  15 % main).
- **D2 players: DECIDED.** Top 5 groups by tonnes (Nuvoco, UTCL, Ambuja-ACC, RAMC, BRLC) + "all others" as one player:
  6 players, 64 coalitions.
- **D3 tariff scenarios in the main result: DECIDED.** T1 busy-season charge off; T3 mini-rake and two-point
  supplements off. T2 (short-lead concession) and T4 (bulk cement rate) are context only.
- **D4 thresholds: DECIDED.** Low-volume cell = firm-market cell below one full rake a month (2,757.7 t, averaged over
  the 56 months); "recovers most" = >= 50 % of the full-rake inventory term, net of supplements.

## 8. Fixed details (frozen)
- **Cement value (CITED, opened 21-Dec-2026):**
  - main: Rs 357 per bag, the all-India average in April 2025 (Mint, 15-Apr-2025, citing Motilal Oswal; E39);
  - range: Rs 395 per 50-kg bag, the top of the post-hike range in Feb 2023 (Business Standard, 17-Feb-2023,
    citing sector experts; E40);
  - per tonne = price per bag x 20 (50-kg bags; DERIVED): Rs 7,140 / 7,900 per tonne;
  - no eastern-India price level was found in an opened source; both are all-India figures (a limit).
- **Lot sizes (REGISTER):** full rake q_F = median tonnes of same-day full-rake groups on one OD; mini rake q_M = the
  same for mini-rake groups; both over all cement RRs to the 27 markets.
- **Demand D (REGISTER):** tonnes of the firm-market cell over 56 months x 12 / 56 (t/yr). Cell = consignor code x
  market (lever A); group x market for the game (lever B).
- **Inventory term:** I(q) = v x r x min(q, D) / (2 D) Rs/t: a lot larger than a year's demand D is counted as one
  year's stock.
- **Door-to-door cost of a cell:** the tonne-weighted P2 rail door-to-door cost (base) of the cell's ODs.
  Rail margin = P2 road cost minus rail cost, tonne-weighted, counted only where positive.
- **Options per cell:**
  - full rake: I(q_F);
  - mini rake: I(q_M) + 5 % of the cell's basic freight per tonne (MNRK as charged; REGISTER, RULE as charged);
  - two-point within the firm: I(q_F / 2) + 5 % of basic (TPRC as charged), available only if the same firm sent RRs
    from the same origin to another market on the same day at least once (REGISTER);
  - shared full rake with another group at the same market: I(q_F x the cell's share of the two cells' demand),
    supplement 0 (ASSUMED; range 5 %), available only where another group delivers to the same market from the same
    origin station (REGISTER).
  - Best option = the cheapest; recovery = (I(q_F) - best) / I(q_F) when I(q_F) > 0.
- **Revealed check:** tonne share by mini or two-point rake today, cells where the best option is a smaller lot vs
  cells where it is the full rake (reported, no threshold).
- **Game (lever B):** c(S) = minimum rail door-to-door cost of the demand of the players in S, pooling their origins
  (caps = today's tonnes) and markets, rail only, observed routes, h = 0 (P4 machinery, freight = register D1).
  Savings v(S) = today's cost of S - c(S). "All others" plan jointly as one player.
  - Shapley value on costs; Equal Profit Method (Frisk, Goethe-Lundgren, Joernsten & Roennqvist 2010, as used in
    E10): choose cost shares y_i with sum y = c(N), sum over S of y_i <= c(S) for every S (core), minimising the
    largest difference of relative savings 1 - y_i / c({i}) between any two players; if the core is empty, EPM is
    reported as infeasible.
  - Reported: v(N) and its share of the Rs 22.8 cr/yr bound (the bound counts all 20 groups as separate players, so
    the share can differ from 1), Shapley and EPM shares, core empty or not, the largest gap between the two splits.
- **Tariff scenarios** on the P2 rail freight per OD (REGISTER heads per OD, tonne-weighted):
  - T1: F - DPO per tonne; T3: F - (MNRK + TPRC) per tonne; T2 (context): the E24 concession on basic freight for
    ODs at 0-90 km where no rebate is recorded; T4 (context): 0.90 x charged km for the ODs that would convert, with
    the conversion share left as a what-if (10 / 25 / 50 % of tonnes; no claim);
  - measures: rail freight bill change (Rs cr/yr); rail-cheaper share of tonnes by P2 group; the non-metro
    break-even lead with the P1 freight fit scaled by the scenario's share of freight (DERIVED); P4 main saving
    (W, R, OBS, h = 0) re-run with the scenario's freight; volume response = elasticity -0.416 (E24, CITED) x % change
    in freight per tonne, as a direction.
- **C5 label** as section 5, with "full-rake inventory term >= 5 % of door-to-door cost for at least half of the
  low-volume cells' tonnes", "best option recovers >= 50 % (tonne-weighted over those cells)" and "v(N) > sum of
  v({i}) with a non-empty core".

## 9. Results of the single run (21-Dec-2026)
Numbers from `results/part2/P6_summary.json`, `P6_cells.csv`, `P6_game.csv`, `P6_allocation.csv`, `P6_tariffs.csv`.
They rest on the CITED all-India cement price and the ASSUMED holding rate: directions and rankings.
**Code fix after the first run (recorded):** the first run's EPM split broke its own constraints (relative-cost
coefficients of about 1e-10, which the solver drops). The EPM LP was rewritten in relative costs and run again;
every other number is identical between the two runs.

**Lever A, rake size and inventory** (v = Rs 7,140/t, r = 15 %; full-rake lot 2,603 t, mini-rake lot 1,376 t):
- 145 low-volume cells (21.5 % of tonnes). Their full-rake inventory term averages Rs 125.5/t = 11.9 % of
  door-to-door cost, and is >= 5 % of it for 82.4 % of their tonnes. Where rail is cheaper than road (96 % of their
  tonnes) the term is 1.6 times rail's margin.
- **Recovery by the best smaller lot: 21.6 %** (tonne-weighted). The 5 % supplement on basic freight costs about as
  much as the stock it saves. Best option: two-point rake within the firm in 77 cells, full rake 48, mini rake 16,
  shared rake 4.
- Ranges: recovery 14.3-28.4 % over v and r; 20.1 % if a shared rake also pays 5 %; **49.3 % with the supplements
  off (T3)**.
- Revealed check: in low-volume cells where the model prefers a smaller lot, 53.4 % of tonnes already move by mini or
  two-point rake, against 32.1 % where it prefers a full rake.

**Lever B, cooperation between groups** (6 players: Nuvoco, UTCL, Ambuja-ACC, RAMC, BRLC, all others):
- Grand coalition saves Rs 37.94 cr/yr (= the P4 system-wide run); the players alone save Rs 18.07; cooperation adds
  **Rs 19.87 cr/yr, 87.1 % of the Rs 22.81 cr/yr inter-firm bound**. All 57 multi-player coalitions save more than
  their members alone; no superadditivity violation.
- **The core is non-empty**, and the Shapley split lies in it. Relative savings: Shapley 1.8-6.9 % (largest for the
  small BRLC and RAMC, as E10 reports); EPM 2.3-3.6 % (largest gap 1.27 points). The two splits differ by at most
  Rs 0.93 cr/yr for one player.

**Lever C, tariffs** (main T1, T3; Rs cr/yr):

| Scenario | Rail freight bill | Rail cheaper (all / non-metro < 300 km) | Non-metro break-even | P4 within-firm saving |
|---|---|---|---|---|
| base | - | 84.5 % / 58.6 % | 165 km | 12.49 |
| T1 busy-season charge off | -38.7 (-9.0 %) | 86.8 % / 64.7 % | 156 km | 10.29 |
| T3 mini / two-point supplements off | -5.0 (-1.2 %) | 86.2 % / 63.2 % | 164 km | 12.45 |
| T1 + T3 | -43.7 (-10.1 %) | 87.1 % / 65.4 % | 155 km | 9.96 |

- Volume response (elasticity -0.416, direction): +3.7 % for T1, +0.5 % for T3.
- T2 (context): no change; all 22 ODs within 90 km already carry a rebate in the register.
- T4 (context, conversion share a what-if): 10 / 25 / 50 % converting to the bulk rate lowers the bill by
  Rs 20.7 / 51.7 / 103.5 cr/yr.

**C5: WEAKENED.**

| Rule part | Result | Threshold | Met |
|---|---|---|---|
| Full-rake inventory term >= 5 % of door-to-door cost, low-volume tonnes | 82.4 % | >= 50 % | yes |
| Best smaller lot recovers (net of supplements) | 21.6 % | >= 50 % | **no** |
| Grand coalition beats the players alone, with a non-empty core | +19.87 cr/yr, core non-empty | both | yes |

Reading: rake-size lots do add a large inventory cost for small firm-market cells, and cooperation between groups is
worth most of the inter-firm bound with a stable split; but under today's 5 % supplements, mini and two-point rakes
recover only about a fifth of the inventory cost. Waiving the supplements (T3, Rs 5.0 cr/yr of freight) would raise
it to about half.

## 10. Post-run labels (Ayan, 21-Dec-2026 13:41; logged; no frozen rule or result changed)
Code: the "post-run labels" block of `part2/p6_levers.py`; outputs `P6_transfers_vs_real.csv`,
`P6_value_range.csv`, `P6_summary.json` -> `post_run_labels`. The frozen P6 outputs are byte-identical.

**L1. Tariff cuts on today's tonnes are TRANSFERS from IR to shippers, not system savings.** Only the behaviour they
change counts as real: induced mode shift (rule of half, 1/2 x induced tonnes x price cut, with the CITED elasticity
-0.416) and, for T3, the inventory saved when shippers move to smaller lots. IR's own cost of running more, smaller
rakes and the external costs of road freight are not modelled.

| Scenario (Rs cr/yr) | Transfer IR -> shippers | Induced tonnes | Real: mode shift | Real: small-lot inventory | Real total |
|---|---|---|---|---|---|
| T1 busy-season charge off | 38.75 | 0.215 Mt/yr | 0.72 | - | **0.72** |
| T3 mini / two-point supplements off | 4.99 | 0.028 Mt/yr | 0.01 | 3.85 | **3.86** |
| T1 + T3 | 43.74 | 0.243 Mt/yr | 0.92 | 3.85 | **4.77** |

So the busy-season waiver is mostly a transfer (real part about 2 % of it); the supplement waiver buys a real
inventory saving of about 0.8 times what it costs IR in revenue, before IR's extra cost of small rakes.

**L2. Inventory value basis and carrying-cost rate.**
- The frozen main value, Rs 357/bag (E39), is a retail price that includes GST (28 % until the Sept-2025 cut, E43)
  and the dealer's margin. Two lower bases are reported:
  - retail ex-GST: 357 / 1.28 x 20 = Rs 5,578/t (DERIVED);
  - **ex-plant ex-GST: Rs 3,491/t** = Nuvoco's Q4FY25 cement realisation Rs 4,900/t minus its freight Rs 1,409/t
    (E44, Prabhudas Lilladher result update, 6-May-2025; realisation is company revenue per tonne, which excludes
    GST; the page does not say so).
- **Carrying-cost rate 10 / 15 / 20 % a year:** the cost of money is 8.64 % (RBI weighted average lending rate on
  fresh rupee loans, Oct 2025) to 9.24 % (outstanding loans) (E45, CITED); storage, insurance and losses on top are
  ASSUMED. 10 % is close to the cost of money alone.
- **Low-volume cells, by value basis** (share of their tonnes with the full-rake term >= 5 % of door-to-door cost /
  recovery by the best smaller lot with today's supplements):

| Value basis | 10 % | 15 % | 20 % |
|---|---|---|---|
| ex-plant ex-GST, Rs 3,491/t | 18.0 % / 6.5 % | 37.6 % / 10.0 % | 53.4 % / 14.0 % |
| retail ex-GST, Rs 5,578/t | 37.6 % / 10.8 % | 64.4 % / 17.1 % | 82.4 % / 22.4 % |
| retail incl. GST, Rs 7,140/t (frozen main) | 53.4 % / 14.3 % | 82.4 % / 21.6 % | 88.8 % / 26.8 % |

- With the supplements off, recovery is 49.3 % at every value (it no longer depends on v x r).
- **Reading:** the recovery test fails on every basis, so C5 stays WEAKENED. The inventory test (>= 5 % for at least
  half of the tonnes) holds on retail values but fails at ex-plant value below 20 %: the size of the inventory
  burden is value-sensitive and is reported as a range.

**L3. Cooperation and competition law (key limit).** The Competition Commission of India fined major cement firms
for a cartel: order of 20-Jun-2012 (Rs 6,307.32 crore on 11 firms and the Cement Manufacturers' Association; price
parallelism, price rises after association meetings, low capacity use, dispatch parallelism; E41) and the order
passed again after the appellate tribunal's remand, reported on 1-Sep-2016 (over Rs 6,700 crore; the firms shared
prices, capacity use, production and dispatch details through the association; E42). ACC, Ambuja, UltraTech and
Ramco were among them; they belong to three of the five named P6 players (Ambuja-ACC, UTCL, and RAMC, which the
consignor map reads as The Ramco Cements Ltd, grade B). So the cooperation value of lever B (Rs 19.9 cr/yr) is framed only as
**logistics-only origin swaps or rake sharing arranged through a neutral party (e.g. IR's rake allotment), with no
exchange of prices, volumes, capacity or dispatch plans between competitors**. Any such scheme needs a
competition-law review first; that review is a key limit of lever B, recorded in the claim ledger.
