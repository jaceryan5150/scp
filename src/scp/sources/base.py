from __future__ import annotations
from enum import StrEnum
from typing import TYPE_CHECKING, Iterable, Protocol

if TYPE_CHECKING:
    from scp.models import RawSignal


class Family(StrEnum):
    """Independence families (spec §6). Same-host signals never reach 'undeniable'."""
    SAME_HOST = "same-host"
    SERVER_SIDE = "server-side"
    FIELDNODE_PHYSICAL = "fieldnode-physical"


class Source(Protocol):
    """A sensor. Yields raw, unjudged signals. Never filters or scores."""
    name: str

    def fetch(self) -> Iterable[RawSignal]:
        ...
