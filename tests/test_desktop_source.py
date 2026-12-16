from scp.sources.aw import DesktopSource
from scp.sources.base import Family


class FakeAwClient:
    def __init__(self, buckets, events):
        self._buckets, self._events = buckets, events
    def list_buckets(self):
        return self._buckets
    def events(self, bucket, start, end):
        return self._events.get(bucket, [])


def test_desktop_emits_active_and_window_signals():
    client = FakeAwClient(
        buckets=["aw-watcher-afk_JRYAN", "aw-watcher-window_JRYAN"],
        events={
            "aw-watcher-afk_JRYAN": [
                {"id": 1, "timestamp": "2026-04-01T15:00:00+00:00",
                 "duration": 300.0, "data": {"status": "not-afk"}},
                {"id": 2, "timestamp": "2026-04-01T15:05:00+00:00",
                 "duration": 60.0, "data": {"status": "afk"}},  # excluded
            ],
            "aw-watcher-window_JRYAN": [
                {"id": 9, "timestamp": "2026-04-01T15:00:00+00:00",
                 "duration": 120.0, "data": {"app": "WindowsTerminal.exe",
                                             "title": "scp — fish"}},
            ],
        },
    )
    src = DesktopSource(client, start="2026-04-01T00:00:00+00:00",
                        end="2026-04-02T00:00:00+00:00", node="JRYAN")
    sigs = list(src.fetch())
    kinds = sorted(s.kind for s in sigs)
    assert kinds == ["active", "window_focus"]          # afk event excluded
    assert all(s.family == Family.SAME_HOST for s in sigs)
    win = next(s for s in sigs if s.kind == "window_focus")
    assert win.source == "desktop-window"
    assert win.payload["app"] == "WindowsTerminal.exe"
    assert win.fingerprint == "win:aw-watcher-window_JRYAN:9"
    active = next(s for s in sigs if s.kind == "active")
    assert active.fingerprint == "afk:aw-watcher-afk_JRYAN:1"
    assert active.ts_end - active.ts_start == 300.0       # epoch seconds
