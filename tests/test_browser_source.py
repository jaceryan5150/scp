from scp.sources.aw import BrowserSource
from scp.sources.base import Family


class FakeAwClient:
    def __init__(self, buckets, events):
        self._buckets, self._events = buckets, events
    def list_buckets(self):
        return self._buckets
    def events(self, bucket, start, end):
        return self._events.get(bucket, [])


def test_browser_emits_page_view_signals_with_domain():
    client = FakeAwClient(
        buckets=["aw-watcher-web-chrome_JRYAN"],
        events={"aw-watcher-web-chrome_JRYAN": [
            {"id": 7, "timestamp": "2026-04-01T15:00:00+00:00", "duration": 90.0,
             "data": {"url": "https://github.com/example/scp", "title": "scp"}},
        ]},
    )
    src = BrowserSource(client, start="2026-04-01T00:00:00+00:00",
                        end="2026-04-02T00:00:00+00:00", node="JRYAN")
    sigs = list(src.fetch())
    assert len(sigs) == 1
    s = sigs[0]
    assert s.source == "browser"
    assert s.kind == "page_view"
    assert s.family == Family.SAME_HOST
    assert s.payload["domain"] == "github.com"
    assert s.fingerprint == "web:aw-watcher-web-chrome_JRYAN:7"
