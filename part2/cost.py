"""
part2/cost.py  -  door-to-door cost per tonne: rail chain vs road only (Part II, layers P1 onward).

Every leg is priced from its own published source (Ayan, 19-Dec-2026 06:47; the single f + r x fit is dropped):

Rail chain (plant o -> loading siding a -> unloading goods shed b -> customer d km from b):
    C_rail = T1 + W_a + F + H_gs + W_b + C_city(d)                                       [Rs/t]
      T1      first-mile truck (0 when the plant has its own siding)
      W_a     waiting cost at the loading siding (Part I demurrage per tonne)
      F       rail freight as charged, ex-GST, definition D1 (tools/od_table.py)
      H_gs    goods-shed transfer: unload wagon and stack + take from stack and load truck (CWC RWC tariff)
      W_b     demurrage at the goods shed = graded charge (Part I function) for detention above free time
      C_city  city-delivery truck = mix of NCAER small and medium trucks x d (v9: dealers by small truck,
              large sites by medium truck; E19 Fig 4.14, E29)
Road only, by market type (Kolkata Police TP/25 of 07.08.2023: HGV/MGV may not ply in the city 06:00-22:00):
    metro (via depot)   C_road = C_lh(D_road) + H_depot + C_city(d)       H_depot = same CWC transfer
    non-metro (direct)  C_road = C_lh(D_road + delta)
      C_lh(x) = class factor x band rate(x) x x : long haul at NCAER or TERI distance-band rates (CITED)
Common to both modes and NOT compared (shown apart): packing, loading at the plant, unloading at the customer,
insurance, other logistics costs. Taxes are left out on both sides: rail freight is ex-GST, the CWC tariff is
"exclusive of tax", and NCAER's road cost breakdown (fuel, annual costs, tolls, driver, misc., informal) has no
GST line. GST parity is a stress factor (part2/p1_jbct_ced.py).

Every input is an Input with a source tag. Results resting on ASSUMED inputs are directions and rankings.
Rule: never edit rtsim/. Part I enters through its result files and its public functions only.
"""
import math
import os
from dataclasses import dataclass

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TAGS = ("REGISTER", "COSTDATA", "RULE", "RTSIM", "CITED", "ASSUMED")
D0_KM = 20.0          # typical last-mile km (v9; E29 Ranit Senapati, 19-Dec-2026: "10-30 km"; base = midpoint)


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
# Long haul: distance-band rates (Rs/t-km applied to the whole trip of a truck in that band)
# ---------------------------------------------------------------------------------------------------------
INF = math.inf
NCAER_SHORT = [   # E19 NCAER Fig 4.13 p.61: road cost by trip-distance class, national, 2023-24 (v9)
    (0, 50, Input(7.14, "CITED", "E19 NCAER Fig 4.13 p.61: trips up to 50 km", "Rs/t-km")),
    (50, 100, Input(6.77, "CITED", "E19 NCAER Fig 4.13 p.61: trips 51-100 km", "Rs/t-km")),
    (100, 200, Input(4.51, "CITED", "E19 NCAER Fig 4.13 p.61: trips 101-200 km", "Rs/t-km")),
]
EAST = "East (TERI 2020; NCAER below 200 km)"
NATIONAL = "National (NCAER 2025)"
BAND_SCHEDULES = {
    EAST: NCAER_SHORT + [
        (200, 250, Input(4.35, "CITED+ASSUMED", "E24 TERI Vol III Table 4 gives no band below 250 km; the East "
                         "250-750 km rate is extended to 200 km (NCAER national classes below 200 km)", "Rs/t-km")),
        (250, 750, Input(4.35, "CITED", "E24 TERI Vol III Table 4: East, 250-750 km (Mar 2020)", "Rs/t-km")),
        (750, INF, Input(2.62, "CITED", "E24 TERI Vol III Table 4: East, >750 km (Mar 2020)", "Rs/t-km")),
    ],
    NATIONAL: NCAER_SHORT + [
        (200, 500, Input(3.31, "CITED", "E19 NCAER Fig 4.13 p.61: trips 201-500 km", "Rs/t-km")),
        (500, 1000, Input(2.95, "CITED", "E19 NCAER Table 4.3 p.61: distance group 500-1,000 km", "Rs/t-km")),
        (1000, 1500, Input(3.06, "CITED", "E19 NCAER Table 4.3: 1,000-1,500 km", "Rs/t-km")),
        (1500, INF, Input(3.04, "CITED", "E19 NCAER Table 4.3: 1,500-2,500 km", "Rs/t-km")),
    ],
}
SCHEDULE_BASE = EAST
TRUCK_CLASS = {   # factor on the band rate (NCAER class cost / NCAER all-truck average 3.78)
    "fleet average": Input(1.0, "CITED", "band rates are fleet averages", "x"),
    "55-t trailer": Input(1.51 / 3.78, "CITED+ASSUMED", "E19 NCAER s.4.6.6: 55-ton 1.51 / average 3.78; the ratio "
                          "is ASSUMED to hold in every band", "x"),
    "6-t light truck": Input(11.03 / 3.78, "CITED+ASSUMED", "E19 NCAER s.4.6.6: 6-ton 11.03 / average 3.78; the "
                             "ratio is ASSUMED to hold in every band", "x"),
}
CLASS_BASE = "fleet average"

