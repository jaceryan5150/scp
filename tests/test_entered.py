from datetime import date
from scp.entered import load_logged_csv


def test_load_logged_csv_sums_hours_per_day(tmp_path):
    csv_path = tmp_path / "logged.csv"
    csv_path.write_text(
        "date,hours\n"
        "2026-04-01,2.5\n"
        "2026-04-01,1.0\n"   # same day → summed
        "2026-04-02,4.0\n"
    )
    logged = load_logged_csv(str(csv_path))
    assert logged[date(2026, 4, 1)] == 3.5
    assert logged[date(2026, 4, 2)] == 4.0
