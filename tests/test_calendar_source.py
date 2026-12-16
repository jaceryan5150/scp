from scp.sources.calendar_source import CalendarSource
from scp.sources.base import Family

ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:evt-1
DTSTART:20260401T150000Z
DTEND:20260401T160000Z
SUMMARY:Acme datacenter swap
END:VEVENT
END:VCALENDAR
"""


def test_calendar_emits_server_side_meeting(tmp_path):
    ics = tmp_path / "cal.ics"
    ics.write_bytes(ICS)
    sigs = list(CalendarSource(str(ics)).fetch())
    assert len(sigs) == 1
    s = sigs[0]
    assert s.source == "calendar"
    assert s.kind == "meeting"
    assert s.family == Family.SERVER_SIDE          # the independent family
    assert s.payload["summary"] == "Acme datacenter swap"
    assert s.fingerprint == "cal:evt-1"
    assert s.ts_end - s.ts_start == 3600.0          # one hour
