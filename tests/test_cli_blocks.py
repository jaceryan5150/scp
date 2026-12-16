import os
import pytest
from scp.ingest import ingest
from scp.models import RawSignal
from scp.sources.base import Family
from scp.cli import _blocks_async


def _raw(fp, minute, family, kind, source):
    base = 1775044800.0
    ts = base + minute * 60
    return RawSignal(source=source, kind=kind, family=family, node="JRYAN",
                     ts_start=ts, ts_end=ts + 60, payload={}, fingerprint=fp)


@pytest.mark.asyncio
async def test_blocks_async_returns_scored_blocks(session):
    url = os.environ["SCP_TEST_DATABASE_URL"]
    await ingest(session, [
        _raw("git:x", 0, Family.SAME_HOST, "commit", "git"),
        _raw("cal:y", 5, Family.SERVER_SIDE, "meeting", "calendar"),
    ])
    scored = await _blocks_async(url, merge_gap_minutes=30)
    assert len(scored) == 1
    _, result = scored[0]
    assert result.label == "undeniable"
