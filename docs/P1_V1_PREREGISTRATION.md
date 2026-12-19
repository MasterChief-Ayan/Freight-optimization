# P1 validation rerun: frozen specification (pre-registration)

Written on 19-Dec-2026 at 12:30 IST, at Ayan's request, **before** any road km was measured and before the rerun.
The same text is recorded in the claim ledger, version 7 (project folder `19December2026/MTP2_CLAIM_LEDGER.md`).

## Rules for the rerun
- There is exactly one rerun, and its result is reported as it comes out.
- After the rerun, no other setting is searched or changed.
- PR #4 is merged whether V1 passes or fails, provided the result and the reason are recorded.

## Base setting
The base setting is the v6 model, commit 41c7ab6, unchanged:

| Input | Frozen value |
|---|---|
| Long-haul rates | TERI East band rates |
| Truck | fleet average |
| Goods-shed and depot transfer | CWC Dankuni, 182 Rs/t |
| Last mile | 40 km at 11.03 Rs/t-km |
| W_a | 30.80 Rs/t |
| W_b | 17.54 Rs/t |
| Rail freight | register D1, per OD |
| Road alternative | via depot for metro markets, direct for non-metro markets |

## Market types
- CED and NACC are checked against the area named in Kolkata Police notification TP/25 of 07.08.2023, before the
  rerun.
- The check uses only the notification and the station locations, never V1 results.
- A station that is outside the restricted area, or inside its exempted area, becomes non-metro.
- The other 25 markets stay non-metro.

## Road km
**Measured with OSRM.** Every V1 cement OD in a non-metro market with charged rail lead 100-500 km
(km_median in [100, 500)) gets an OSRM driving distance:
- source: the public demo server, which runs on OpenStreetMap data;
- route: between the P0 station-master points;
- coverage: all such ODs, not a sample.

**Fallback (the v6 rule):** road km = straight line x 1.28 if located, else rail km x 1.04. An OD in scope falls
back to this rule if:
- either end is unlocated or grade X;
- the P0 location check flags it;
- OSRM returns no route.

**Other ODs:** all ODs outside that scope keep the v6 rule. JBCT -> CED keeps its measured 284.9 km.

## V2
V2 is unchanged:
- road km = 1.04 x rail lead;
- thresholds at 250 and 700 km;
- freight-ratio quantiles as before;
- last mile of 30, 40 and 50 km.

## Leave-one-market-out
The procedure is unchanged.
- **Candidate grid:** 2 band schedules x 3 transfer levels x 3 last-mile km, fleet average, by market type.
- **Each of the 27 folds:**
  - among the candidates that pass V2 on the training data, take the one with the highest V1 on the 26 training
    markets;
  - score V1 on the market left out.
- **Out-of-sample V1:** tonne-weighted over the 27 folds.

## Pass rule
- **PASS** if and only if out-of-sample V1 >= 0.80 **and** V2 passes for the base setting.
- **FAIL** otherwise.

## Reported after the run
- out-of-sample V1, base V1 and V2;
- V1 by lead band and by market;
- the JBCT -> CED verdict;
- the circuity distribution: OSRM road km / straight line against the assumed 1.28, and OSRM road km / rail km
  against the assumed 1.04.
