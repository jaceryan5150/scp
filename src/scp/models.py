from __future__ import annotations
from datetime import datetime, timezone

from pydantic import BaseModel
from sqlalchemy import String, Float, DateTime, JSON, UniqueConstraint, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from scp.sources.base import Family


class Base(DeclarativeBase):
    pass


class Signal(Base):
    """The one unified signal shape (spec §5). Append-only substrate."""
    __tablename__ = "signal"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(40), index=True)
    kind: Mapped[str] = mapped_column(String(40))
    family: Mapped[str] = mapped_column(String(24), index=True)
    actor: Mapped[str] = mapped_column(String(80), default="me", server_default="me")
    node: Mapped[str] = mapped_column(String(80))
    ts_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ts_end: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    payload: Mapped[dict] = mapped_column(JSON, default=dict, server_default=text("'{}'"))
    fingerprint: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=text("now()"),
    )


class RawSignal(BaseModel):
    """What a Source yields. ts_* are epoch seconds; converted on the way in."""
    source: str
    kind: str
    family: Family
    node: str
    ts_start: float
    ts_end: float
    actor: str = "me"
    lat: float | None = None
    lng: float | None = None
    payload: dict = {}
    fingerprint: str

    def to_row(self) -> Signal:
        return Signal(
            source=self.source,
            kind=self.kind,
            family=str(self.family),
            actor=self.actor,
            node=self.node,
            ts_start=datetime.fromtimestamp(self.ts_start, tz=timezone.utc),
            ts_end=datetime.fromtimestamp(self.ts_end, tz=timezone.utc),
            lat=self.lat,
            lng=self.lng,
            payload=self.payload,
            fingerprint=self.fingerprint,
        )


class Enrichment(Base):
    """A judgment ABOUT a signal (Phase-2 enrichment). Kept separate from the
    append-only substrate: signals stay raw/unjudged; enrichments layer on top.
    Idempotent on (signal_fingerprint, classifier)."""
    __tablename__ = "enrichment"

    id: Mapped[int] = mapped_column(primary_key=True)
    signal_fingerprint: Mapped[str] = mapped_column(String(200), index=True)
    classifier: Mapped[str] = mapped_column(String(80))
    label: Mapped[str] = mapped_column(String(40))
    confidence: Mapped[float] = mapped_column(Float)
    rationale: Mapped[str] = mapped_column(String(500))
    # Pearl's-ladder rung. Default association (rung-1): never claim causation
    # without an intervention or a defended DAG.
    rung: Mapped[str] = mapped_column(String(24), default="association", server_default="association")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=text("now()"),
    )

    __table_args__ = (
        UniqueConstraint("signal_fingerprint", "classifier", name="uq_enrichment_signal_classifier"),
    )
