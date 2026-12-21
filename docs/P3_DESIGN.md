# P3 design: uncertainty over input ranges, by group (declared before running)

Written on 19-Dec-2026, after Ayan's message of 16:40 IST and **before the first P3 run**. The same text is in claim
ledger v11 (`19December2026/MTP2_CLAIM_LEDGER.md`).

- **P1 tuning is closed** (stop rule after v9). P3 does not change the cost model. It runs the P2 base model (P1 v9)
  over declared input ranges.
- **The decisions on C1 and C2 follow the rules below and nothing else.** One design, run once; nothing is tuned
  afterwards.

## Population and groups
- **Population:** the 427 rate-valid cement ODs of P2 (26.9 Mt, 27 markets).
- **Groups:** as in P2. A group keeps its P2 status:

| Group | Status |
|---|---|
| Kolkata (CED, NACC) | finding |
| Non-metro, rail lead >= 300 km | finding |
| Non-metro, rail lead < 300 km | direction only |

## Inputs that vary (independent, uniform)
| Input | Full range (min-max) | Base (P2) | Source |
|---|---|---|---|
| last mile d, km | 10-30 | 20 | E29 (Ranit) |
| small-truck share of city tonnes | 0.6-1.0 | 0.8 | ASSUMED from E29 (v9 bounds) |
| goods-shed / depot transfer H, Rs/t | 159.5-190 | 182 | CITED, CWC RWC tariff, East RWCs |
| unloading detention, h (gives W_b) | 14.57-18.67 | 16.62 | CITED E23 + RULE (graded demurrage, 9 h free) |
| long-haul rate mix lambda (0 = National NCAER, 1 = East TERI) | 0-1 | 1 | CITED E19 / E24; the mix is ASSUMED |
| road / straight line for located ODs without OSRM | 1.19-1.48 | 1.28 (pair) | measured: OSRM p10-p90, tonne-weighted (P1 v8) |
| road / rail km for unlocated ODs and for the break-even curve | 0.72-1.09 | 1.04 (pair) | measured: OSRM p10-p90, tonne-weighted (P1 v8) |

The following inputs **do not vary**, each for the reason given:

| Input | Why it stays fixed |
|---|---|
| Rail freight F | REGISTER, as charged |
| OSRM road km | measured |
| W_a, 30.80 Rs/t | RTSIM, Part I Layer 6 |
| First mile T1 = 0 | ASSUMED: plant sidings |
| Market types | checked against TP/25 |
| Long-haul truck class (fleet average) | 55-t and 6-t stay separate sensitivities, as in P1 |

### Two input ranges
| Range | Definition |
|---|---|
| inner ("P25-P75") | the middle half of each full range, e.g. d 15-25 km |
| full ("min-max") | the ranges above |

Note: the base lambda = 1 lies outside the inner range (0.25-0.75), so the inner range also tests a mix of the two
schedules.

## Sampling
- **Method:** Latin hypercube, 2,000 draws per range (`scipy.stats.qmc.LatinHypercube`), seed 20261219.
- **Base check:** the base point is evaluated through the same code and must reproduce P2 OD by OD.

## Measures
**Per draw, for each group:**
- C1 share: tonnes with ends >= line haul F;
- rail-cheaper share;
- near-parity share: |rail - road| <= 15 % of road cost (E13);
- tonne-weighted rail - road;
- Kendall tau-b between the draw's ranking of the group's markets (by tonne-weighted rail - road) and the P2 base
  ranking.

**Per draw, break-even lead** on the lead grid 20-1700 km, with the register freight fit F = a + b x lead, and
road km = (road / rail factor) x lead:
- non-metro (direct road): the last crossing beyond which rail stays cheaper;
- Kolkata (via depot): the same;
- "none" if rail is never cheaper on the grid.

**Per OD, over the draws:**
- share of draws in which rail is cheaper;
- share of draws with ends >= F;
- interval min and max of rail - road (best and worst case).

## Decision rules (declared now)
### C1: the ends cost at least the line haul for most tonnes
Robust-C1 tonnes are the tonnes of ODs with ends >= F in >= 80 % of draws.

