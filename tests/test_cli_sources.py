import os
import pytest
from scp.cli import _ingest_calendar_async, _count_async


ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:evt-9
DTSTART:20260401T150000Z
DTEND:20260401T160000Z
SUMMARY:Standup
END:VEVENT
END:VCALENDAR
"""


@pytest.mark.asyncio
async def test_cli_ingest_calendar(tmp_path, session):
    ics = tmp_path / "c.ics"
    ics.write_bytes(ICS)
    url = os.environ["SCP_TEST_DATABASE_URL"]
    n = await _ingest_calendar_async(url, str(ics))
    assert n == 1
    assert await _count_async(url) == 1
