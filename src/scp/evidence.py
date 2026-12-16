from __future__ import annotations
import csv

_FIELDS = ["ts_start", "ts_end", "duration_hours", "active_hours", "label", "score",
           "families", "signal_count"]


def evidence_rows(scored_blocks) -> list[dict]:
    """One row per block: the claim AND its independent-family receipts.

    The evidence travels with the score — an 'undeniable' label is always
    accompanied by the families that earned it (spec invariant #6).
    Both span (duration_hours) and AFK-attested hours (active_hours) are
    included so consumers can distinguish foreground-idle time from actual
    keyboard activity."""
    rows = []
    for block, r in scored_blocks:
        rows.append({
            "ts_start": block.ts_start.isoformat(),
            "ts_end": block.ts_end.isoformat(),
            "duration_hours": round(block.duration_hours, 3),
            "active_hours": round(block.active_hours, 3),
            "label": r.label,
            "score": r.score,
            "families": ";".join(f"{k}:{v}" for k, v in sorted(r.families.items())),
            "signal_count": len(block.signals),
        })
    return rows


def write_evidence_csv(scored_blocks, path: str) -> int:
    rows = evidence_rows(scored_blocks)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=_FIELDS)
        w.writeheader()
        w.writerows(rows)
    return len(rows)
