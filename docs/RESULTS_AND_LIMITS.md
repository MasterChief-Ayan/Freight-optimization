# MTP Part II: results and limits (one page, 21-Dec-2026)

Ayan Ahmed (22MF3IM04), IIT Kharagpur. Supervisor: Prof. Biswajit Mahanty.

**Question.** For Eastern Railway (ER) freight, how much door-to-door cost per tonne (truck + terminal + rail) could
be saved against today's flows, and which levers matter most?

**Method.** ER inward freight register, Jan 2022 - Aug 2026 (220,395 receipts). Each leg priced from its own source
(register freight, IR tariff, CWC handling, NCAER / TERI truck rates); terminal waiting from the Part I simulation.
Transport LPs, Latin-hypercube uncertainty, a cost-sharing game; every test written down before its run; 109
automated checks (plus 107 for Part I). Two cases, same code: cement to 27 goods sheds (26.9 Mt), coal to 14
destinations (166.3 Mt).

**[FINDING]** rests on the register, rules or cited sources only. **[DIRECTION]** also rests on an assumed input:
read it as a ranking, not an exact figure.

| Rail only, today's routes and origin tonnes | Cement | Coal |
|---|---|---|
| Re-assigning each firm's / owner's own origins | 2.9 % of the rail bill (Rs 12.5 cr/yr) | 2.34 % (Rs 51.9 cr/yr) |
| Origins pooled across firms (benchmark) | 8.8 % | 7.91 % |
| Share of the gap (pooled minus own) needing cooperation between independent firms / owners | 89.6 % | 82.7 % |
| Part I's package A at the receiving end: cut in waiting cost | Rs 11.5 cr/yr | Rs 56.9 cr/yr |

**Results**
1. **[DIRECTION]** Firms are near-optimal in their own origin choice, in both commodities.
2. **[DIRECTION]** Most of what is left needs cooperation between independent firms, restricted by competition law
   (CCI cement orders, 2012 and 2016) and by Ministry of Coal grade and sector rules.
3. **[DIRECTION]** Receiving-end paperwork (24/7 placement advice and release, digital release reporting) is a lever
   about as large as re-assignment, with no change of route or partner.
4. **[FINDING]** IR charges its class tariff exactly (every rate-valid cement class-140A tonne at the slab rate), but
   route-specific charges are not in the slab: the apparent Rs 2.5 cr/yr gain from switching cement goods sheds is an
   estimation artefact.
5. **[FINDING]** Tariff concessions are mostly transfers: waiving the busy-season charge moves Rs 38.7 cr/yr from IR
   to cement shippers; its real effect is about Rs 0.7 cr/yr [DIRECTION].
6. **[DIRECTION]** Rail freight, not the terminal ends, dominates cement door-to-door cost (ends 326-509 Rs/t against
   749 Rs/t of freight). Below about 300 km rail and road are near cost parity for cement; for coal rail is cheaper
   than road only from 285 to 721 km, and road does not apply at the DVC and NTPC power stations (69.9 % of coal
   tonnes), which receive rakes only.
7. Claims: C1 dropped, C2 borderline, C3 weakened, C4 dropped, C5 weakened; the strict "no code change" test on coal
   was not met, and the test with three declared fixes passed.

**Limits**
- Origin capacity is taken as today's loaded tonnes; no plant capacity, cement grade or coal GCV in the register.
- Truck costs come from published ranges; rail-vs-road verdicts below 300 km fail the revealed-preference check.
- Waiting costs rest on an assumed rake idle cost and on a simulation calibrated to a published band but not yet
  validated: siding time logs are awaited. For coal the shunting-loco count is assumed and the simulation's
  calibration falls outside the published band.
- Cooperation values are upper bounds; legal and contractual limits are not modelled.

**Next.** MTP-2 thesis write-up; review of the procedure for practitioners (`docs/PROCEDURE.md`).
