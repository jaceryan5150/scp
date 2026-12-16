from __future__ import annotations
import socket
import subprocess
from pathlib import Path
from typing import Iterable

from scp.models import RawSignal
from scp.sources.base import Family

_FMT = "%H%x09%at%x09%an%x09%s"  # sha, author-epoch, author-name, subject


class GitSource:
    """Yields one RawSignal per commit. Raw and unjudged — no churn/value logic."""
    name = "git"

    def __init__(self, paths: list[str], authors: set[str] | None = None,
                 since: str = "2026-03-23", node: str | None = None):
        self.paths = paths
        self.authors = authors
        self.since = since
        self.node = node or socket.gethostname()

    def _repos(self) -> Iterable[Path]:
        for p in self.paths:
            for git_dir in Path(p).rglob(".git"):
                if git_dir.is_dir():
                    yield git_dir.parent

    def fetch(self) -> Iterable[RawSignal]:
        for repo in self._repos():
            # --no-merges: merge commits carry no authoring work, so they are
            # not work-traces. This is the only filter the raw source applies.
            out = subprocess.run(
                ["git", "-C", str(repo), "log", f"--since={self.since}",
                 "--no-merges", f"--pretty=format:{_FMT}"],
                capture_output=True, text=True,
            )
            if out.returncode != 0:
                continue
            for line in out.stdout.splitlines():
                if not line.strip():
                    continue
                sha, epoch, author, subject = line.split("\t", 3)
                if self.authors is not None and author not in self.authors:
                    continue
                ts = float(epoch)
                yield RawSignal(
                    source="git", kind="commit", family=Family.SAME_HOST,
                    node=self.node, ts_start=ts, ts_end=ts,
                    payload={"sha": sha, "repo": repo.name,
                             "author": author, "subject": subject},
                    fingerprint=f"git:{sha}",
                )
