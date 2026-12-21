# P7R pre-registration: the P7 revised test (coal with three declared fixes)

**Status: FROZEN, 21-Dec-2026**, after Ayan's message of 18:41 and before any code of this test. One run; results are
reported as they come (section 6). **The frozen P7 test stays on record as G1 NOT MET** (`docs/P7_PREREGISTRATION.md`
section 10); this is a separate test with its own claim.

**Claim G1-R:** with only the three fixes of section 1, the Part II pipeline runs the coal case P0-P5 and every
generic check passes on coal and on cement.

## 1. Allowed code fixes (only these; any other code change makes G1-R NOT MET)
| Fix | Gap (P7 section 10) | Change | Files |
|---|---|---|---|
| R1 | G-3 | Loco count as an input: `p5.shunting_locos` in `inputs/<case>.json`, passed to rtsim's resources in `profile()` (rtsim itself unchanged) | `part2/p5_goods_shed.py` |
| R2 | G-2 | The P4 check "pushing the widest arc of the main run to its maximum" uses the LP's own relative tolerance: cost <= 1e-9 x optimum x 1.001 (0.1 % slack for solver round-off), in place of "< Rs 100" | `tools/verify_part2.py` |
| R3 | G-4 | Break-even reported as intervals where rail-vs-road crosses more than once (details below), with one new check each in P2 and P3 | `part2/p2_cement_markets.py`, `part2/p3_uncertainty.py`, `tools/verify_part2.py` |

**R1 values.** Cement 1, the rtsim default used in every cement run so far (identical outputs). Coal 2 (ASSUMED): the
smallest count that the post-stop diagnostic (`results/part2_coal_mtps14/P7_diag_p5_capacity.csv`) showed to keep
12 lines stable at 14.0 rakes/day, above MTPS's busiest month (13.67). It was chosen knowing that diagnostic; no source
on loco counts at these plants was opened.

**R2 measured before declaring** (scratch copy of the checker, deleted, nothing committed): the cost of pushing the
widest arc to its maximum is 1.0000000174 x the tolerance on cement (Rs 30.89) and 1.0000006 x on coal (Rs 109.62).

**R3 details.**
- **P2:** for each market type, the intervals of lead (km) where rail is cheaper, read from the P1 base curve's
  crossings (`P1_breakeven.csv`, 1-km grid): new key `c2.rail_cheaper_intervals_km`. `break_even_lead_km` keeps its
  value only when the last crossing is to rail ("rail stays cheaper beyond it"); when the last crossing is to road it
  is null (no single break-even). The P2 note template may use `{iv}` (the intervals) besides `{be}`.
- **P3:** for each draw and break-even key, the rail-cheaper intervals on the same grid: new file
  `P3_rail_intervals.csv` (range, draw, key, number of intervals, main interval from / to, main = the longest; "to"
  empty if rail stays cheaper to 1,700 km); new key `c2.rail_cheaper_intervals` (per key, full range: share of draws
  with a rail-cheaper interval, share whose last interval ends before 1,700 km, p5 / p50 / p95 of the main interval's
  ends). The break-even function, the C2 rule and every C2 label are unchanged.
- **Checks:** P2 +1 (intervals recomputed from the P1 crossings; the null rule), P3 +1 (intervals of three draws
  recomputed with `cost.crossings`; summary shares recomputed). Part II checks on cement: 107 -> 109.

**Expected effect on cement (acceptance):** every existing number unchanged. Every existing file in `results/part2/`
byte-identical except `P2_summary.json` and `P3_summary.json` (equal once the one added key is removed) and
`verify_part2.log` (check wording and counts); `P3_rail_intervals.csv` is new. Cement crosses more than once too
(non-metro base: 95, 96, 165 km), but its last crossing is to rail, so its break-even stays 165 km.

## 2. Input-level changes (text and the loco count only; no number of a frozen input changes)
- `p5.shunting_locos`: cement 1, coal 2 (R1).
- Coal notes (`inputs/coal_mtps14.json`): `p1.notes.frozen_rule`, `p2.notes.p1_note` (with `{iv}`) and
  `p4.notes.mode_choice` say that road and V1 are NOT APPLICABLE for the power-station destinations (section 3) and
  that road numbers are context only.

