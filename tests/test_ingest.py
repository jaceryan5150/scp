import pytest
from scp.ingest import ingest
from scp.models import RawSignal
from scp.sources.base import Family


def _raw(sha: str) -> RawSignal:
    return RawSignal(
        source="git", kind="commit", family=Family.SAME_HOST, node="JRYAN",
        ts_start=1779000000.0, ts_end=1779000000.0,
        payload={"sha": sha, "subject": "x"}, fingerprint=f"git:{sha}",
    )


@pytest.mark.asyncio
async def test_ingest_inserts_new_signals(session):
    inserted = await ingest(session, [_raw("a"), _raw("b")])
    assert inserted == 2


@pytest.mark.asyncio
async def test_ingest_is_idempotent_on_fingerprint(session):
    await ingest(session, [_raw("a"), _raw("b")])
    inserted = await ingest(session, [_raw("a"), _raw("b"), _raw("c")])
    assert inserted == 1  # only "c" is new
