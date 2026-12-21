# P4 pre-registration: origin re-assignment for ER cement (claim C3)

**Status: DRAFT, 21-Dec-2026.** Written after Ayan's message of 06:53 IST and before any P4 code or LP run. It is
frozen once Ayan confirms the four open decisions (section 9). After that: one run, results reported as they come,
no tuning afterwards. The same text goes into the claim ledger (v13).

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

## 9. Open decisions (Ayan), with the default taken if confirmed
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
