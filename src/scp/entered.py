from __future__ import annotations
import csv
from collections import defaultdict
from datetime import date, datetime


def load_logged_csv(path: str) -> dict[date, float]:
    """Load the entered record from a CSV (columns: date YYYY-MM-DD, hours).

    Returns logged hours per day. This is NOT a source of truth — it is the
    thing we reconcile reconstructed work AGAINST (spec invariant #3)."""
    out: dict[date, float] = defaultdict(float)
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            d = datetime.strptime(row["date"].strip(), "%Y-%m-%d").date()
            out[d] += float(row["hours"])
    return dict(out)
