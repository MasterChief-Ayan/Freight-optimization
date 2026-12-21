# Part II input tables (MTP-2)

Read by `tools/od_table.py` (layer P0). Every row states its source; nothing here is invented.

## `station_supplement.csv` (committed)
Register station codes that the public station list does not contain, for the **cement cluster**: all
cement goods-shed destinations missing from the list, and the plant sidings that together carry >= 80 % of
cement tonnes (plus the CAG-listed ones). Columns: name, zone/division, state, district, PIN (from the
station's erail.in page), the **serving station** where an official or public source names it, and the source.
No coordinates are stored here; `tools/od_table.py` derives them (see "Location grades" below).

Sources (opened 19-Dec-2026):
- erail.in station pages, `https://erail.in/stations/<CODE>` (name, division, district, PIN).
- CAG of India, "Traffic Audit" listing of private/assisted sidings with serving stations:
  https://www.cag.gov.in/uploads/media/Traffic-Audit-20200703174643.pdf (JBCT, UCSD, ACSY, JSJB, PBJT, ACCJ, OCIG).

## `consignor_map.csv` (committed)
Consignor code -> firm, with a grade:
- **A**: an official source (CAG audit) names the siding as the firm's, and the register shows that consignor on it;
- **B**: a public siding name (erail.in) names the firm, and the register shows that consignor on it;
- **C**: code reading only, or unresolved.
`costdata_firm` links to the CostData firm IDs (12December2026/MTP_COSTDATA_STANDARDIZED.md) where the firm is the same.
Note: Nuvoco (NVCL) also ships from the Emami siding PECP, and Emami (EMAC) from Nuvoco sidings PCPN/PMLR.

## `group_ownership.csv` (committed, P4b)
Consignor code -> corporate group, one row per membership spell (`member_from`, `member_to`), with grade (as above)
and the opened source. Codes are merged only where an opened source shows common ownership (Ambuja-ACC, Nuvoco,
Dalmia; see `docs/P4B_PREREGISTRATION.md` A1); every other code is its own group. Sources opened 21-Dec-2026:
Adani media release, Mumbai, 16-Sep-2022 (Holcim's stake in Ambuja and ACC acquired); Global Cement, 16-Jul-2020
(Emami Cement 100 % held by Nuvoco Vistas); CRISIL rating rationale, 31-Jul-2020 (acquisition of Nu Vista Ltd,
formerly Emami Cement, completed); Dalmia Cement compliance report (Dalmia Cement (North East) Ltd, formerly Calcom
Cement India, a subsidiary of Dalmia Cement Bharat, at Lanka, Assam); E31 in the project's evidence table (ACC and
Ambuja both controlled by LafargeHolcim).

## `tariff_140A_fois.csv` (committed, P4b)
Indian Railways class 140A freight rate (Rs/t) by distance slab, 1-1,400 km, as published on the FOIS rate-detail
page for class 140A. That page could not be opened from the project's workspace (connection timeout); the values are
the search engine's copy of it. `part2/p4b_groups_tariff.py` checks them against the rate applied on every class-140A
RR in the register (`RATE /T` at `DISTANCE CHRG`; they agree at every distance) and fills 1,401-1,700 km from the
register. Cement moves at 140A (train load) and 140B (wagon load) per the FOIS commodity pages.

## External datasets (downloaded, not committed)
`python tools/fetch_external.py` downloads two files at pinned commits (SHA-256 checked) into `data/external/`
(git-ignored):

| File | Source | Licence | Use |
|---|---|---|---|
| `datameet_railways/stations.json` | github.com/datameet/railways @ e0c538a (2016) | **none stated in the repository**, so it is not redistributed here | coordinates of the stations it lists (grade A) and of serving stations (grade B) |
| `pincodes_india/pincode.csv` | github.com/dropdevrahul/pincodes-india @ d817d3e, a mirror of data.gov.in "All India Pincode Directory" | data: Government Open Data Licence - India (GODL); mirror code: MIT | post-office coordinates for PIN centroids (grade C) |

Because of the first row, committed outputs in `results/part2/` carry **no coordinates**; the station master
with coordinates is a cache in `data/processed/part2_station_master.csv` (git-ignored, rebuilt by the code).

## Rate definition D1 (one definition for all Part II rail rates)
- **Rs/t** = sum of TOTAL FRGT / sum of tonnes, and **Rs/t-km** = sum of TOTAL FRGT / sum of (tonnes x charged km),
  both over the **rate-valid** RRs of the group (OD pair, market or commodity).
- Rate-valid: tonnes, freight and charged km > 0 (rule P0-C1) and freight >= Rs 0.1 per t-km (rule P0-C2; 15 RRs
  carry nominal freight, e.g. JCWS -> CED on 14-Apr-2022: 1,610 t for Rs 88,115 over 888 km).
- Volumes (RRs, tonnes, total freight) count every RR. Example: JCWS -> CED is Rs 1,401.3/t under D1; with the
  nominal RR included it would be Rs 1,397.4/t.
- The RR-level **median** Rs/t-km (cement 1.82, coal 3.38: the 27-Nov-2026 figures) is kept only to check that the
  earlier numbers reproduce; tonne-km weighting gives cement 1.72 and coal 2.81, because short, dearer leads weigh
  less. Costs in P1+ use D1.

## Location grades
| Grade | Meaning | Location error (from the P0 checks) |
|---|---|---|
| A | code in the public station list | station point |
| B | siding placed at its named serving station | a few km (PIN cross-check median 5.9 km) |
| C | robust centroid of the PIN's post offices (district if no PIN) | usually < 10 km, up to ~80 km |
| X | located, but its pairs fail the check below: coordinate dropped | - |
| - | not located (mostly coal/ore sidings outside the cement cluster) | - |

**Check:** the straight-line distance between two stations can never exceed the charged rail distance, and on
reliably placed (A-A) pairs the 99th percentile of the rail/straight-line ratio stays below 2.5 in every lead band, so
a ratio above 3 marks a wrong point; a station whose
pairs break these rules is graded X. JSJB and RCLM are X (their PIN lies in Howrah while erail gives Medinipur).

## Road distance (`road_km.csv`, layer P1)
- JBCT -> CED road distance 284.9 km: OSRM public demo server (`router.project-osrm.org/route/v1/driving`), car
  profile, OpenStreetMap road data (ODbL), retrieved 19-Dec-2026. The route ran between the P0 station points
  (JBCT at its serving station SLJR, grade B; CED at the PIN 700030 centroid, grade C). Only the distance is
  stored, never the coordinates.
- Plausibility: road / straight line = 1.28; road / charged rail km = 1.04 (a P1 check).
- The CED point is a PIN centroid (grade C) on Dum Dum Road, about 2-3 km from the goods shed, which lies on the
  Kolkata Circular Railway between Kolkata (KOAA) and Tala stations. The 284.9 km is kept unchanged under the frozen
  specification (docs/P1_V1_PREREGISTRATION.md).

## Road distance by OSRM (`road_km_osrm.csv`, P1 frozen rerun, claim ledger v7)
- **Scope (fixed before measuring):** every rate-valid cement OD in a non-metro market with charged rail lead
  100-500 km. That is 195 ODs and 12.76 Mt.
- **Measured:** the 144 ODs (11.23 Mt, 88.0 % of the scope tonnes) whose two ends are located in the P0 station
  master (not grade X, not flagged by the P0 location check).
- **Not measured:** the other 51 ODs keep the v6 rule (straight line x 1.28 if located, else rail km x 1.04). For 50
  of them an end is unlocated or grade X; the other 1 is flagged by the P0 location check.
- **Method:** one OSRM table request on the public demo server (`router.project-osrm.org/table/v1/driving`), car
  profile, 20 origins x 24 destinations, retrieved 19-Dec-2026.
  - Built by `tools/build_road_km_osrm.py` from the raw answer. The raw answer stays in `data/processed/`, not
    committed, because it carries the snapped points.
  - Only the road km per OD is committed, never the coordinates.
  - Largest snap from a station point to the road network: 1.15 km.
- **Transcription check:** the table was carried from the browser to the file by hand. 12 ODs were re-requested one by
  one through the OSRM route service, the 6 largest by tonnes and 6 at random, and all 12 agree to 0.1 m.
- **Licence and credit:** road distances © OpenStreetMap contributors, under the Open Database Licence (ODbL),
  https://www.openstreetmap.org/copyright. Routing by OSRM (Project OSRM demo server).

## Layer P1 inputs (19-Dec-2026)
- `cwc_rwc_handling.csv`: CWC Railside Warehouse Complex handling tariff for cement/fertiliser/salt in jute/HDPE
  bags, 16 RWCs, Rs/t ex-GST ("rates exclusive of tax"): wagon-to-stack (item A) and stack-to-truck (item B); the
  goods-shed transfer is A + B. Source: cewacor.nic.in/docs/rwc_Handling_Tariff.pdf, retrieved 19-Dec-2026. Dankuni,
  Roza and Sanathnagar print three figures per item under unclear headings; the first is used (noted per row).
- `market_type.csv`: the 27 cement goods-shed markets. Metro = inside the Kolkata Police jurisdiction, where heavy
  and medium goods vehicles may not ply 06:00-22:00 (Traffic Notification TP/25 of 07.08.2023, upheld by the Calcutta
  High Court in W.P.A. 433 of 2024 on 06.02.2024; light goods vehicles 12:00-16:00 and 22:00-06:00). The rule is CITED.
  - **Boundary check, 19-Dec-2026, before the frozen rerun.** The restricted area is the city, except the Port area
    (the port area is defined in Traffic Regulation TP/13). The notification PDF on kolkatatrafficpolice.net did not
    load, so its wording comes from the High Court judgment and from news reports.
  - **CED:** the goods shed is on the Circular Railway between Kolkata and Tala stations. That ground lies in Tala or
    Chitpur police station (Kolkata Police, North and North Suburban Division), not in a Port Division station.
  - **NACC:** the station is east of Diamond Harbour Road, with New Alipore police station to its south. The port-side
    stations South Port and Taratala end at Diamond Harbour Road.
  - **Result:** both stay metro; the other 25 markets stay non-metro, as before (ASSUMED).
  - **Still assumed:** that "Port area" means the Port Division stations (TP/13 was not opened), and the exact point of
    each goods shed. The basis column gives the sources (kolkatapolice.gov.in police-station limits; Wikipedia station
    pages).
- `published_modal_evidence.csv`: the published cement modal evidence used by validation test V2 (CMA, NITI Aayog,
  TERI 2019), with what each statement is used for.

## Final P1 round v9 (19-Dec-2026; `docs/P1B_V9_PREREGISTRATION.md`)
These inputs live in `part2/cost.py`, each with its source.

- **Last mile (goods shed or depot -> customer): 10 / 20 / 30 km, base 20 km, in every market.** Source: E29, Ranit
  Senapati (research scholar), personal communication by WhatsApp, 19-Dec-2026, relayed by Ayan: "10-30 km is a good
  estimate; same in less populated areas".
- **City trucks:**
  - small truck for dealer deliveries: 11.03 Rs/t-km;
  - medium truck for large sites: 3.61 Rs/t-km;
  - both from NCAER/DPIIT 2025 (E19) Fig 4.14, p. 63.
- **Truck split by tonnes: 80 % small, 20 % medium (ASSUMED).** Basis (E29): delivery usually goes to a dealer by small
  truck, and direct to a large site by medium truck only for unusually large orders. The effective rate is 9.546
  Rs/t-km. Big trailers are not used in cities (E29), so the 55-t class applies only to the long haul.
- **Short-haul road rates:** NCAER Fig 4.13 (p. 61) gives road cost by trip-distance class (national, 2023-24): up to
  50 km 7.14; 51-100 km 6.77; 101-200 km 4.51; 201-500 km 3.31 Rs/t-km.
  - East schedule: the NCAER classes are used below 200 km. TERI East 4.35 is extended to 200-250 km (ASSUMED).
  - No East-specific short-haul rate was found. National rates likely understate the East.
  - A class rate applies to the whole trip, so trip cost steps down at the class edges (50, 100, 200 km). This shows up
    as short-lived break-even crossings near 95-96 km (`P1_breakeven.csv`).
- **Reading the NCAER pages:** both figures were read as page images from the DPIIT copy of the report
  (master-dpiit.digifootprint.gov.in), because the ncaer.org copy is behind a bot check.
