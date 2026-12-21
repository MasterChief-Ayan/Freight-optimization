# P4 pre-registration: origin re-assignment for ER cement (claim C3)

**Status: FROZEN, 21-Dec-2026.** Written after Ayan's message of 06:53 IST and before any P4 code or LP run.
- The draft was commit af2a3ab.
- Ayan confirmed the four decisions of section 9 as drafted (answers of 21-Dec-2026).
- Section 11 fixes the remaining details.

From here: one run, results reported as they come, no tuning afterwards. The same text is recorded in claim ledger
v14 (`21December2026/MTP2_CLAIM_LEDGER.md`).

## 1. Question and claim
- **C3, main claim (within-firm, W):** re-assigning each firm's own origins to its own markets gives a positive
  saving against today's flows. The saving is concentrated in a few markets.
- **Benchmark (system-wide, S):** the same model with origins pooled across firms.
- **Gap:** G = S - W, the value of cooperation (origin swaps, rake sharing). It is passed to C5.

## 2. Data (REGISTER, ER inward, Jan-2022 to Aug-2026, 56 months)
- **Scope:** cement RRs to the 27 goods-shed markets of P0: 17,601 RRs, 26.905 Mt.
- **Origins:** 66 origins, each a loading station.
- **Firms:** 24 consignor codes (firm = consignor code, as in P0 and C3). Corporate groups are not used: ownership is
  not CITED.
- **Cells:** 195 firm-market cells.
- **Demand:** D[f,m] = today's tonnes of firm f into market m.
- **Origin caps:** cap[f,o] = today's tonnes of firm f from origin o. For S, cap[o] is the sum over firms.
- **Period:** totals over the 56 months. Rs cr/yr = total / (56/12).
- **Today's rail freight bill:** Rs 2,014.4 cr in total, Rs 431.7 cr/yr (D1 freight x tonnes over the 427 ODs).

## 3. Decision variables and constraints (linear programmes)
**W (within-firm).** Variables x[f,o,m] >= 0 (tonnes), on firm f's allowed arcs A_f.

    minimise    sum c[o,m] x[f,o,m]
    subject to  sum_o x[f,o,m] = D[f,m]               for every cell (f, m)
                sum_m x[f,o,m] <= (1 + h) cap[f,o]     for every firm origin (f, o)

- A_f contains only origins and markets that firm f already uses.

**S (system-wide).** Variables y[o,m] >= 0, on the allowed arcs A.

    minimise    sum c[o,m] y[o,m]
    subject to  sum_o y[o,m] = D[m]                   for every market m
                sum_m y[o,m] <= (1 + h) cap[o]         for every origin o

**Common to both:**
- h is the origin headroom. With h = 0, supply equals demand, so every cap binds and the saving comes only from
  swaps.
- **Not in P4:**
  - terminal congestion (P5);
  - rake-size lots and inventory (P6, C5);
  - integer rakes;
  - cement type or brand within a firm.
- **Solver:** `scipy.optimize.linprog` (HiGHS), deterministic. Duals are reported.

## 4. Arcs
| Arc set | Within-firm arcs | System-wide arcs | Freight |
|---|---|---|---|
| **OBS**: the station pair has cement freight in the register (any firm) | 505 (458 used by the same firm, 47 by another firm only) | 427 | REGISTER D1 for that station pair |
| **EST**: no register freight, both ends located | +309 | +592 | the register fit F = 109.8 + 1.475 x rail km, with rail km = straight line x k_r. k_r is the rail / straight-line ratio of the located cement ODs, tonne-weighted: p50 1.282, band p10-p90 1.151-1.687 (DERIVED) |
| no register freight, an end not located | 309 excluded | 763 excluded | none (recorded as a limit) |

- **No coordinates are committed.** Straight-line km is computed at run time from the git-ignored station master,
  as in P0.

