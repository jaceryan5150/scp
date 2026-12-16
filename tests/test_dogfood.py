import pytest
from scp.ingest import ingest
from scp.models import RawSignal
from scp.sources.base import Family
from scp.pipeline import reconstruct_scored
from scp.report import gap_report


def _raw(fp, minute, family, kind, source, dur_min=1):
    base = 1775044800.0  # 2026-04-01 10:00:00 UTC
    ts = base + minute * 60
    return RawSignal(source=source, kind=kind, family=family, node="JRYAN",
                     ts_start=ts, ts_end=ts + dur_min * 60, payload={}, fingerprint=fp)


@pytest.mark.asyncio
async def test_dogfood_independence_floor_and_gap(session):
    # Block A: a commit (same-host) overlapped by a 60-min meeting (server-side)
    # Block B (135 min later): a lone commit, same-host only
    await ingest(session, [
        _raw("git:A", 0, Family.SAME_HOST, "commit", "git"),
        _raw("cal:A", 5, Family.SERVER_SIDE, "meeting", "calendar", dur_min=60),
        _raw("afk:A", 1, Family.SAME_HOST, "active", "afk", dur_min=30),
        _raw("git:B", 200, Family.SAME_HOST, "commit", "git"),
    ])
    scored = await reconstruct_scored(session, merge_gap_minutes=30)
    assert len(scored) == 2

    by_label = {r.label for _, r in scored}
    # The floor holds: calendar (server-side) unlocks 'undeniable' for block A;
    # block B (same-host only) is capped at 'single-camera'.
    assert by_label == {"undeniable", "single-camera"}

    # The gap: reconstructed work exists; the entered record (CW) is empty.
    report = gap_report(scored, logged_by_day={})
    total_recon = sum(d.reconstructed_hours for d in report)
    assert total_recon > 0
    assert all(d.logged_hours == 0.0 for d in report)
    assert all(d.gap_hours == d.reconstructed_hours for d in report)
