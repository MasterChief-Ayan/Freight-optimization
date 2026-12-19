"""
part2/cost.py  -  door-to-door cost per tonne: rail chain vs road only (Part II, layers P1 onward).

Rail chain (plant o -> loading terminal a -> unloading terminal b -> customer d km from b):
    C_rail = T1 + W_a + F + H_b + W_b + T2(d)                                   [Rs/t]
      T1   first-mile truck (0 when the plant has its own siding)
      W_a  waiting cost at the loading siding (Part I demurrage per tonne)
      F    rail freight as charged, definition D1 (see tools/od_table.py)
      H_b  handling at the unloading goods shed (wagon -> shed -> truck)
      W_b  demurrage at the goods shed = graded charge (Part I function) for detention above free time
      T2   last-mile truck = reference truck C_ref(d)
Road only:
    R1 direct            C_road = C_k(D_road + delta)
    R2 via a city depot  C_road = C_k(D_road) + H_depot + C_ref(d)   (same city delivery as rail; H_depot = H_b)
      C_k = truck of class / source k = C_ref x (its Rs/t-km / 3.78); delta = customer offset (-d, 0, +d)
Every truck leg uses ONE function C(x) = f + r x (TruckCost below), so rail and road pay the same fixed part.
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

# ---------------------------------------------------------------------------------------------------------
# ONE truck-cost function for every truck leg (first mile, last mile, direct road, road trunk to a depot)
#   C(x) = f + r x  [Rs/t], x = road km;  average rate C(x)/x = r + f/x falls with distance
#   f = fixed part per tonne: loading, waiting and unloading time, minimum trip charge, city access
#   r = distance rate per t-km: running cost including empty running
# The reference truck is calibrated on two anchors: a SHORT leg from the survey (COSTDATA, at 40 km) and a LONG leg
# from NCAER's all-truck average (CITED, at x_L km). Truck classes and other road sources scale the reference
# truck by (their Rs/t-km) / 3.78 at every distance (ASSUMED: fixed and distance costs per tonne scale alike).
# ---------------------------------------------------------------------------------------------------------
X_S_KM = 40.0
SHORT_ANCHORS = {   # cost of a 40 km truck leg, Rs/t (COSTDATA; TA: last mile 30-50 km, typical 40)
    "per-km rows median": Input(240.0, "COSTDATA", "Parameter_Ranges: road part at typical last-mile km "
                                "(rate x 40 km), median of the 12 per-km rows (all grades)"),
    "grade-A median": Input(408.0, "COSTDATA", "Parameter_Ranges: last mile (station -> final destination), "
                            "median of grade-A firms"),
    "Nuvoco F02": Input(536.0, "COSTDATA", "Firms_Standardized F02 (Nuvoco, grade A): last mile"),
}
SHORT_BASE = "Nuvoco F02"
LONG_REF = ROAD_RATES[ROAD_BASE]          # 3.78 Rs/t-km, NCAER all-truck average
X_L_KM = {   # distance at which the NCAER average rate is taken to hold (not stated by NCAER)
    "250 km": Input(250.0, "ASSUMED", "lower end of TERI's East 250-750 km band (E24)", "km"),
    "300 km": Input(300.0, "ASSUMED", "inside TERI's 250-750 km band and near this pair's 285 road km; with the "
                    "Nuvoco anchor it reproduces NCAER's 2.7-3.1 Rs/t-km beyond 500 km", "km"),
    "500 km": Input(500.0, "ASSUMED", "midpoint of TERI's 250-750 km band; ~average road haul (E26)", "km"),
}
X_L_BASE = "300 km"
NCAER_LONG_BAND = (Input(2.7, "CITED", "E19 NCAER/DPIIT (Sept 2025) s.4.6.4: beyond 500 km rates settle at "
                         "about 2.7-3.1 Rs/t-km", "Rs/t-km"),
                   Input(3.1, "CITED", "same", "Rs/t-km"))
# plausibility of the fixed part from time costs (E25 TCI-IIM, 2014-15 prices)
TRUCK_DELAY_RS_PER_H = Input(109.53, "CITED", "E25 TCI-IIM (2016, data 2014-15): truck delay cost per hour", "Rs/h")
TRUCK_TERMINAL_H = Input(5.0, "CITED", "E25 TCI-IIM: loading/documentation 4.5-5 h per trip (upper end); the same "
                         "again for unloading ASSUMED", "h")
TRUCK_PAYLOAD_T = Input(35.0, "RTSIM", "Part I rtsim TruckConfig.truck_capacity_t (ASSUMED there)", "t")


@dataclass(frozen=True)
class TruckCost:
    f: float          # Rs/t per trip
    r: float          # Rs/t-km
    label: str

    def cost(self, x_km):
        return self.f + self.r * x_km

    def avg_rate(self, x_km):
        return self.cost(x_km) / x_km

    def scaled(self, k, label):
        return TruckCost(self.f * k, self.r * k, label)


def calibrate_truck(short_cost, long_rate, x_long, x_short=X_S_KM, label="reference truck"):
    """Two-anchor calibration: C(x_short) = short_cost and C(x_long) = long_rate x x_long."""
    r = (long_rate * x_long - short_cost) / (x_long - x_short)
    f = short_cost - r * x_short
    if r <= 0 or f < 0:
        raise ValueError(f"anchors give f {f:.1f}, r {r:.3f}: not a valid truck cost")
    return TruckCost(f, r, label)


def fixed_part_from_time():
    """Time-based fixed part per tonne: (loading + unloading hours) x delay cost / payload (CITED + RTSIM)."""
    return 2 * TRUCK_TERMINAL_H.value * TRUCK_DELAY_RS_PER_H.value / TRUCK_PAYLOAD_T.value


# Unloading at a goods shed (RULE + CITED); the charge itself comes from rtsim.accounting.graded_demurrage
UNLOAD_FREE_H = Input(9.0, "RULE", "Railway Board Corrigendum No. 47 to Rates Master Circular/Demurrage-Wharfage-"
                      "Waiver/2016/0, 24.01.2024: free time for unloading a BCN rake 9 h", "h")
REMOVAL_FREE_H = Input(12.0, "RULE", "same Corrigendum No. 47: free time for removal, Group-I goods shed, 12 h", "h")
UNLOAD_DETENTION_H = {   # placement -> release at unloading terminals, IR 2018-22 (E23 p. up to 65)
    "low": Input(14 + 34 / 60, "CITED", "E23 TERI Vol I (2023): unloading detention, low end 14:34 h", "h"),
    "mid": Input((14 + 34 / 60 + 18 + 40 / 60) / 2, "ASSUMED", "midpoint of the E23 range", "h"),
    "high": Input(18 + 40 / 60, "CITED", "E23 TERI Vol I (2023): unloading detention, high end 18:40 h", "h"),
}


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


def breakeven_lead(rail_intercept, rail_slope, road_intercept, road_slope):
    """Lead L where rail(L) = rail_intercept + rail_slope L equals road(L) = road_intercept + road_slope L.
    Returns (L, note): rail is cheaper beyond L when road_slope > rail_slope."""
    num, den = rail_intercept - road_intercept, road_slope - rail_slope
    if den <= 0:
        return (None, "road cheaper at every lead" if num > 0 else "rail cheaper at every lead")
    if num <= 0:
        return (0.0, "rail cheaper at every lead")
    return (num / den, "rail cheaper beyond")
