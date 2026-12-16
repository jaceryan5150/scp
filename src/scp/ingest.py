from __future__ import annotations
from datetime import datetime, timezone
from typing import Iterable

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from scp.models import RawSignal, Signal


async def ingest(session: AsyncSession, raws: Iterable[RawSignal]) -> int:
    """Upsert raw signals. ON CONFLICT(fingerprint) DO NOTHING → idempotent.

    Returns the number of NEW rows inserted (re-ingesting is a no-op)."""
    rows = [r.to_row() for r in raws]
    if not rows:
        return 0
    now = datetime.now(timezone.utc)
    inserted = 0
    for row in rows:
        stmt = (
            insert(Signal)
            .values(
                source=row.source, kind=row.kind, family=row.family,
                actor=row.actor, node=row.node, ts_start=row.ts_start,
                ts_end=row.ts_end, lat=row.lat, lng=row.lng,
                payload=row.payload, fingerprint=row.fingerprint,
                ingested_at=now,
            )
            .on_conflict_do_nothing(index_elements=["fingerprint"])
            .returning(Signal.id)
        )
        result = await session.execute(stmt)
        if result.first() is not None:
            inserted += 1
    await session.commit()
    return inserted
