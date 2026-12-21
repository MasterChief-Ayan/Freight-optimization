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