## 3. Coal reporting rule (Ayan, 21-Dec-2026 18:41)
- **Main result: rail-only re-assignment**, within-owner W (K1, K2) vs system-wide S (P4 R, observed arcs, h = 0; P4b
  for Coal India pooled).
- **Road alternative and V1: NOT APPLICABLE for power-plant coal.** Scope: the destinations whose consignee is a power
  utility by code reading (grade B): DVC (MTPS, DSTP, DGTP) and NTPC (FSTP), 116.3 Mt = 69.9 % of the cluster's
  166.34 Mt (REGISTER). Basis:
  - receiving infrastructure (E49, CEA, Standard Design Criteria / Guidelines for Balance of Plant, 2 x 500 MW and
    above, Sept 2010, section 2): stations receive coal by rail rakes (or MGR at the pit-head), unloaded by track
    hoppers or wagon tipplers sized for rakes and within Indian Railways' unloading time; section 2 has no provision
    for receiving coal by road;
  - volume: MTPS receives 9.08 rake-equivalents a day on average and 13.67 in its busiest month (REGISTER, P5), about
    33,400 t a day on average (DERIVED, x 3,674.7 t per rake-equivalent).
  - Limits, recorded: the model fuel supply agreement (E50, SHAKTI B(iv)) lets the purchaser lift coal by trucks as
    well as by rail, so contracts alone do not rule out road and are **not** used as a basis; nationally road carried
    247 Mt of coal in 2022-23 against rail's 480 Mt (E51, Coal Logistics Policy 2023), so NOT APPLICABLE is about
    these receivers, not about coal in general.
- **The other 10 destinations** (50.0 Mt: SAIL steel plants, DPLT, private consignees, the multi-consignee goods shed
  at DGR): road stays "direction only" context.
- **Reporting table** (post-run, `experiments/p7r_receivers.py`, no pipeline code): tonnes, ODs and the P2 rail-cheaper
  share by receiver type.
- **Cross-commodity finding (highlighted):** within-owner/firm gain small (cement 2.9 %, coal 2.34 % of the rail
  bill); most of the system-wide gap needs cooperation between independent owners (cement 89.6 %, coal 82.7 %). Both
  rest on observed arcs and today's origin tonnes.

## 4. Runs
1. Commit this file (freeze). 2. Commit the three fixes and the inputs. 3. One coal run:
   `bash run_all.sh part2-case coal_mtps14` (log `results/part2_coal_mtps14/p*.log`). 4. Cement:
   `bash run_all.sh part2` and the acceptance of section 1; the smoke case `smoke_cement_plant` (generic checks).
   5. Part I 70 + 37.

## 5. Verdict rule
G1-R is **MET** only if all hold:
1. `git diff --stat <freeze> -- part2/ tools/` holds only R1-R3 (the four files named above);
2. the coal run completes P0-P5 and every generic check passes (case facts recorded, not asserted);
3. the cement acceptance of section 1 holds and the smoke case passes its generic checks.

Otherwise **NOT MET**; any further code fix is logged with its reason and makes G1-R NOT MET. An error in an input file
is fixed there, logged and the run restarted. A machine restart restarts the run (logged). Risk declared: P5 has
never run past the line sweep on coal; whatever fails after it is reported as is.

## 6. Results (21-Dec-2026; one run)
**Verdict: G1-R MET.** (The frozen P7 test stays NOT MET on record.)

| Condition (section 5) | Result |
|---|---|
| 1. code diff since the freeze faf680c | `git diff --stat faf680c -- part2/ tools/`: the four declared files only (`part2/p2_cement_markets.py`, `part2/p3_uncertainty.py`, `part2/p5_goods_shed.py`, `tools/verify_part2.py`); fixes committed as 3da0633 |
| 2. coal run P0-P5, generic checks | completed (exit 0). P0 28/28, P1 21/21 + 3 skipped (no OSRM km, no V2 evidence), P2 7/7, P3 9/9, P4 14/14 (widest arc at its maximum +Rs 110 against a tolerance of Rs 110), P4b 7/7, P5 10/10 + 1 skipped (no shed pair for F2). Part I 70/70; extensions 37/37 |
| 3. cement acceptance and smoke case | cement Part II 109/109; every existing file in `results/part2/` byte-identical except `P2_summary.json`, `P3_summary.json` (equal once the added key is removed) and `verify_part2.log`; `P3_rail_intervals.csv` new; smoke case passes its generic checks |

