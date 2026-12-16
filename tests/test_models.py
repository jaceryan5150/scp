from scp.models import Signal, RawSignal
from scp.sources.base import Family


def test_rawsignal_to_orm_row_sets_fields():
    raw = RawSignal(
        source="git", kind="commit", family=Family.SAME_HOST,
        node="JRYAN", actor="me",
        ts_start=1779000000.0, ts_end=1779000000.0,
        payload={"sha": "abc123", "repo": "scp", "subject": "x"},
        fingerprint="git:abc123",
    )
    row = raw.to_row()
    assert isinstance(row, Signal)
    assert row.source == "git"
    assert row.family == "same-host"
    assert row.fingerprint == "git:abc123"
    assert row.payload["sha"] == "abc123"
    assert row.lat is None and row.lng is None
