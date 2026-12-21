# P4b pre-registration: corporate groups and the IR freight tariff (claims C3 and C5)

**Status: FROZEN, 21-Dec-2026.**
- Written after Ayan's message of 07:56 IST.
- Written before any P4b code or run. The group mapping and the data facts below were collected first; no LP and no
  tariff comparison was computed.
- One run; results are reported as they come.
- P4 (`docs/P4_PREREGISTRATION.md`) is not changed.

## A. Corporate groups, date-aware

### A1. Mapping
The mapping is in `data/part2/group_ownership.csv`: one row per consignor code and membership spell, with its source.

**Rules:**
- Two codes are merged into one group **only if an opened source shows common ownership**.
- Every other code is its own group: independent, or unresolved.

| Group | Codes | Member over 2022-26 | Basis (opened) |
|---|---|---|---|
| Ambuja-ACC (Holcim to 15-Sep-2022, Adani from 16-Sep-2022) | ACC, AMBC, ACCS | the whole window | E31 (both then controlled by LafargeHolcim); Adani release, Mumbai 16-Sep-2022 (Holcim's stake in Ambuja and ACC acquired; ACC held through Ambuja). ACCS = a second ACC code, loading only at ACC's siding SNFC (grade B, code reading) |
| Nuvoco (Nirma group) | NVCL, EMAC | the whole window | Global Cement, 16-Jul-2020 (Emami Cement now 100 % held by Nuvoco Vistas); CRISIL rationale, 31-Jul-2020 (completion of the acquisition of Nu Vista Ltd, formerly Emami Cement) |
| Dalmia | DALM, DCNL | the whole window | Dalmia Cement compliance report: Dalmia Cement (North East) Ltd, formerly Calcom Cement India, a subsidiary of Dalmia Cement Bharat, at Lanka (Assam). DCNL loads at LKA (Lanka); the code matches the name (grade B, code reading) |
| every other code | one code each | n/a | consignor map (CAG audit, erail), or unresolved |

**Codes kept separate, and why:**
- **ICML:** unresolved. It shares the origin ICLV with UTCL, but no source links the two.
- **SPCV:** unresolved. It shares SCGR with SREE; no source.
- **PNCL (Penna):** no opened source on a later owner, and its last RR is 28-May-2022.
- **JSPL vs JSW (JSCL):** no source of common ownership.
- **Unresolved small codes:** CCC, RECC, PRC, DCMT, JKC, MHIL, JSPK, SCG.

### A2. Date-aware rule
- A code belongs to a group on date t only if its membership spell covers t.
- The 56-month window is split into periods at every membership change that falls inside it for a code with RRs on
  both sides of the date.
- In each period, the LP is solved with that period's demand and caps. Savings are summed over the periods.
- W (firm), W (group) and S are all computed on the same periods, so the decomposition adds up.
- **Consequence of A1:** no merged code changes group inside the window. Holcim to Adani moved ACC and Ambuja
  together. So this run has **one period**, and the rule is tested on a synthetic case in the checks.

### A3. Runs and measures
- **Runs:** R (rail only), OBS arcs, h = 0, i.e. the P4 main setting:
  - W-firm (= P4);
  - W-group (firm := group);
  - S (= P4).
- **Decomposition of the cooperation gap** G = S - W-firm (Rs 25.45 cr/yr in P4):
  - within-group part = W-group - W-firm;
  - truly inter-firm part = S - W-group.
- Each part is given in Rs cr/yr, Rs/t and % of the freight bill.
- The share of G that lies within one group is reported.
- The same decomposition is reported for M-East and M-National as context.

### A4. Ledger use
- **C3 main claim:** "firm" is now read as "corporate group", with the group saving reported next to the firm saving.
- **C5:** receives the truly inter-firm part as its upper bound, in place of G.
- No new pass/fail threshold is introduced.

## B. The IR freight tariff vs the DERIVED fit

### B1. Tariff
**Class:** cement moves at Class 140A (train load) and 140B (wagon load). Source: FOIS freight-rate pages of Indian
Railways.

**Rate per tonne by distance slab, class 140A:**
- **FOIS rate-detail page for 140A.** It could not be opened from this workspace: connection timeout in the web
  fetch and in the cloud browser. Its slab values for 1-1,400 km are read from the search engine's copy of that page,
  and are marked as such.
- **REGISTER.** The register records the rate applied on each RR (`RATE /T`) with its class (`CHBL CLASS`) and charged
  distance. Over 2022-26 the applied 140A rate depends on distance alone: 487 distances, never two rates. So the
  register gives the slab rates actually charged up to 1,700 km.

**The tariff table used:** the FOIS slab values, cross-checked against the register's applied rates. Any slab is
filled from the register only where FOIS gives none.

### B2. Validation (all 427 observed cement ODs)
**V-T1, does the tariff reproduce the charge?**
- Measure: the share of cement class-140A tonnes whose `RATE /T` equals the tariff slab rate at `DISTANCE CHRG`,
  within +/- 0.05 Rs/t.

**V-T2, total freight per tonne by OD**
- Target: D1 rs_per_t.
- **Fit (P1):** F = a + b x km_median.
- **Tariff model:** F_T = slab rate(km_median) x m_w x (1 + s_o). Both constants are DERIVED, over cement RRs:
  - m_w = sum of chargeable weight / sum of actual tonnes;
  - s_o = sum of (other charges - rebates) / sum of basic freight.
- **Metrics:**
  - tonne-weighted mean absolute % error (MAPE);
  - share of tonnes within +/- 5 %;
  - median absolute error in Rs/t.

**The tariff is RELIABLE if:**
- V-T1 >= 0.99, AND
- the tariff MAPE <= the fit MAPE.

Otherwise it is NOT RELIABLE, and the reason is recorded.

### B3. If reliable: re-tag and re-run once
- **Re-tag:** estimated arcs get freight F_T at their estimated rail km.
  - Tag: "RULE (class 140A slab rate) at DERIVED distance, DERIVED weight and surcharge ratios".
  - An arc whose distance falls beyond the slab table keeps the fit (DERIVED) and is counted.
- **Re-run:** W, R, h = 0 for OBS + EST at k_r p10 / p50 / p90.
  - Measures: Kendall tau of the market ranking against OBS; the EST p50 saving.
- **C3 label recomputed** with the frozen P4 thresholds (section 8 of `docs/P4_PREREGISTRATION.md`), using the
  tariff-based min tau and EST p50 saving.
  - Declared now: this label supersedes the fit-based P4 label, because a RULE rate outranks a DERIVED fit.
  - The P4 label stays on record.

**If not reliable:** nothing is re-run. C3 stays as in P4, and the reason is recorded.

## C. Checks (`tools/verify_part2.py`, p4b) and outputs
**Checks:**
- every one of the 24 cement consignor codes is mapped;
- every merged code has an opened source;
- the date-aware split works on a synthetic two-period case;
- one period in this run;
- W-firm <= W-group <= S; the parts add up to G;
- W-group recomputed with an LP built in the checker;
- V-T1 and both MAPEs recomputed from the register;
- the FOIS slab values agree with the register's applied rates;
- the taus recomputed;
- C3 label recomputed;
- no coordinates.

**Outputs (`results/part2/`):**
- `P4B_groups.csv`
- `P4B_group_runs.csv`
- `P4B_tariff_slabs.csv`
- `P4B_tariff_validation.csv`
- `P4B_tariff_runs.csv`
- `P4B_summary.json`
- `p4b.log`

## D. Results of the single run (21-Dec-2026) and post-run additions
Status above stays FROZEN; this section only records what came out. Numbers from `results/part2/P4B_summary.json`.

### D1. Groups (A)
- 24 consignor codes -> 20 groups; merged as in A1. **One period** (2022-01-01 to 2026-08-31), as expected; the
  synthetic case splits into two periods.
- **Decomposition, R, OBS, h = 0 (Rs cr/yr):**

| | W-firm | W-group | S | G = S - W-firm | within one group | truly inter-firm |
|---|---|---|---|---|---|---|
| R (rail only) | 12.49 | 15.13 | 37.94 | 25.45 | 2.64 (10.4 % of G) | 22.81 (89.6 % of G) |
| M-East (context) | 28.13 | 36.06 | 74.07 | 45.94 | 7.94 (17.3 %) | 38.01 |
| M-National (context) | 38.44 | 45.47 | 80.73 | 42.29 | 7.03 (16.6 %) | 35.26 |

- R in other units: W-group = Rs 26.2/t, 3.50 % of the freight bill (W-firm: Rs 21.7/t, 2.89 %); truly inter-firm
  = Rs 39.6/t, 5.29 % of the bill.
- **Within-group part by group (post-run descriptive split of the same runs; each group's LP optimum is unique in
  value):** R: Ambuja-ACC 1.64, Nuvoco 0.68, Dalmia 0.32 Rs cr/yr. M-East: 5.88 / 1.73 / 0.32. M-National:
  5.28 / 1.43 / 0.32.

### D2. Tariff (B)
- The 31 FOIS slab values (1-1,400 km) equal the register's applied 140A rates at every charged distance (share 1.0).
  Slabs 1,401-1,700 km come from the register.
- **V-T1 = 1.0:** every cement class-140A tonne (rate-valid) is charged exactly at the slab rate.
- m_w = 1.0034; s_o = 0.2133.
- **V-T2 (427 ODs, tonne-weighted):**

| | MAPE | tonnes within +/- 5 % | median abs error (Rs/t) |
|---|---|---|---|
| Fit (P1) | 5.96 % | 71.5 % | 36.8 |
| Tariff | 5.35 % | 72.5 % | 27.9 |

- **RELIABLE** (V-T1 >= 0.99 and tariff MAPE <= fit MAPE). The base rate is exact; what is left of the OD error comes
  from the pooled weight and surcharge ratios and the median distance, not from the slab rate.
- **Re-tag and re-run (W, R, h = 0):** 592 estimated arcs re-priced as "RULE (class 140A slab) at DERIVED distance";
  6 (k_r p10, p50) and 28 (p90) arcs lie beyond 1,700 km and keep the fit.

| arcs | saving Rs cr/yr | % of bill | Kendall tau vs OBS (P4 fit-based) |
|---|---|---|---|
| OBS | 12.49 | 2.89 | - |
| EST-p10 | 16.87 | 3.91 | 0.670 (0.635) |
| EST-p50 | 14.03 | 3.25 | 0.798 (0.700) |
| EST-p90 | 12.64 | 2.93 | 0.969 (0.959) |

- **C3 label (frozen P4 thresholds): WEAKENED**, same as P4. The tariff raises every tau, but min tau 0.670 (k_r p10)
  stays below 0.7. As declared, this label supersedes the fit-based one; the P4 label stays on record.

### D3. Post-run additions (no change to the frozen rules)
1. The within-group part split by group (D1), from the same LP solutions.
2. One extra output, `P4B_tariff_markets.csv` (market savings of the tariff re-run), so the checker recomputes the taus.
3. Check 1 accepts a basis that points to another row's opened source (AMBC: "as ACC"); the data file is unchanged.
4. Observed while coding: total freight = basic + other charges - rebates on all but 0.02 % of cement tonnes (by
   tonnes, +/- Rs 2), which is the form F_T uses.
