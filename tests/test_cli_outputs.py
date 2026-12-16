import os
import csv
import pytest
from scp.ingest import ingest
from scp.models import RawSignal
from scp.sources.base import Family
from scp.cli import _gap_async, _evidence_async


def _raw(fp, minute, family, kind, source, dur_min=1):
    base = 1775044800.0  # 2026-04-01 10:00:00 UTC
    ts = base + minute * 60
    return RawSignal(source=source, kind=kind, family=family, node="JRYAN",
                     ts_start=ts, ts_end=ts + dur_min * 60, payload={}, fingerprint=fp)


@pytest.mark.asyncio
async def test_gap_async_returns_days_with_positive_gap(session):
    url = os.environ["SCP_TEST_DATABASE_URL"]
    await ingest(session, [
        _raw("git:1", 0, Family.SAME_HOST, "commit", "git", 30),
        _raw("afk:1", 1, Family.SAME_HOST, "active", "afk", 30),
    ])
    report = await _gap_async(url, logged_by_day={}, merge_gap_minutes=30)
    assert len(report) == 1
    assert report[0].reconstructed_hours > 0
    assert report[0].logged_hours == 0.0
    assert report[0].gap_hours == report[0].reconstructed_hours


@pytest.mark.asyncio
async def test_evidence_async_writes_csv(session, tmp_path):
    url = os.environ["SCP_TEST_DATABASE_URL"]
    await ingest(session, [_raw("git:2", 0, Family.SAME_HOST, "commit", "git", 30)])
    out = tmp_path / "ev.csv"
    n = await _evidence_async(url, str(out), merge_gap_minutes=30)
    assert n == 1
    with open(out) as f:
        rows = list(csv.DictReader(f))
    assert rows[0]["label"] == "single-camera"  # git only → no independent family
