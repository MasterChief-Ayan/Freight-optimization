# P8 pre-registration: validation and synthesis

**Status: FROZEN, 21-Dec-2026**, after Ayan's message of 21-Dec-2026 23:33 and before any P8 work. P8 runs no new
model and changes no result: it checks what is reported against `results/` and writes the synthesis.
**Snapshot under review:** `main` at 31a2b38 (PRs #12-#14 merged). The LaTeX thesis is **not** started in P8.

## 1. Rules
- Results are the truth; documents are fixed to match them, never the reverse. Every fix is logged (section 6):
  document and place, wrong -> right, source file.
- If P8 finds an error in a result itself (code), it is logged as a deviation and **not** fixed in P8 without Ayan's
  decision.
- All checks must still pass at the end: Part II 109 (cement), Part I 70 + 37.

## 2. Task R1: independent review by a separate agent
- **Agent:** a new general-purpose agent with no context from this work. It gets a read-only copy of the snapshot
  (`git worktree` at 31a2b38, outside the working repo) and the list of quantities below (definitions only, **no
  values**).
- **Order it must follow:**
  1. derive each quantity from the most primary result file that holds it (flows, runs, draws, sweep or per-OD CSVs)
     rather than `*_summary.json`; where only a summary holds it, say so; write the values and the method of each to
     `derived.json` **before opening any claim document**;
  2. only then read the claim documents (`README.md`, `docs/PROCEDURE.md`, the results sections of
     `docs/P3_DESIGN.md`, `docs/P4_PREREGISTRATION.md`, `docs/P4B_PREREGISTRATION.md`, `docs/P5_PREREGISTRATION.md`,
     `docs/P6_PREREGISTRATION.md`, `docs/P7R_PREREGISTRATION.md`) and list every mismatch.
- **Mismatch:** a claimed number that differs from the derived one by more than half a unit of its last shown digit,
  or that uses another definition (scope, run, unit).
- **Quantities** (cement = `results/part2/`, coal = `results/part2_coal_mtps14/`; "main run" = within-firm W, rail
  only R, observed arcs OBS, no spare origin capacity h = 0):
  - Q1 cement: today's rail freight bill (Rs cr/yr), the main-run saving (Rs cr/yr, % of the bill, Rs/t), the
    system-wide (S, R, OBS, h = 0) saving (Rs cr/yr, % of the bill);
  - Q2 cement: within-group saving (P4b, Rs cr/yr, %), the gap S - W and the share of it that is inter-firm
    (S - W-group);
  - Q3 cement: minimum Kendall tau of the market ranking, fit-based (P4) and tariff-based (P4b);
  - Q4 cement: within-firm rail-or-road savings under the East and National schedules (Rs cr/yr);
  - Q5 cement C1: the two ends' P5 / P50 / P95 (full range, Rs/t) and the tonne-weighted rail freight (Rs/t);
    robust-C1 share, inner and full;
  - Q6 cement C2: share of full-range draws with the non-metro break-even in 250-700 km, its 95 % Monte Carlo
    interval and the median, under the run seed and the declared seed;
  - Q7 cement V1 / V2: the P1 v9 V1 by group (Kolkata, non-metro >= 300 km, < 300 km) and leave-one-market-out; the
    V2 model's 50 % crossing (km);
  - Q8 cement K1 and C4: waiting cost at the 27 sheds today and with package A (system and payer view, Rs cr/yr);
    stable rate of one line today and with package A (rakes/day); share of tonnes moved by congestion;
  - Q9 cement C5: number and tonne share of the low-volume cells; recovery with and without the 5 % supplements;
    cooperation gain (Rs cr/yr) and its share of the inter-firm bound;
  - Q10 cement P3 intervals: base rail-cheaper intervals (non-metro, Kolkata); share of full-range draws with more
    than one interval;
  - Q11 coal: rail bill, within-owner saving (Rs cr/yr, %, Rs/t), system-wide saving (%), inter-owner share of the
    gap (P4b);
  - Q12 coal: V1 overall and by lead group; base rail-cheaper interval(s); share of full-range draws with a
    rail-cheaper interval and with road cheaper again before 1,700 km;
  - Q13 coal K1: waiting cost at the 14 plants today and with package A (system and payer view); lines for the busiest
    month at MTPS;
  - Q14 coal receivers: tonnes and tonne share of the DVC / NTPC destinations;
  - Q15 K2: the cross-commodity table (within-firm/owner %, system-wide %, inter-firm/owner share of the gap,
    package A cut) from Q1-Q2, Q8, Q11, Q13.
- The agent's report is kept as it comes (`docs/P8_REVIEW.md`, its derived values and mismatch list); each mismatch
  gets an answer in section 6.

## 3. Task R2: number and count-word audit (skill mtp-report-verification)
- **Documents:** `README.md` (whole), `docs/PROCEDURE.md`, `docs/CLAIM_LEDGER.md` (the claim ledger's current claim
  table and final summary, task R3) and `docs/RESULTS_AND_LIMITS.md` (task R4). The dated history entries of the
  project ledger (v13-v23) are a log of what was found when; they are not re-audited, but every number they share with
  the current table is covered through it.
- **Tool:** `tools/audit_part2_docs.py`. A registry of facts, each computed from `results/` (or, for an input, read
  from `inputs/` or the Part I calibration registry; for a rule or threshold, named with its pre-registration).
  Every number token in each document must match a fact at the precision shown (or be a year, date, section, file or
  commit name). Every count word (two ... twelve, all, every, each, most, half, majority) is listed with its context
  and a verdict.
- **Pass:** 0 unexplained numbers; every count word checked; the registry's values agree with the agent's (R1) where
  both exist.

## 4. Task R3: final claim ledger summary
Each claim gets one label, with its test, its evidence (file and field) and its confidence:
- **PROVEN:** its pre-registered test passed (SUPPORTED / MET);
- **WEAKENED / DROPPED / BORDERLINE:** as its pre-registered rule says;
- for findings: **FINDING** (rests on REGISTER, RULE or CITED inputs only), **DIRECTION** (touches an ASSUMED input)
  or **ARTEFACT**.
Written to `docs/CLAIM_LEDGER.md` and as v24 of the project ledger.

## 5. Task R4: one-page results and limits for the supervisor
`docs/RESULTS_AND_LIMITS.md`: at most one A4 page (about 550 words and one table). What was asked; the method in
three lines; results, each marked **[FINDING]** or **[DIRECTION]**; limits; next step. Every number passes R2.

## 6. Results and fix log (21-Dec-2026)
**R1, independent review** (`docs/P8_REVIEW.md`; values and scripts in `results/p8/review/`): the agent derived all 15
quantity groups (65 entries, 144 numbers) from per-OD, per-flow, per-draw and per-sweep files before opening any
document. Every headline number matches: cement bill Rs 431.66 cr/yr, main-run saving 12.49 (2.893 %), system-wide
8.790 %, inter-firm share of the gap 0.8963, package A cut 11.50; coal bill 2,216.4, within-owner 51.94 (2.344 %),
system-wide 7.909 %, inter-owner share 0.8274, package A cut 56.87. It listed 5 mismatches and some wording notes,
answered below.

**R2, audit** (`tools/audit_part2_docs.py` -> `results/p8/AUDIT.md`): 488 number tokens in the four documents; 110
structural (sections, steps, years, layer numbers, small integers each given a verdict); 378 matched to a fact from
`results/` or a declared input or rule; **0 unexplained**. 114 count words, each with a verdict. Of the reviewer's 144
values, 130 equal a registry fact at the reviewer's precision; the other 14 are not quoted in the documents (e.g. the
inner-range ends, the cut as a %) or are finer forms of a quoted value (base intervals 95.46 / 96.01 km, coal V1
0.6875).

