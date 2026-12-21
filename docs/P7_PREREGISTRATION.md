# P7 pre-registration: the same pipeline on a coal cluster ("one pair -> any pair")

**Status: DRAFT, 21-Dec-2026.** Not frozen; no P7 code and no run. Ayan settles the open decisions in section 6;
then this file is frozen before any code.

**Claim to prove:** the Part II pipeline (P0 -> P6) is a method, not a cement study: it runs on a different commodity
and terminal type **with no code change beyond inputs**.

## 1. What "no code change beyond inputs" means here (two steps, both checked)
- **Step A, refactor (prerequisite).** Today the code holds cement facts: the commodity group "CEMENT" is written on
  15 lines of `part2/*.py`, `tools/od_table.py` and `tools/verify_part2.py`, and the goods-shed legs (transfer, city truck), the 42-wagon BCN profile, the
  class-140A tariff, the market types, the consignor and group maps and the expected counts in the checker are all
  cement-specific. Step A moves every case-specific value into one input file per case, `inputs/<case>.json`
  (first `inputs/cement_er.json`), and splits the checks into **generic checks** (conservation, LP optimality and
  duality, recomputations, no coordinates) and **case facts** (expected totals, read from the input file).
  - **Pass rule for A:** every committed cement output is byte-identical before and after the refactor
    (`tools/compare_outputs.py` and checksums), and all 107 Part II checks + 107 Part I checks pass.
- **Step B, coal run.** Add `inputs/coal_<cluster>.json` and run the pipeline.
  - **Pass rule for B:** `git diff --stat <refactor commit> -- part2/ tools/` is empty at the coal run (only
    `inputs/` and `results/` change); every generic check passes for coal; case facts for coal are computed by the
    code and recorded, not asserted from memory.
  - If a generic bug shows up only on coal, it is fixed as a logged deviation, the cement outputs must stay
    byte-identical after the fix, and "no code change" is reported as not met (decision D4).

## 2. Data facts (REGISTER; computed before drafting, 21-Dec-2026)
- **MTPS (DVC Mejia):** 18,318 coal RRs, 55.56 Mt (Jan-2022 to Aug-2026), from 94 origins and 33 consignor codes;
  consignee DVC on every RR. 95.9 % hopper wagons, 4.1 % open; every RR a full rake. Traffic type GC 15,716 RRs,
  PC (captive) 2,602. Tariff class 145A on all but one RR.
- **Leads:** tonne-weighted median 115 km; 23.1 % of tonnes below 100 km, 79.6 % below 300 km (short leads: a road
  alternative is plausible).
- **Concentration:** top 5 origins 48.2 % of tonnes, top 10 67.5 %; 20 origins carry >= 1 % each.
- **Consignors (share of MTPS tonnes):** BCCL 46.6 %, DVC 20.5 %, ECF 20.4 %, MCFL 5.4 %, CCL 2.3 %, ADEL 1.6 %, ...
  (code meanings to be sourced; several are Coal India subsidiaries, so a group map is needed as for cement).
- **Shared origins:** MTPS's 94 origins also feed 27 other destinations (197.0 Mt in all, 816 ODs). 14 destinations
  (MTPS included) draw >= 80 % of their coal from those origins: MTPS, FSTP, DSTP, DSEY, DCOP, MMMT, SSPL, MSSL,
  BCME, DGR, DGTP, TRTS, NLCP, DMGS (156.0 Mt, 589 ODs, 190 origins, 128 of them feeding two or more of the 14).
- **Tariff:** the applied class-145A rate depends on distance alone (607 charged distances; one distance shows two
  rates, 2 RRs in Jun-2024 against 23 later), so the P4b method carries over.
- **MTPS alone leaves nothing to re-assign** at today's origin tonnes (one destination: demand = the sum of its
  origins' caps), so P4 is degenerate for a one-plant cluster.

## 3. What each layer does on coal (inputs, not code)
| Layer | Cement (done) | Coal (inputs) |
|---|---|---|
| P0 | OD table, goods-shed markets | OD table, cluster destinations per D1 |
| P1-P2 | rail = loading wait + freight + goods-shed transfer + unloading wait + city truck; road by market type | rail = loading wait + freight + unloading wait at the plant siding (no transfer, no city leg); road per D3 |
| P3 | input ranges | the same ranges for shared inputs; coal-specific ranges from their sources |
| P4 / P4b | re-assignment W / S, corporate groups, class 140A | the same on the cluster; firm = consignor; groups from an opened source; class 145A |
| P5 | goods-shed unloading profile (manual, 42 BCN) | plant-siding unloading profile (mechanised, hopper rake) from Part I's coal profile, per D2 |
| P6 | inventory, cost split, tariffs | per D2 |

## 4. Checks (planned)
- Step A: byte-identical cement outputs; 107 + 107 checks; the case-fact checks read `inputs/cement_er.json`.
- Step B: empty code diff since the refactor; generic checks pass on coal; coal case facts recorded; no
  coordinates; `rtsim/` unchanged.

## 5. Reported
- Whether "one pair -> any pair" holds (A and B pass), and every place where it did not.
- The coal results layer by layer, as directions where inputs are ASSUMED, with a comparison to cement (share of
  ends vs line haul, break-even lead, re-assignment saving as % of the bill, waiting cost).
- Link to coal linkage rationalisation (E18: PIB, Ministry of Coal, four rounds; 92.16 Mt rationalised).

## 6. Open decisions (Ayan)
- **D1 cluster:** MTPS alone (P4 degenerate) / the 14 destinations drawing >= 80 % of their coal from MTPS's origins /
  all 28 destinations fed by them.
- **D2 layers in P7:** P0-P4b (+ P5 profile) / all of P0-P6 / P0-P3 only.
- **D3 road alternative for coal:** long-haul truck by distance band (CITED rates) with mine-end and plant-end
  handling / rail only (no mode verdict).
- **D4 strictness:** zero code change after the refactor (a generic bug found on coal means "not met") / allow
  logged generic fixes with byte-identical cement outputs.
