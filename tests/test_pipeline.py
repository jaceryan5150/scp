import pytest
from scp.ingest import ingest
from scp.models import RawSignal
from scp.sources.base import Family
from scp.pipeline import reconstruct_scored


def _raw(fp, minute, family, kind, source):
    base = 1775044800.0  # 2026-04-01 10:00:00 UTC
    ts = base + minute * 60
    return RawSignal(source=source, kind=kind, family=family, node="JRYAN",
                     ts_start=ts, ts_end=ts + 60, payload={}, fingerprint=fp)


@pytest.mark.asyncio
async def test_pipeline_scores_a_block_with_independent_corroboration(session):
    # one work-block: a commit (same-host) + an overlapping meeting (server-side)
    await ingest(session, [
        _raw("git:a", 0, Family.SAME_HOST, "commit", "git"),
        _raw("cal:1", 5, Family.SERVER_SIDE, "meeting", "calendar"),
    ])
    scored = await reconstruct_scored(session, merge_gap_minutes=30)
    assert len(scored) == 1
    block, result = scored[0]
    assert result.label == "undeniable"
    assert set(result.families) == {"same-host", "server-side"}


@pytest.mark.asyncio
async def test_pipeline_caps_same_host_block_at_single_camera(session):
    await ingest(session, [
        _raw("git:b", 0, Family.SAME_HOST, "commit", "git"),
        _raw("git:c", 5, Family.SAME_HOST, "commit", "git"),
    ])
    scored = await reconstruct_scored(session, merge_gap_minutes=30)
    assert len(scored) == 1
    _, result = scored[0]
    assert result.label == "single-camera"
