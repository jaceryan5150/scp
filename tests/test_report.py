from datetime import datetime, timezone, date
from types import SimpleNamespace

from scp.report import gap_report, DayGap


def _scored(day_hours):
    """Build (block, result) pairs; result is irrelevant to the gap math."""
    out = []
    for d, hours in day_hours:
        start = datetime(d.year, d.month, d.day, 10, 0, tzinfo=timezone.utc)
        block = SimpleNamespace(
            ts_start=start,
            ts_end=start,  # unused; active_hours is the reported metric
            active_hours=hours,
        )
        out.append((block, SimpleNamespace(label="x", score=0.0, families={})))
    return out


def test_gap_report_computes_per_day_delta():
    scored = _scored([(date(2026, 4, 1), 6.0), (date(2026, 4, 1), 2.0),
                      (date(2026, 4, 2), 3.0)])
    logged = {date(2026, 4, 1): 5.0}
    report = gap_report(scored, logged)
    by_day = {dg.day: dg for dg in report}
    assert by_day[date(2026, 4, 1)].reconstructed_hours == 8.0
    assert by_day[date(2026, 4, 1)].logged_hours == 5.0
    assert by_day[date(2026, 4, 1)].gap_hours == 3.0
    assert by_day[date(2026, 4, 2)].reconstructed_hours == 3.0
    assert by_day[date(2026, 4, 2)].logged_hours == 0.0
    assert by_day[date(2026, 4, 2)].gap_hours == 3.0


def test_gap_report_includes_days_only_in_the_logged_record():
    report = gap_report([], {date(2026, 4, 3): 1.0})
    assert report[0].day == date(2026, 4, 3)
    assert report[0].reconstructed_hours == 0.0
    assert report[0].gap_hours == -1.0
