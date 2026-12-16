from __future__ import annotations
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from scp.convergence import ConvergenceResult, score_block
from scp.models import Signal
from scp.reconstruct import WorkBlock, reconstruct


async def reconstruct_scored(
    session: AsyncSession, merge_gap_minutes: int = 30
) -> list[tuple[WorkBlock, ConvergenceResult]]:
    """Pull all signals, cluster into blocks, score each block's convergence."""
    rows = (
        await session.execute(select(Signal).order_by(Signal.ts_start))
    ).scalars().all()
    blocks = reconstruct(rows, merge_gap_minutes=merge_gap_minutes)
    return [(b, score_block(b)) for b in blocks]
