from datetime import datetime, timezone, timedelta
from types import SimpleNamespace

from scp.reconstruct import reconstruct, WorkBlock


def _sig(minute: int, dur_min: int = 1, family="same-host", kind="commit"):
    base = datetime(2026, 4, 1, 10, 0, tzinfo=timezone.utc)
    start = base + timedelta(minutes=minute)
    return SimpleNamespace(
        ts_start=start, ts_end=start + timedelta(minutes=dur_min),
        family=family, source="git", kind=kind,
    )


def test_adjacent_signals_form_one_block():
    sigs = [_sig(0), _sig(10), _sig(20)]  # within 30-min gap
    blocks = reconstruct(sigs, merge_gap_minutes=30)
    assert len(blocks) == 1
    assert len(blocks[0].signals) == 3


def test_gap_splits_into_two_blocks():
    sigs = [_sig(0), _sig(10), _sig(120)]  # 110-min gap before the last
    blocks = reconstruct(sigs, merge_gap_minutes=30)
    assert len(blocks) == 2
    assert len(blocks[0].signals) == 2
    assert len(blocks[1].signals) == 1


def test_block_span_and_duration():
    sigs = [_sig(0, dur_min=5), _sig(10, dur_min=5)]
    block = reconstruct(sigs, merge_gap_minutes=30)[0]
    assert block.ts_start == sigs[0].ts_start
    assert block.ts_end == sigs[1].ts_end
    assert round(block.duration_hours, 4) == round(15 / 60, 4)  # 10:00 → 10:15


def test_empty_input_returns_no_blocks():
    assert reconstruct([], merge_gap_minutes=30) == []


def test_active_hours_counts_only_afk_active_spans():
    # a 30-min AFK 'active' span + a 120-min window_focus span in one block
    sigs = [_sig(0, dur_min=30, kind="active"), _sig(5, dur_min=120, kind="window_focus")]
    block = reconstruct(sigs, merge_gap_minutes=60)[0]
    assert round(block.active_hours, 4) == 0.5          # only the 'active' span counts
    assert block.duration_hours > block.active_hours      # span still larger
