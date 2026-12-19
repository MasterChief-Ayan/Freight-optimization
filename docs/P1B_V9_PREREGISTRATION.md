# P1 final calibration round (v9): frozen specification (pre-registration)

Written on 19-Dec-2026, after Ayan's request of 14:21 IST and **before the run**. The same text is in claim ledger v9
(project folder `19December2026/MTP2_CLAIM_LEDGER.md`).

Rules are the same as for v7 (`docs/P1_V1_PREREGISTRATION.md`):
- the specification is declared before running, and there is exactly one run;
- the result is reported as it comes out;
- no other setting is searched afterwards;
- **this is the last P1 calibration round.**

Whatever the result, the work goes on branch `feat/part2-p1b` with a pull request, the claim ledger is updated (v9),
and P2 starts with three groups reported separately. Results in groups where V1 fails are directions only.

## Base
The v8 model (frozen v7 rerun, merged in PR #4, main `21a056a`), with exactly the changes below.

## Changes (Ayan, 19-Dec-2026 14:21)
1. **Last mile: 10 / 20 / 30 km, base 20 km, for every goods-shed market.**
   - It applies to rail's goods-shed -> customer leg in all 27 markets, and to the metro road's depot -> customer leg.
   - It replaces 30 / 40 / 50 km (base 40).
   - Source: E29, Ranit Senapati, 19-Dec-2026: "10-30 km is a good estimate; same in less populated areas".
2. **City-leg truck mix.**
   - **Small truck** for dealer deliveries: NCAER light commercial vehicle, 11.03 Rs/t-km (E19 Fig 4.14 and s.4.6.6).
   - **Medium truck** for large sites: NCAER medium truck, 3.61 Rs/t-km (E19 Fig 4.14, p. 63).
   - **Split by tonnes:** 80 % small and 20 % medium, ASSUMED. Basis (E29): delivery is usually to a dealer by small
     truck, and direct to large sites by medium truck only for unusually large orders.
   - Effective city rate = 0.8 x 11.03 + 0.2 x 3.61 = 9.546 Rs/t-km. The same mix is used on rail's city leg and on
     the metro road's depot -> customer leg.
   - **55-t trailers are used only on the long road haul, never on a city leg** (E29: big trailers are not used in
     cities).
   - The long-haul base truck stays the fleet average. The 55-t trailer and the 6-t truck stay long-haul
     sensitivities.
3. **Short-haul road rate: a sourced rate was found.** NCAER Fig 4.13 (p. 61) gives road cost by trip-distance class
   (national, 2023-24): up to 50 km 7.14; 51-100 km 6.77; 101-200 km 4.51; 201-500 km 3.31 Rs/t-km.
   - **East schedule (base):**
     - below 200 km: the NCAER classes (CITED). There is no East-specific source below 250 km. TERI finds East
       rates above national ones, so these likely understate East short-haul road cost; this is recorded as a limit.
     - 200-250 km: TERI East 4.35, extended 50 km below its band (ASSUMED, as before).
     - 250-750 km 4.35 and above 750 km 2.62: unchanged.
   - **National schedule:** below 500 km, the NCAER classes replace the ASSUMED 3.78. Above 500 km it is unchanged
     (2.95 / 3.06 / 3.04).
   - As in v6-v8, a class rate applies to the whole trip in that class. This leaves steps in trip cost at the class
     edges (recorded as a limit).
4. **Stress factor S8** (non-metro city legs all by medium truck) uses the sourced 3.61 Rs/t-km in place of the
   ASSUMED 3.78. The other stress factors are unchanged.

## Unchanged
- **V1 population and road km:** OSRM where measured, else the v6 rule.
- **Market types:** CED and NACC metro, the other 25 non-metro.
- **Cost inputs:** W_a 30.80; W_b 17.54; CWC transfer Dankuni 182 (East range 159.5-190); register D1 freight per OD.
- **V2 procedure:** road km = 1.04 x lead; thresholds 250 / 700 km; freight-ratio quantiles. The last-mile grid is now
  10 / 20 / 30 km.
- **Leave-one-market-out procedure:**
  - candidate grid: 2 band schedules x 3 transfer levels x 3 last-mile km (10 / 20 / 30); fleet average; market rule;
    truck mix fixed at 80 / 20;
  - on each fold, pick the candidate with the highest V1 on the 26 training markets among those passing V2 on the
    training data, and score the market left out;
  - out-of-sample V1 = tonne-weighted over the 27 folds.

## Pass rule (unchanged)
- **PASS** if and only if the out-of-sample V1 (leave-one-market-out) >= 0.80 **and** V2 passes for the base setting.
- **FAIL** otherwise.

## Groups (declared now)
| Group | Definition |
|---|---|
| Kolkata | the metro markets CED and NACC |
| Non-metro >= 300 km | non-metro ODs with charged rail lead >= 300 km |
| Non-metro < 300 km | non-metro ODs with charged rail lead < 300 km |

- A group "passes V1" when its out-of-sample V1, taken from the leave-one-market-out predictions of its ODs, is
  >= 0.80.
- In P2, results for a group that fails are reported as directions only.

## Reported after the run
**Pass-rule items:**
- V1 in-sample and out-of-sample, overall and for each of the three groups;
- V2 (bands and 50 % crossing);
- the JBCT -> CED verdict at the base setting.

**Declared now, reported separately, not part of the pass rule:**
- **(a) Payer view.** The dealer pays the last mile, so the shipper compares:
  - **rail delivered at the goods shed:** W_a + F + transfer + W_b (no city leg);
  - **with road:** direct long haul to the dealer in non-metro markets; in metro markets, long haul + depot transfer,
    with the depot -> dealer leg paid by the dealer.

  Reported: V1 in-sample and out-of-sample (same leave-one-market-out procedure), V1 by group, V2, and the pair.
- **(b) Truck-mix bounds.** Small-truck share 1.0 and 0.6. Reported: V1 in-sample and out-of-sample, V2, and the
  pair.