## 5. Costs per tonne on an arc
**R (rail only).**
- c = W_a + F[o,m] + H + W_b + city leg, all as in the P2 base (P1 v9; tuning closed).
- **W_a, H, W_b and the city leg are the same for every arc.** So the R re-assignment depends on rail freight only.
- The truck rate schedule enters only the city leg, which is identical for every origin. **So R gives the same
  result under both schedules.** This is checked rather than assumed: R is run under both schedules and the results
  must be identical.

**M (rail or road on each arc, for each firm).**
- The rail cost is the same as in R.
- The road cost is the P2 road model: non-metro markets direct; Kolkata via a depot with H + city leg.
  - Road km: OSRM where measured; else straight line x 1.28 if located; else rail km x 1.04.
  - **Schedules: both, run separately.** East (TERI 2020, NCAER classes below 200 km; lambda = 1) and National
    (NCAER 2025; lambda = 0).
- Each arc takes the cheaper mode for that schedule.
- **Group status from P2 applies:** road shifts in the non-metro < 300 km group are directions only (V1 fails there).

## 6. Baseline
- **Baseline = today's flows at model cost.** It is computed by fixing x at today's (f, o, m) tonnes; for M, all
  tonnes are on rail.
- **Saving** = baseline cost - optimal cost. It is >= 0 by construction, because today's flows are feasible.

## 7. Measures
- **Saving:** Rs cr in total and per year; % of today's rail freight bill; Rs/t.
- **Movement:**
  - tonnes that change origin;
  - change in rail tonne-km;
  - for M, tonnes moved to road.
- **Where:**
  - saving by market;
  - top-5 markets' share of the saving;
  - market ranking by saving.
- **Duals:** origin shadow prices (value of one more tonne of capacity) and market duals.
- **Gap:** G = S - W, and G / S.
- **Range and robustness:**
  - R: the range is over the arc set (OBS; OBS + EST at k_r p10 / p50 / p90) and the headroom (section 9, D3).
  - M: the headline is the saving range across the two schedules. A re-assignment is **robust** only if it wins under
    both schedules: robust tonnes on an arc = the smaller of the two schedules' increases over today, where both
    are > 0.

## 8. Decision rules for C3 (main = W, R, OBS, h = 0)
**SUPPORTED** if all three hold:
- saving_W >= 1 % of today's rail freight bill (Rs 4.3 cr/yr);
- the top-5 markets carry >= 50 % of saving_W;
- the market ranking by saving has Kendall tau >= 0.7 between OBS and each OBS + EST variant (k_r p10 / p50 / p90).

**DROPPED** if either holds:
- saving_W < 0.25 % of the bill in both OBS and OBS + EST (p50);
- tau < 0.5.

**WEAKENED** in every other case.

**If W is small but G >= 1 % of the bill:** the saving lies in cooperation. C3's main claim is WEAKENED and the
finding moves to C5 (as in the ledger).

**Built-in checks, which must all hold:**
- saving_W >= 0 and saving_S >= saving_W;
- demand met and caps respected;
- R identical under both schedules;
- strong duality (primal = dual objective).

## 9. Decisions (Ayan, 21-Dec-2026: all four confirmed as drafted)
- **D1 Structure.** Default:
  - R (rail only) is the main test of C3;
  - M (mode choice) is reported under both schedules, with robust = wins under both.
  - Because rail ends are identical for every origin, R does not depend on the schedule. Only M does.
- **D2 Arcs.** Default: main = OBS (register freight only); OBS + EST as the sensitivity that gives the upper end of
  the range.
- **D3 Headroom.** Default: h = 0 (base); 10 % and 25 % as sensitivities (ASSUMED). The register holds only
  ER-bound tonnes, so today's tonnes understate plant capacity.
- **D4 Materiality.** Default: SUPPORTED needs >= 1 % of the bill; DROPPED is < 0.25 %.

## 10. Checks (`tools/verify_part2.py`, p4) and outputs
**Checks:**
- a tiny case (2 origins x 2 markets) solved by hand equals the LP;
- the baseline reproduces Sum tonnes x cost of today's flows;
- demand met, caps respected, saving_W >= 0, S >= W;
- R identical under both schedules;
- strong duality;
- arc counts as in section 4;
- one EST freight recomputed;
- no coordinates.

