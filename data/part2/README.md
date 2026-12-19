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

## Layer P1 inputs (19-Dec-2026)
- `cwc_rwc_handling.csv`: CWC Railside Warehouse Complex handling tariff for cement/fertiliser/salt in jute/HDPE
  bags, 16 RWCs, Rs/t ex-GST ("rates exclusive of tax"): wagon-to-stack (item A) and stack-to-truck (item B); the
  goods-shed transfer is A + B. Source: cewacor.nic.in/docs/rwc_Handling_Tariff.pdf, retrieved 19-Dec-2026. Dankuni,
  Roza and Sanathnagar print three figures per item under unclear headings; the first is used (noted per row).
- `market_type.csv`: the 27 cement goods-shed markets. Metro = inside the Kolkata Police jurisdiction, where heavy
  and medium goods vehicles may not ply 06:00-22:00 (Traffic Notification TP/25 of 07.08.2023, upheld by the Calcutta
  High Court in W.P.A. 433 of 2024 on 06.02.2024; light goods vehicles 12:00-16:00 and 22:00-06:00). The rule is CITED;
  placing each station inside or outside the jurisdiction is ASSUMED (to confirm with Ranit).
- `published_modal_evidence.csv`: the published cement modal evidence used by validation test V2 (CMA, NITI Aayog,
  TERI 2019), with what each statement is used for.