**R3, R4:** `docs/CLAIM_LEDGER.md` (claims: 1 PROVEN, 2 WEAKENED, 3 DROPPED, 1 BORDERLINE; findings: FINDING T1,
S1; DIRECTION K1, K2, F1; ARTEFACT F2; split F3 (transfer FINDING, real effects DIRECTION) and R1 (scope FINDING,
window DIRECTION)) and `docs/RESULTS_AND_LIMITS.md` (one page; [FINDING] / [DIRECTION]).

**Checks at the end:** Part I 70/70 + 37/37; Part II cement 109/109; coal 96/96 + 4 skipped (no OSRM km, no V2
evidence, no F2 pair); `results/` unchanged.

**Fix log** (results unchanged; documents fixed to match them):

| # | Found by | Document, place | Wrong -> right | Source |
|---|---|---|---|---|
| 1 | R1 | `docs/PROCEDURE.md` step 4 | "rail cheaper robustly for 100 / 92 / 44 %" -> the base verdict (rail or road) holds in >= 80 % of draws for 100 / 92 / 44 %; rail is cheaper in >= 80 % of draws for 99.5 / 92.4 / 17.1 % | `P3_od_robustness.csv` |
| 2 | R1 | `docs/PROCEDURE.md` step 9, item 1 | package A "the largest and surest saving found so far" -> "saves about as much as within-firm re-assignment" (11.5 vs 12.49 cr/yr) | `P5_summary.json`, `P4_summary.json` |
| 3 | R1 | `docs/P3_DESIGN.md`, post-run note | robust-C1 band 14.4-17.6 % -> 14.4-17.5 % (0.17547 rounded twice) | recomputed from `P3_od_robustness.csv` |
| 4 | R1 | `docs/PROCEDURE.md` step 8 | "about Rs 3.9 cr/yr of real stock cost" -> 3.8 (stock 3.847; 3.86 is stock plus traffic won) | `P6_summary.json` -> `transfers_vs_real` |
| 5 | R1, R2 | `README.md`, run section | Part II checks "6 for P2, 8 for P3" -> 7 and 9 (109 in all); the `part2` line described P0-P1 only | `results/part2/verify_part2.log` |
| 6 | R2 | `README.md`, Part II | stale status ("in progress", "merged, PR #4", "started"); P7 step B, P7R and P8 were missing | P7 section 10, P7R section 6 |
| 7 | R2 | `README.md`, P7; `docs/PROCEDURE.md`, P7 section | "every case value" in the input file -> "the case values"; two were still in code until P7R | P7 section 10 |
| 8 | R2 | `README.md`, P4b; `docs/PROCEDURE.md`, step 6 | "every charged cement rate", "every cement 140A tonne" -> every rate-valid one (V-T1 is over rate-valid tonnes) | `P4B_summary.json` -> `tariff` |
| 9 | R2 | `docs/PROCEDURE.md`, introduction | "each step says ... the tool" (steps 3, 6, 9, 10 name none) -> reworded | the document |
| 10 | R2 | `docs/CLAIM_LEDGER.md` | "one line per claim, each with its pre-registered test" (findings have none); "limits that apply to every result" -> reworded | the document |
| 11 | R1 note | all four documents | "14 (coal) plants" -> 14 coal destinations (one is the DGR goods shed) | `P7R_receivers.csv` |
| 12 | R1 note | `README.md`, P4 | "two-thirds" defined: with firm = consignor code; 60 % with firm = corporate group | `P4B_summary.json` |
| 13 | R1 note | `docs/PROCEDURE.md` step 2; `docs/CLAIM_LEDGER.md` R1 | the coal interval list also has a touch at 96 km (a seam between truck-rate bands): now said | `P2_summary.json` |
| 14 | R1 note | `docs/CLAIM_LEDGER.md` C3 | top-5 share 2.45: "above 1 because some markets lose" added | `P4_markets.csv` |
| 15 | R1 note | `docs/CLAIM_LEDGER.md` K2; `docs/RESULTS_AND_LIMITS.md` | coal P5 limits added: calibration outside the published band, 9 of 14 destinations validated | coal `P5_summary.json` |
| 16 | P8 | this file and the P8 documents | dated 22-Dec-2026 -> 21-Dec-2026 (the freeze was committed on 21-Dec at about 23:40 IST) | commit times |

**Recorded, not changed:**
- `docs/P7R_PREREGISTRATION.md` section 3 gives MTPS "about 33,400 t a day" by its stated method (9.08 rake-equivalents
  x 3,674.7 t); MTPS's own register tonnes give about 32,600 t a day. P7R is a frozen record; the reporting documents
  do not quote the figure.
- The share of P3 draws with more than one rail-cheaper interval includes slivers at the 100 km truck-band step
  (cement non-metro 0.759; 0.671 ignoring intervals under 5 km). Not quoted in the reporting documents.
- Coal: Kendall tau 1.0 is structural (no estimated within-owner arcs) and the rail-or-road optima are not unique (flow
  ranges up to about 4 Mt). Neither is claimed in the reporting documents; "unique in practice" is said of cement only.
- The project ledger's dated history keeps what was written then (v13: 14.4-17.6 %; F3: "about Rs 3.9 cr/yr" of
  inventory); its v24 final summary (= `docs/CLAIM_LEDGER.md`) supersedes them.
