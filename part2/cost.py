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
import sys
from dataclasses import dataclass

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from part2.case import CASE, path  # noqa: E402

TAGS = ("REGISTER", "COSTDATA", "RULE", "RTSIM", "CITED", "ASSUMED")
ROAD, RAIL = CASE["road"], CASE["rail"]
D0_KM = ROAD["d0_km"]  # typical last-mile km (cement v9; E29 Ranit Senapati, 19-Dec-2026: "10-30 km"; base = midpoint)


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


def inp(v):
    """Input from its input-file form [value, tag, source, unit]."""
    return Input(*v)


# ---------------------------------------------------------------------------------------------------------
# Long haul: distance-band rates (Rs/t-km applied to the whole trip of a truck in that band), from the input file
# ---------------------------------------------------------------------------------------------------------
INF = math.inf
BAND_SCHEDULES = {name: [(lo, INF if hi is None else hi, inp(v)) for lo, hi, *v in rows]
                  for name, rows in ROAD["schedules"].items()}
EAST = ROAD["schedule_east"]
NATIONAL = ROAD["schedule_national"]
SCHEDULE_BASE = ROAD["schedule_base"]
TRUCK_CLASS = {k: inp(v) for k, v in ROAD["truck_classes"].items()}   # factor on the band rate
CLASS_BASE = ROAD["class_base"]

# City delivery (cement v9): dealers by small truck, large sites by medium truck; no 55-t trailer in cities (E29)
SMALL_TRUCK_RATE = inp(ROAD["city"]["small"])
MEDIUM_TRUCK_RATE = inp(ROAD["city"]["medium"])
CITY_SMALL_SHARE = inp(ROAD["city"]["small_share"])


def city_rate(small_share=None):
    """Effective city-leg rate, Rs/t-km: tonne-weighted mix of small and medium trucks."""
    s = CITY_SMALL_SHARE.value if small_share is None else small_share
    return s * SMALL_TRUCK_RATE.value + (1.0 - s) * MEDIUM_TRUCK_RATE.value


CITY_TRUCK_RATE = Input(city_rate(), ROAD["city"]["rate_tag"], ROAD["city"]["rate_source"].format(
    share=CITY_SMALL_SHARE.value, rest=1 - CITY_SMALL_SHARE.value, small=SMALL_TRUCK_RATE.value,
    medium=MEDIUM_TRUCK_RATE.value), "Rs/t-km")

# Road-only handling at both ends that the rail chain does not have (coal: truck loading at the mine and unloading
# at the plant); None in the input file = no such item (cement: packing and loading are common to both modes)
ROAD_END = None if ROAD.get("road_end") is None else inp(ROAD["road_end"])
ROAD_END_RS_T = 0.0 if ROAD_END is None else ROAD_END.value

# Transfer at the receiving terminal (cement: CWC Railside Warehouse Complex tariff, bagged cement; a plant siding
# has none: fixed levels in the input file)
TRANSFER = RAIL["transfer"]
CWC_FILE = path(TRANSFER.get("file"))
CWC_SOURCE = TRANSFER.get("source")


def handling_levels():
    """Transfer levels low/base/high, Rs/t ex-GST. cwc_file: wagon-to-stack + stack-to-truck; base at the named RWC,
    low/high over the RWCs of the named region. fixed: the levels written in the input file."""
    if TRANSFER["kind"] == "fixed":
        return {k: inp(v) for k, v in TRANSFER["levels"].items()}
    c = pd.read_csv(CWC_FILE)
    east = c[c.region == TRANSFER["region"]]
    dk = c[c.rwc == TRANSFER["base_rwc"]].transfer_rs_t.iloc[0]
    lab = TRANSFER["labels"]
    return {"low": Input(float(east.transfer_rs_t.min()), "CITED", f"{CWC_SOURCE}: {lab['low']}"),
            "base": Input(float(dk), "CITED", f"{CWC_SOURCE}: {lab['base']}"),
            "high": Input(float(east.transfer_rs_t.max()), "CITED", f"{CWC_SOURCE}: {lab['high']}")}


def band_rate(x_km, schedule=SCHEDULE_BASE):
    for lo, hi, inp_ in BAND_SCHEDULES[schedule]:
        if lo <= x_km < hi:
            return inp_.value
    raise ValueError(x_km)


def long_haul(x_km, schedule=SCHEDULE_BASE, truck=CLASS_BASE, factor=1.0):
    """Road long haul, Rs/t: class factor x band rate x km (factor = stress multiplier)."""
    return TRUCK_CLASS[truck].value * band_rate(x_km, schedule) * x_km * factor


def city_truck(d_km, factor=1.0):
    return CITY_TRUCK_RATE.value * d_km * factor


# Unloading at the receiving terminal (RULE + CITED); the charge itself comes from rtsim.accounting.graded_demurrage
UNLOAD_FREE_H = inp(RAIL["unload_free_h"])
REMOVAL_FREE_H = inp(RAIL["removal_free_h"])
UNLOAD_DETENTION_H = {k: inp(v) for k, v in RAIL["unload_detention_h"].items()}   # placement -> release (E23)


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
    for lo, hi, inp_ in BAND_SCHEDULES[schedule]:
        rate = np.where((x >= lo) & (x < hi), inp_.value, rate)
    return TRUCK_CLASS[truck].value * rate * x * factor
