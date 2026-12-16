from __future__ import annotations
import httpx
import socket
from datetime import datetime, timezone
from typing import Iterable
from urllib.parse import urlparse

from scp.models import RawSignal
from scp.sources.base import Family


class AwClient:
    """Minimal ActivityWatch REST client. Sends a Host header because AW
    validates it (needed when reaching the Windows host from WSL)."""

    def __init__(self, base_url: str, host_header: str = "localhost:5600",
                 timeout: float = 30.0):
        self._base = base_url.rstrip("/")
        self._headers = {"Host": host_header}
        self._timeout = timeout

    def list_buckets(self) -> list[str]:
        with httpx.Client(headers=self._headers, timeout=self._timeout) as c:
            r = c.get(f"{self._base}/api/0/buckets/")
            r.raise_for_status()
            return list(r.json().keys())

    def events(self, bucket: str, start: str, end: str) -> list[dict]:
        params = {"start": start, "end": end, "limit": -1}
        with httpx.Client(headers=self._headers, timeout=self._timeout) as c:
            r = c.get(f"{self._base}/api/0/buckets/{bucket}/events", params=params)
            r.raise_for_status()
            return r.json()


def _epoch(iso: str) -> float:
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if dt.tzinfo is None:  # defensive: treat a naive AW timestamp as UTC, not local
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


class DesktopSource:
    """ActivityWatch AFK (active spans) + window focus → same-host signals."""
    name = "desktop"

    def __init__(self, client: AwClient, start: str, end: str, node: str | None = None):
        self.client = client
        self.start = start
        self.end = end
        self.node = node or socket.gethostname()

    def _buckets(self, prefix: str) -> list[str]:
        return [b for b in self.client.list_buckets() if b.startswith(prefix)]

    def fetch(self) -> Iterable[RawSignal]:
        for bucket in self._buckets("aw-watcher-afk"):
            for e in self.client.events(bucket, self.start, self.end):
                if e.get("data", {}).get("status") != "not-afk":
                    continue
                ts = _epoch(e["timestamp"])
                yield RawSignal(
                    source="afk", kind="active", family=Family.SAME_HOST,
                    node=self.node, ts_start=ts, ts_end=ts + e.get("duration", 0.0),
                    payload={}, fingerprint=f"afk:{bucket}:{e['id']}",
                )
        for bucket in self._buckets("aw-watcher-window"):
            for e in self.client.events(bucket, self.start, self.end):
                d = e.get("data", {})
                ts = _epoch(e["timestamp"])
                yield RawSignal(
                    source="desktop-window", kind="window_focus",
                    family=Family.SAME_HOST, node=self.node,
                    ts_start=ts, ts_end=ts + e.get("duration", 0.0),
                    payload={"app": d.get("app"), "title": d.get("title")},
                    fingerprint=f"win:{bucket}:{e['id']}",
                )


class BrowserSource:
    """ActivityWatch web bucket → same-host page_view signals."""
    name = "browser"

    def __init__(self, client: AwClient, start: str, end: str, node: str | None = None):
        self.client = client
        self.start = start
        self.end = end
        self.node = node or socket.gethostname()

    def _buckets(self, prefix: str) -> list[str]:
        return [b for b in self.client.list_buckets() if b.startswith(prefix)]

    def fetch(self) -> Iterable[RawSignal]:
        for bucket in self._buckets("aw-watcher-web"):
            for e in self.client.events(bucket, self.start, self.end):
                d = e.get("data", {})
                url = d.get("url", "")
                domain = urlparse(url).netloc.replace("www.", "") if url else ""
                ts = _epoch(e["timestamp"])
                yield RawSignal(
                    source="browser", kind="page_view", family=Family.SAME_HOST,
                    node=self.node, ts_start=ts, ts_end=ts + e.get("duration", 0.0),
                    payload={"url": url, "title": d.get("title"), "domain": domain},
                    fingerprint=f"web:{bucket}:{e['id']}",
                )
