"""
part2/case.py  -  the case a Part II run is about (P7 step A: every case-specific value lives in inputs/<case>.json).

    PART2_CASE=cement_er  python part2/p1_jbct_ced.py     (default: cement_er)
    PART2_CASE=coal_mtps14 python part2/p1_jbct_ced.py

The code holds the method; the input file holds the case: commodity group, destinations, the focus pair, which legs of
the rail chain apply, the road rules, the rake profile, the source files (consignor, firm and group maps, tariff,
market types), the ranges, the run grids, the notes written into the summaries, and the checker's case facts.
Every path in an input file is relative to the repository root.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = os.environ.get("PART2_CASE", "cement_er")
FILE = os.path.join(ROOT, "inputs", f"{NAME}.json")
REQUIRED = ("case", "tag", "commodity_group", "out_dir", "destinations", "firm", "files", "p0", "p1", "p2", "p3",
            "p4", "p4b", "p5", "layers")


def load(path=FILE):
    with open(path) as f:
        c = json.load(f)
    missing = [k for k in REQUIRED if k not in c]
    if missing:
        raise KeyError(f"{path}: missing keys {missing}")
    return c


CASE = load()
TAG = CASE["tag"]
GROUP = CASE["commodity_group"]
OUT = os.path.join(ROOT, CASE["out_dir"])


def path(rel):
    """Absolute path of a repository-relative path from the input file (None stays None)."""
    return None if rel is None else os.path.join(ROOT, rel)


def out(name):
    """Output file of this case; '{tag}' in the name becomes the case tag (P0_{tag}_ods.csv)."""
    return os.path.join(OUT, name.format(tag=TAG))


def rows(d):
    """Register rows of the case: its commodity group and, if listed, its destinations only."""
    x = d[d.group == GROUP]
    if CASE["destinations"] is not None:
        x = x[x.to.isin(CASE["destinations"])]
    return x


def firm_of(d):
    """Firm of each register row: the columns named in the input file joined by '|', then mapped through the firm
    map if one is given (cement: the consignor code itself). A row with no map entry is an error, not a default."""
    f = CASE["firm"]
    cols = f["columns"]
    key = d[cols[0]].astype(str) if len(cols) == 1 else d[cols].astype(str).agg("|".join, axis=1)
    if f.get("map") is None:
        return key
    import pandas as pd
    m = pd.read_csv(path(f["map"]), dtype=str)
    m["key"] = m[cols].agg("|".join, axis=1)
    mp = m.set_index("key").firm
    miss = sorted(set(key) - set(mp.index))
    if miss:
        raise KeyError(f"firm map {f['map']} has no row for {miss[:10]} ({len(miss)} keys)")
    return key.map(mp)
