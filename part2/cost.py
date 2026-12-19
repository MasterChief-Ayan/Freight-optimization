"""
part2/cost.py  -  door-to-door cost per tonne: rail chain vs road only (Part II, layers P1 onward).

Rail chain (plant o -> loading terminal a -> unloading terminal b -> customer d km from b):
    C_rail = T1 + W_a + F + H_b + W_b + T2(d)                                   [Rs/t]
      T1   first-mile truck (0 when the plant has its own siding)
      W_a  waiting cost at the loading siding (Part I demurrage per tonne)
      F    rail freight as charged, definition D1 (see tools/od_table.py)
      H_b  handling at the unloading goods shed (wagon -> shed -> truck)
      W_b  demurrage at the goods shed = graded charge (Part I function) for detention above free time
      T2   last-mile truck: T2(d) = anchor + slope x (d - 40 km), so T2(40) = anchor (calibration identity)
Road only:
    R1 direct            C_road = r_k x (D_road + delta)
    R2 via a city depot  C_road = r_k x D_road + H_depot + T2(d)   (same city delivery as rail; H_depot = H_b)
      r_k = long-haul road cost per t-km of truck class / source k; delta = customer offset (-d, 0, +d)
Common to both modes and NOT compared (shown apart): packing, loading at the plant, unloading at the customer,
insurance, other logistics costs. Taxes are left out on both sides (rail GST is shown for information only).

Every input is an Input with a source tag. Inputs tagged COSTDATA or ASSUMED make the results directions and
rankings, not exact rupees.

Rule: never edit rtsim/. Part I enters through its result files and its public functions only.
"""
import os
from dataclasses import dataclass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TAGS = ("REGISTER", "COSTDATA", "RULE", "RTSIM", "CITED", "ASSUMED")
D0_KM = 40.0          # typical last-mile km (TA, 12-Dec-2026: "30-50 km"; typical = midpoint)


def valid_tag(tag):
    """A tag is one of TAGS, or several joined by '+' when a value combines inputs of different kinds."""
    return bool(tag) and all(t in TAGS for t in str(tag).split("+"))


@dataclass(frozen=True)
class Input:
    value: float
    tag: str
    source: str
    unit: str = "Rs/t"

    def __post_init__(self):
        if not valid_tag(self.tag):
            raise ValueError(f"unknown source tag {self.tag!r}")
        if not self.source:
            raise ValueError("every input needs a source")


# ---------------------------------------------------------------------------------------------------------
# CITED road and truck costs (evidence IDs: 19December2026/MTP2_EVIDENCE_TABLE.md)
# ---------------------------------------------------------------------------------------------------------
ROAD_RATES = {   # long-haul road cost, Rs/t-km, by truck class or source
    "55-t trailer": Input(1.51, "CITED", "E19 NCAER/DPIIT (Sept 2025) s.4.6.6 p.62: 55-ton vehicle", "Rs/t-km"),
    "TCI-IIM low": Input(1.62, "CITED", "E25 TCI-IIM Calcutta (2016, data 2014-15): long-haul rate, low end", "Rs/t-km"),
    "all-truck average": Input(3.78, "CITED", "E19 NCAER/DPIIT (Sept 2025) executive summary: road average", "Rs/t-km"),
    "TCI-IIM high": Input(4.24, "CITED", "E25 TCI-IIM Calcutta (2016, data 2014-15): long-haul rate, high end", "Rs/t-km"),
    "East 250-750 km": Input(4.35, "CITED", "E24 TERI Vol III (2023), Rivigo index Mar-2020: East, 250-750 km", "Rs/t-km"),
    "6-t light truck": Input(11.03, "CITED", "E19 NCAER/DPIIT (Sept 2025) s.4.6.6 p.62: 6-ton vehicle", "Rs/t-km"),
}
ROAD_BASE = "all-truck average"
TRUCK_SIZE_CLASSES = ("55-t trailer", "all-truck average", "6-t light truck")   # Ayan, 19-Dec-2026

LAST_MILE_SLOPES = {   # Rs/t-km on the last-mile leg (sets how T2 changes with d)
    "CostData P25": Input(5.0, "COSTDATA", "Parameter_Ranges: road part rate, combined logistics, P25 (12 per-km rows)", "Rs/t-km"),
    "CostData median": Input(6.0, "COSTDATA", "Parameter_Ranges: road part rate, combined logistics, median (12 per-km rows)", "Rs/t-km"),
    "CostData P75": Input(7.2, "COSTDATA", "Parameter_Ranges: road part rate, combined logistics, P75 (12 per-km rows)", "Rs/t-km"),
    "6-t light truck": Input(11.03, "CITED", "E19 NCAER/DPIIT (Sept 2025) s.4.6.6 p.62: 6-ton vehicle", "Rs/t-km"),
}
SLOPE_BASE = "CostData median"

# Unloading at a goods shed (RULE + CITED); the charge itself comes from rtsim.accounting.graded_demurrage
UNLOAD_FREE_H = Input(9.0, "RULE", "Railway Board Corrigendum No. 47 to Rates Master Circular/Demurrage-Wharfage-"
                      "Waiver/2016/0, 24.01.2024: free time for unloading a BCN rake 9 h", "h")
REMOVAL_FREE_H = Input(12.0, "RULE", "same Corrigendum No. 47: free time for removal, Group-I goods shed, 12 h", "h")
UNLOAD_DETENTION_H = {   # placement -> release at unloading terminals, IR 2018-22 (E23 p. up to 65)
    "low": Input(14 + 34 / 60, "CITED", "E23 TERI Vol I (2023): unloading detention, low end 14:34 h", "h"),
    "mid": Input((14 + 34 / 60 + 18 + 40 / 60) / 2, "ASSUMED", "midpoint of the E23 range", "h"),
    "high": Input(18 + 40 / 60, "CITED", "E23 TERI Vol I (2023): unloading detention, high end 18:40 h", "h"),
}


def last_mile(d_km, anchor, slope, d0=D0_KM):
    """T2(d) = anchor + slope x (d - d0). Calibration identity: T2(d0) = anchor for every slope."""
    v = anchor + slope * (d_km - d0)
    if v < 0:
        raise ValueError(f"negative last-mile cost at {d_km} km")
    return v


def unload_demurrage_per_t(detention_h, free_h, t_per_wagon):
    """Graded demurrage per tonne for one wagon held `detention_h` with `free_h` free (Part I function, RULE)."""
    from rtsim.accounting import graded_demurrage
    from rtsim.config import Config
    return graded_demurrage(max(0.0, detention_h - free_h), Config()) / t_per_wagon


def rail_cost(T1, W_a, F, H_b, W_b, T2, warehousing=0.0):
    return T1 + W_a + F + H_b + W_b + T2 + warehousing


def road_cost(rate, road_km, variant="R1", delta=0.0, H_depot=0.0, T2=0.0):
    if variant == "R1":
        return rate * (road_km + delta)
    if variant == "R2":
        return rate * road_km + H_depot + T2
    raise ValueError(variant)


def breakeven_lead(E_rail, a, b, rate, k):
    """Rail lead L* where rail = road (R1, delta 0), with F(L) = a + b L and road km = k L.
    Rail is cheaper beyond L*. None when road's marginal cost r k is not above rail's b (road cheaper at every lead).
    """
    m = rate * k - b
    return None if m <= 0 else (E_rail + a) / m
