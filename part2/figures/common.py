"""
part2/figures/common.py  -  one save function for every Part II figure: byte-reproducible files.

Matplotlib writes a creation timestamp into PDFs and its version string into PDFs and PNGs, so the same figure
from the same data would differ from run to run (timestamp) and from machine to machine (version). Both are
removed here; the drawn content is unchanged. tools/verify_part2.py checks every committed figure for them.
"""
import os

PDF_META = {"CreationDate": None, "ModDate": None, "Creator": None, "Producer": None}
PNG_META = {"Software": None}


def save(fig, out_dir, name):
    """Write <name>.pdf and <name>.png without timestamps or version strings."""
    for ext, meta in (("pdf", PDF_META), ("png", PNG_META)):
        fig.savefig(os.path.join(out_dir, f"{name}.{ext}"), metadata=meta)