# City delivery (v9): dealers by small truck, large sites by medium truck; no 55-t trailer in cities (E29)
SMALL_TRUCK_RATE = Input(11.03, "CITED", "E19 NCAER Fig 4.14 p.63: light commercial vehicle (s.4.6.6: 6-ton) 11.03",
                         "Rs/t-km")
MEDIUM_TRUCK_RATE = Input(3.61, "CITED", "E19 NCAER Fig 4.14 p.63: medium truck 3.61", "Rs/t-km")
CITY_SMALL_SHARE = Input(0.8, "ASSUMED", "E29 (Ranit, 19-Dec-2026): delivery usually to a dealer by small truck; "
                         "direct to large sites by medium truck only for unusually large orders; tonne share of "
                         "small trucks ASSUMED 0.8", "share")


def city_rate(small_share=None):
    """Effective city-leg rate, Rs/t-km: tonne-weighted mix of small and medium trucks."""
    s = CITY_SMALL_SHARE.value if small_share is None else small_share
    return s * SMALL_TRUCK_RATE.value + (1.0 - s) * MEDIUM_TRUCK_RATE.value


CITY_TRUCK_RATE = Input(city_rate(), "CITED+ASSUMED", f"mix {CITY_SMALL_SHARE.value:.0%} small "
                        f"({SMALL_TRUCK_RATE.value}) + {1 - CITY_SMALL_SHARE.value:.0%} medium "
                        f"({MEDIUM_TRUCK_RATE.value}), E19 Fig 4.14 and E29", "Rs/t-km")

# Goods-shed and depot transfer: CWC Railside Warehouse Complex tariff, bagged cement (data/part2/cwc_rwc_handling.csv)
CWC_FILE = os.path.join(ROOT, "data", "part2", "cwc_rwc_handling.csv")
CWC_SOURCE = "CWC RWC handling tariff (cewacor.nic.in/docs/rwc_Handling_Tariff.pdf), cement in jute/HDPE bags"


def handling_levels():
    """Transfer = wagon-to-stack + stack-to-truck, Rs/t ex-GST: base Dankuni (WB), low/high over the 4 East RWCs."""
    c = pd.read_csv(CWC_FILE)
    east = c[c.region == "East"]
    dk = c[c.rwc == "Dankuni"].transfer_rs_t.iloc[0]
    return {"low": Input(float(east.transfer_rs_t.min()), "CITED", f"{CWC_SOURCE}: East minimum (Pahleja)"),
            "base": Input(float(dk), "CITED", f"{CWC_SOURCE}: Dankuni, West Bengal (91 + 91)"),
            "high": Input(float(east.transfer_rs_t.max()), "CITED", f"{CWC_SOURCE}: East maximum (Hatia)")}


def band_rate(x_km, schedule=SCHEDULE_BASE):
    for lo, hi, inp in BAND_SCHEDULES[schedule]:
        if lo <= x_km < hi:
            return inp.value
    raise ValueError(x_km)


def long_haul(x_km, schedule=SCHEDULE_BASE, truck=CLASS_BASE, factor=1.0):
    """Road long haul, Rs/t: class factor x band rate x km (factor = stress multiplier)."""
    return TRUCK_CLASS[truck].value * band_rate(x_km, schedule) * x_km * factor


def city_truck(d_km, factor=1.0):
    return CITY_TRUCK_RATE.value * d_km * factor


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


def rail_cost(T1, W_a, F, H_gs, W_b, C_city, warehousing=0.0):
    return T1 + W_a + F + H_gs + W_b + C_city + warehousing


def road_cost(market_type, lh, H_depot, C_city):
    """metro: long haul + depot transfer + city truck; non-metro: long haul only (direct)."""
    if market_type == "metro":
        return lh + H_depot + C_city
    if market_type == "non-metro":
        return lh
    raise ValueError(market_type)


def crossings(lead_km, diff):
    """Leads where rail - road changes sign (linear interpolation on the grid). diff < 0 means rail cheaper."""
    out = []
    for i in range(1, len(lead_km)):
        a, b = diff[i - 1], diff[i]
        if (a > 0) != (b > 0):
            out.append((lead_km[i - 1] + (lead_km[i] - lead_km[i - 1]) * a / (a - b), "rail cheaper beyond"
                        if b <= 0 else "road cheaper beyond"))
    return out


def long_haul_array(x_km, schedule=SCHEDULE_BASE, truck=CLASS_BASE, factor=1.0):
    """Vectorised long_haul for an array of road km."""
    import numpy as np
    x = np.asarray(x_km, dtype=float)
    rate = np.full(x.shape, np.nan)
    for lo, hi, inp in BAND_SCHEDULES[schedule]:
        rate = np.where((x >= lo) & (x < hi), inp.value, rate)
    return TRUCK_CLASS[truck].value * rate * x * factor
