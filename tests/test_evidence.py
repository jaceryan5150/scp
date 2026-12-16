import csv
from datetime import datetime, timezone
from types import SimpleNamespace

from scp.evidence import evidence_rows, write_evidence_csv


def _scored():
    start = datetime(2026, 4, 1, 10, 0, tzinfo=timezone.utc)
    block = SimpleNamespace(
        ts_start=start, ts_end=start, duration_hours=1.5, active_hours=1.0,
        signals=[1, 2, 3],
    )
    result = SimpleNamespace(label="undeniable", score=0.88,
                             families={"same-host": 0.8, "server-side": 0.4})
    return [(block, result)]


def test_evidence_rows_carry_the_receipts():
    rows = evidence_rows(_scored())
    assert len(rows) == 1
    r = rows[0]
    assert r["label"] == "undeniable"
    assert r["score"] == 0.88
    assert r["families"] == "same-host:0.8;server-side:0.4"
    assert r["signal_count"] == 3
    assert r["duration_hours"] == 1.5
    assert r["active_hours"] == 1.0


def test_write_evidence_csv_writes_a_file(tmp_path):
    out = tmp_path / "evidence.csv"
    n = write_evidence_csv(_scored(), str(out))
    assert n == 1
    with open(out) as f:
        rows = list(csv.DictReader(f))
    assert rows[0]["label"] == "undeniable"
    assert rows[0]["families"] == "same-host:0.8;server-side:0.4"