**What changed in the coal outputs** (checked key by key against the frozen run): P0-P4b numbers unchanged. Text:
`P1_summary.json` (V1 note), `P2_summary.json` (note), `P4_summary.json` (mode-choice note). P2: the break-even is now
null and `rail_cheaper_intervals_km` = 96-96 and 285-721 km (the 96 km point is a touch at a truck-rate band seam).
New: `P3_rail_intervals.csv` and all of P5.

**Coal results** (directions; `results/part2_coal_mtps14/`):
- **Main: rail-only re-assignment.** Within-owner Rs 51.94 cr/yr = 2.34 % of the coal rail bill (Rs 2,216.4 cr/yr),
  Rs 14.57/t; system-wide Rs 175.29 cr/yr = 7.91 %; 82.7 % of the gap lies between independent owners (P4b R).
- **Receivers** (`P7R_receivers.csv`, `experiments/p7r_receivers.py`): power stations (DVC, NTPC: DGTP, DSTP, FSTP,
  MTPS) 116.321 Mt = 69.9 % of tonnes, 273 ODs: road and V1 NOT APPLICABLE (their P2 rail-cheaper share, 0.204, is
  kept as context only). Other 10 destinations 50.024 Mt = 30.1 %, 316 ODs: rail-cheaper share 0.334, direction only.
- **Break-even as intervals (R3):** base, rail cheaper than direct road only from 285 to 721 km. Over 2,000 full-range
  draws rail is cheaper somewhere in 37.8 % of draws, and in every one of them road is cheaper again before 1,700 km;
  the main window runs from 327.8 km to 706.4 km at the median (p5-p95: from 83.0-694.6 km, to 93.2-830.6 km).
- **P5, plant sidings** (2 shunting locos, ASSUMED; calibration 12.59 h, outside E23's 14.57-18.67 h band, a fact
  recorded): lines for the busiest month MTPS 11, FSTP 5, DSTP 5, DCOP 3, DSEY 3, others 1-2. Congestion moves no
  tonnes (C4-type label DROPPED; plants cannot switch). Validation: 9 of 14 plants within the 95 % interval.
- **Part I link (direction; ASSUMED idle cost and loco count):** package A raises the stable rate of one line from
  1.0 to 2.0 rakes/day and cuts detention at low traffic from 12.59 h to 7.69 h; it cuts the waiting cost at the 14
  plants from Rs 99.88 to 43.01 cr/yr (system view; payer view Rs 54.06 -> 13.76 cr/yr), about the size of the
  within-owner re-assignment saving, as for cement (K1).

**Cross-commodity finding (highlighted):**

| | Cement (27 goods sheds) | Coal (14 plants) |
|---|---|---|
| Within-firm / within-owner re-assignment, rail only | 2.9 % of the rail bill | 2.34 % |
| System-wide benchmark | 8.8 % | 7.91 % |
| Share of the gap that needs cooperation between independent firms / owners | 89.6 % | 82.7 % |
| Part I package A, cut in waiting cost (system view, direction) | Rs 11.5 cr/yr | Rs 56.87 cr/yr |

In both commodities firms are near-optimal within their own origins, most of the remaining saving needs cooperation
(limited by competition law for cement and by GCV / sector rules for coal), and the receiving-end paperwork is a
lever of the same size as re-assignment.

**Confidence and what would prove it wrong.** G1-R: high (the conditions are mechanical and all hold). The coal
numbers: low to medium; P5 rests on the ASSUMED loco count (2) and idle cost, with a calibration outside E23's band;
the within-owner saving would shrink if GCV data showed one company's origins are not interchangeable for a plant.
