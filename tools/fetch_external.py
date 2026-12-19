"""
fetch_external.py  -  download the two public datasets used by Part II (P0 station master).

    python tools/fetch_external.py          # idempotent; skips files already present with the right size

Both are pinned to a commit so every run reads identical bytes. They are written to data/external/
(git-ignored): the datameet file states no licence in its repository, so it is not redistributed
here; the PIN directory is Government of India open data (data.gov.in, GODL-India) mirrored on GitHub.
Details and attribution: data/part2/README.md.
"""
import hashlib
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = os.path.join(ROOT, "data", "external")

SOURCES = {
    # name: (url pinned to a commit, target file, expected sha256)
    "datameet_railways": (
        "https://raw.githubusercontent.com/datameet/railways/"
        "e0c538a1e41ae5eace454d2818902e1065608e16/stations.json",
        os.path.join(EXT, "datameet_railways", "stations.json"),
        "9bd5e1da3a859e5359a95f40b6009aa468efb177da4faac57ffdcd7daeb4df18",
    ),
    "pincodes_india": (
        "https://raw.githubusercontent.com/dropdevrahul/pincodes-india/"
        "d817d3e652e8167a70507350d9a8e4acda9113ef/pincode.csv",
        os.path.join(EXT, "pincodes_india", "pincode.csv"),
        "84af12fa29adddedfa9addcf46546000d89d2e2899b2993dc88050fafc8861e2",
    ),
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(name):
    url, target, _ = SOURCES[name]
    if os.path.exists(target) and os.path.getsize(target) > 0:
        return target
    os.makedirs(os.path.dirname(target), exist_ok=True)
    print(f"downloading {name} ...")
    urllib.request.urlretrieve(url, target)
    return target


def main():
    bad = 0
    for name, (_, _, expected) in SOURCES.items():
        path = fetch(name)
        h = sha256(path)
        ok = h == expected
        bad += not ok
        print(f"{name:20s} {os.path.getsize(path):>10,d} bytes  sha256 {h[:16]}  "
              f"{'OK' if ok else 'MISMATCH'}  {os.path.relpath(path, ROOT)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