**Outputs (`results/part2/`):**
- `P4_flows.csv`
- `P4_markets.csv`
- `P4_summary.json`
- `P4_duals.csv`
- figure `fig_p4_reassignment`

## 11. Details fixed at freezing (before any code)
- **Units:**
  - tonnes and rupees are totals over the 56 months;
  - Rs cr = Rs / 1e7; Rs cr/yr = Rs cr / (56/12);
  - the saving is also given as % of today's rail freight bill over the same period.
- **Rail freight on arcs:**
  - OBS arcs use the D1 rate of the station pair (P0, pooled over firms).
  - EST arcs use F = a + b x (straight-line km x k_r), with a and b from `P1_summary.json` `fit`.
  - k_r is the tonne-weighted p10 / p50 / p90 of rail km / straight line over the located cement ODs without a P0
    location flag. It is computed at run time.
  - Rail tonne-km uses the median charged km on OBS arcs and the estimated km on EST arcs.
- **Road on arcs (M):**
  - road km = the P1 table value on OBS arcs (OSRM, else the v6 rule);
  - on EST arcs, straight line x the P1 road / straight-line factor (1.28).
- **Mode choice (M):**
  - The cost on each arc is min(rail, road under the schedule).
  - The mode taken is reported.
  - The M saving is split into re-assignment (= the R saving) and the extra from mode shift.
- **Group of an arc** (for reporting):
  - Kolkata if the market is metro;
  - else non-metro >= 300 km if the arc's rail km >= 300;
  - else non-metro < 300 km (direction only).
