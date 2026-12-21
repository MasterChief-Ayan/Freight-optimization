# P8 pre-registration: validation and synthesis

**Status: FROZEN, 22-Dec-2026**, after Ayan's message of 21-Dec-2026 23:33 and before any P8 work. P8 runs no new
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

## 6. Results and fix log
(filled after the tasks)
