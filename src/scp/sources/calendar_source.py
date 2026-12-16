from __future__ import annotations
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Iterable

from icalendar import Calendar

from scp.models import RawSignal
from scp.sources.base import Family


def _to_epoch(value) -> float:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.timestamp()
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day,
                        tzinfo=timezone.utc).timestamp()
    raise TypeError(f"unsupported DTSTART/DTEND type: {type(value)!r}")


class CalendarSource:
    """Parse a standard .ics file → server-side 'meeting' signals.

    Calendar lives off the work machine, so it is a physically-independent
    family — the first that can unlock 'undeniable' (spec §6)."""
    name = "calendar"

    def __init__(self, ics_path: str):
        self.ics_path = ics_path

    def fetch(self) -> Iterable[RawSignal]:
        cal = Calendar.from_ical(Path(self.ics_path).read_bytes())
        for ev in cal.walk("VEVENT"):
            uid = str(ev.get("UID"))
            start = _to_epoch(ev.get("DTSTART").dt)
            end = _to_epoch(ev.get("DTEND").dt)
            yield RawSignal(
                source="calendar", kind="meeting", family=Family.SERVER_SIDE,
                node="calendar", ts_start=start, ts_end=end,
                payload={"summary": str(ev.get("SUMMARY", "")), "uid": uid},
                fingerprint=f"cal:{uid}",
            )