| Decision | Rule |
|---|---|
| **SUPPORTED** | robust-C1 share >= 0.50 in both ranges, and C1 does not flip |
| **DROPPED** | robust-C1 share < 0.40 in the inner range (the ledger's "< 40 % of tonnes") |
| **WEAKENED** | all other cases |

C1 "flips" when the inner-range 5th-95th percentile of the per-draw C1 share contains 0.50.

The rule is applied to all tonnes and reported for each group.

### C2: the break-even lead lies in the contested band
This rule uses the non-metro break-even over the full range. The 78.7 % of cement tonnes below 700 km is a REGISTER
fact.

| Decision | Rule |
|---|---|
| **DROPPED: rail wins almost everywhere** | break-even < 200 km in more than 50 % of draws |
| **DROPPED: road wins almost everywhere** | break-even > 1,000 km or none in more than 50 % of draws |
| **SUPPORTED** | break-even within 250-700 km in more than 50 % of draws, and most cement tonnes below 700 km |
| **WEAKENED** | all other cases |

The inner range and the Kolkata break-even are reported, but they do not decide C2.

### Verdict robustness (per group)
- An OD's verdict is **robust** if it matches the P2 base verdict in >= 80 % of full-range draws.
- Two shares of tonnes are reported:
  - tonnes with a robust verdict;
  - tonnes whose interval (min to max of rail - road) crosses 0.

### Ranking stability (per group)
Based on the median Kendall tau over the full range, using C3's 0.7 threshold:

| Label | Median tau |
|---|---|
| stable | >= 0.7 |
| moderate | 0.5-0.7 |
| unstable | < 0.5 |

Kolkata has only 2 markets, so for it the share of draws that keep the base order is reported instead.

## Outputs
**In `results/part2/`:**
- `P3_draws.csv`
- `P3_groups.csv`
- `P3_od_robustness.csv`
- `P3_markets.csv`
- `P3_summary.json`
- figure `fig_p3_uncertainty`

**Checks:**
- design and ranges;
- base reproduction of P2;
- one draw recomputed independently OD by OD;
- break-even and Kendall tau recomputed;
- decision labels follow the rules;
- no coordinates.

## Notes added after the run (19-Dec-2026; nothing above was changed)
- **Seeds:** the inner range uses seed 20261219 and the full range uses 20261220 (seed + 1), so the two ranges are
  independent samples. The checks regenerate both samples from these seeds.
- **Base point:** it reproduces P2 to within 0.0012 Rs/t. The difference arises because P2 reads W_b rounded to 3 dp
  (17.536), while P3 computes it from the detention hours (17.5372).
- **Descriptive block:** the summary also gives the Spearman correlation of each input with the main measures
  (`P3_summary.json`, `drivers_spearman_full`).
  - This block was added after the run and was not declared above.
  - It decides nothing; it only shows which inputs move the results.

## Correction of 21-Dec-2026 (Ayan, after the first run): C2 is BORDERLINE/UNDECIDED
- **Monte Carlo error.** 2,000 draws estimate each share with a sampling error. A 50 % line now counts as crossed
  only if the whole 95 % interval lies beyond it. The interval is the binomial approximation
  p +/- 1.96 sqrt(p(1 - p) / 2,000).
- **If the interval of a deciding share contains 50 %, C2 is BORDERLINE/UNDECIDED.**
- **No draws are added** to settle it.
- **Both seeds are reported.** The full range ran with seed 20261220, a post-run choice. It is now also run with the
  declared seed 20261219, for the break-even only (`results/part2/P3_c2_seed_check.csv`).
  - If the two seeds give different labels, C2 is BORDERLINE/UNDECIDED.

| Full range, seed | 250-700 km share | 95 % MC interval | < 200 km | Median break-even | Point rule (as declared) | Interval rule |
|---|---|---|---|---|---|---|
| 20261220 (run, seed + 1) | 51.45 % | 49.3-53.6 % | 19.3 % | 261 km | SUPPORTED | BORDERLINE/UNDECIDED |
| 20261219 (declared seed) | 53.80 % | 51.6-56.0 % | 19.7 % | 267 km | SUPPORTED | SUPPORTED |

- **Under the declared point rule, the seed change does not flip C2**: both seeds give > 50 %.
- **Under the interval rule, the seed changes the label.** The run seed's interval contains 50 %; the declared
  seed's does not.
- **Decision: C2 BORDERLINE/UNDECIDED.** The break-even median (261-267 km) sits at the lower edge of the 250-700 km
  band.
- **The interval is the simple-random-sampling one.** A Latin hypercube usually estimates a share at least as
  precisely, so the interval is likely conservative.
- **C1 is unchanged: DROPPED.**
  - With a 10-30 km last mile, the two ends cost 326 / 412 / 509 Rs/t (P5 / P50 / P95, full range).
  - The rail freight is 749 Rs/t (tonne-weighted mean) and 539 Rs/t (tonne-weighted median).
  - So rail freight, not the ends, dominates the rail door-to-door cost for most tonnes. The freight exceeds the
    ends for 54-89 % of tonnes (P5-P95 over draws, full range).
  - Moving the 80 % robustness line by +/- 1.96 binomial standard errors moves the robust-C1 share to 14.4-17.5 %
    (inner; corrected in P8 from 17.6, which rounded 0.17547 twice); the full-range share stays at 13.0 %. Both stay far below 40 %.
