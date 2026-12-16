from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
from datetime import date


@dataclass
class DayGap:
    day: date
    reconstructed_hours: float
    logged_hours: float

    @property
    def gap_hours(self) -> float:
        return round(self.reconstructed_hours - self.logged_hours, 2)


def gap_report(scored_blocks, logged_by_day: dict[date, float] | None = None) -> list[DayGap]:
    """Per-day reconstructed work-block hours vs logged hours → the gap.

    Reconstructed work stands on its own; the logged record is only the
    baseline we subtract to surface what went unrecorded (spec §8)."""
    logged = logged_by_day or {}
    recon: dict[date, float] = defaultdict(float)
    for block, _result in scored_blocks:
        recon[block.ts_start.date()] += block.active_hours
    days = sorted(set(recon) | set(logged))
    return [
        DayGap(d, round(recon.get(d, 0.0), 2), round(logged.get(d, 0.0), 2))
        for d in days
    ]