- **Saving by market:**
  - = today's cost of the market's demand - its optimal cost (both include every firm's cells in that market).
  - It can be negative for a market when flows are swapped.
  - Top-5 share = the sum of the five largest market savings / the total saving.
- **Kendall tau (C3 rule):**
  - tau-b over the 27 markets ranked by saving_W, between OBS and each of OBS + EST at k_r p10, p50 and p90;
  - the rule uses the smallest of the three.
- **Robust re-assignment (M):**
  - On each (firm, origin, market, mode), the robust increase = min(increase under East, increase under National),
    counted only when both are > 0.
  - Robust re-assigned tonnes = the sum of these increases.
  - The headline M saving is the range [the smaller, the larger] of the two schedules' savings.
- **Runs:** W and S, crossed with:
  - R; M-East; M-National;
  - arcs OBS; OBS + EST (p10, p50, p90);
  - headroom 0, 10 and 25 %.

  That is 2 x 3 x 4 x 3 = 72 LPs. The main result is W, R, OBS, h = 0.
- **Ties:**
  - LP optima can be degenerate, so flows and duals need not be unique. The optimal cost is unique.
  - HiGHS is run with default settings. Flows are reported as one optimal solution.
- **Firms:** all 24 consignor codes, including those whose firm name is unresolved.

## 12. Post-run additions (Ayan, 21-Dec-2026 07:30): reporting only; the objective, constraints and C3 rule are unchanged
These were added after the one run, at Ayan's request, before the P4 pull request. They change no LP of
sections 3-8 and no C3 decision: **C3 stays WEAKENED.** Numbers are from `results/part2/P4_summary.json`, block
`post_run_additions`.

1. **Every saving in Rs/t and as % of door-to-door cost.**
   - Door-to-door cost = today's tonnes x the P2 rail door-to-door cost (Rs 674.5 cr/yr).
   - New column `saving_pct_of_door_to_door` in `P4_runs.csv`.

   | Run (OBS, h = 0) | Rs/t | % of freight bill | % of door-to-door |
   |---|---|---|---|
   | W, rail only (main) | 21.7 | 2.9 % | 1.9 % |
   | S, rail only | 65.8 | 8.8 % | 5.6 % |
   | W, rail or road, East | 48.8 | 6.5 % | 4.2 % |
   | W, rail or road, National | 66.7 | 8.9 % | 5.7 % |

2. **LP degeneracy (flows over all optimal solutions).**
   - Method: for each arc of the four OBS, h = 0 runs (W R, S R, W M-East, W M-National), the min and max of its flow
     over the optimal face (c x <= z (1 + 1e-9), about Rs 31 in total).
   - A move counts as **robust** only if it differs from today by >= 1 t in every optimal solution.
   - **Result:** no arc's flow can vary by more than 194 t (W R; 78-190 t in the other runs). That width comes from the
     cost tolerance. **So the optimum is unique in practice, and every reported move appears in all optimal
     solutions.**
     - W R: 8.85 Mt moved onto 121 arcs and off 239 arcs.
     - S R: 20.27 Mt.
     - Moves forced under both schedules (M): 10.29 Mt (rail 5.13, road 5.16).
   - Output: `P4_flow_ranges.csv`. The "LP optima can be degenerate" caution of section 11 is therefore resolved for
     these runs.
3. **Freight basis tag.** Column `freight_basis` in `P4_arcs.csv`.
   - REGISTER: D1 freight as charged; 427 observed arcs.
   - DERIVED: the register fit F = a + b x km (R2 0.986) at rail km = straight line x k_r, both DERIVED; 592 estimated
     arcs.
   - **RULE (IR freight tariff) is not used:** the IR rate table was not opened.
4. **Base origin-capacity assumption, stated.**
   - cap[f,o] = the tonnes firm f actually loaded at origin o for the 27 ER cement goods-shed markets, Jan-2022 to
     Aug-2026 (REGISTER).
   - This is ASSUMED to be the most it can load for these markets. Plant capacity and shipments to other regions are
     not in the register.
   - With h = 0 every cap binds, so the saving comes only from swaps.
   - h = 10 % and 25 % (ASSUMED) remain a range.
5. **Destination goods-shed caps.**
   - Rail inflow to each market <= peak observed monthly tonnes x 56 months (REGISTER).
   - Tested on the 18 OBS runs (W/S x R/M-East/M-National x h 0/10/25 %), with results in `P4_dest_cap.csv`. **The
     caps bind nowhere and change no saving.**
     - The smallest cap is 1.51 x its market's demand.
     - The highest use is 0.66.
   - **Why (by construction):** each market's demand is fixed at today's tonnes. A goods-shed cap can bind only if
     customers can be served from another goods shed (terminal choice, P5) or in a model with time periods.
   - **Limits recorded:**
     - brand and cement grade: one firm's origins are treated as interchangeable; S pools brands;
     - dealer contracts and market shares: demand per firm and market is fixed;
     - plant capacity unknown;
     - one 56-month period;
     - rake lots and two-point rakes not modelled.
6. **Evidence on inter-firm swaps and rake sharing, and framing.** Details in
   `21December2026/MTP2_EVIDENCE_ADDENDUM.md` (project doc).
   - **E31 (opened):** ACC and Ambuja, then both controlled by LafargeHolcim, agreed to supply cement and clinker to
     each other at a discount.
     - When a merger was planned in 2013, Rs 360-420 cr/yr was expected from supply-chain optimisation.
     - A broker note said realised swap synergies may be much smaller.
   - **E32 (opened):** Holcim's 2013 restructuring aimed at more ACC-Ambuja coordination, including logistics.
   - **No source found** that was opened for swaps or rake sharing between independent cement firms. One lead (an
     East Coast Railway circular) could not be opened.
   - **Framing:**
     - The within-firm gain is small: Rs 21.7/t, 2.9 % of the freight bill and 1.9 % of door-to-door cost. Firms are
       near-optimal in their own origin choice.
     - Two-thirds of the system-wide saving (G/S 0.67) needs swaps between firms: this goes to C5.
     - The documented swaps are inside one corporate group. ACC and Ambuja are two consignor codes in this register,
       so part of G is intra-group.
