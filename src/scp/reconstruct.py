from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Protocol


class SignalLike(Protocol):
    ts_start: datetime
    ts_end: datetime
    family: str
    source: str
    kind: str


@dataclass
class WorkBlock:
    ts_start: datetime
    ts_end: datetime
    signals: list = field(default_factory=list)

    @property
    def duration_hours(self) -> float:
        return (self.ts_end - self.ts_start).total_seconds() / 3600

    @property
    def active_hours(self) -> float:
        """Keystroke-attested active hours: sum of AFK 'active' spans in the block.
        Window-focus spans are excluded (they include foreground-but-AFK time)."""
        secs = sum(
            (s.ts_end - s.ts_start).total_seconds()
            for s in self.signals if s.kind == "active"
        )
        return secs / 3600


def reconstruct(signals, merge_gap_minutes: int = 30) -> list[WorkBlock]:
    """Cluster time-adjacent signals into work-blocks. Domain-agnostic.

    Two signals join the same block when the gap between the running block end
    and the next signal's start is <= merge_gap_minutes. Input order does not
    matter (sorted here by ts_start)."""
    rows = sorted(signals, key=lambda s: s.ts_start)
    if not rows:
        return []
    gap = timedelta(minutes=merge_gap_minutes)
    blocks: list[WorkBlock] = []
    cur = [rows[0]]
    cur_end = rows[0].ts_end
    for s in rows[1:]:
        if s.ts_start - cur_end <= gap:
            cur.append(s)
            if s.ts_end > cur_end:
                cur_end = s.ts_end
        else:
            blocks.append(WorkBlock(cur[0].ts_start, cur_end, cur))
            cur = [s]
            cur_end = s.ts_end
    blocks.append(WorkBlock(cur[0].ts_start, cur_end, cur))
    return blocks
