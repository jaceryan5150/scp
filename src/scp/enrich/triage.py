from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from scp.enrich.classifier import Classification, Classifier
from scp.models import Enrichment, Signal


@dataclass
class TriageSummary:
    total: int
    by_label: dict[str, int] = field(default_factory=dict)
    real_findings: list[tuple[str, dict, Classification]] = field(default_factory=list)


async def store_enrichment(
    session: AsyncSession,
    signal_fingerprint: str,
    classifier: str,
    c: Classification,
    rung: str = "association",
) -> bool:
    """Idempotent on (signal_fingerprint, classifier). Returns True if newly stored."""
    stmt = (
        insert(Enrichment)
        .values(
            signal_fingerprint=signal_fingerprint, classifier=classifier,
            label=c.label, confidence=c.confidence, rationale=c.rationale, rung=rung,
        )
        .on_conflict_do_nothing(index_elements=["signal_fingerprint", "classifier"])
        .returning(Enrichment.id)
    )
    res = await session.execute(stmt)
    await session.commit()
    return res.first() is not None


async def run_triage(
    session: AsyncSession, classifier: Classifier, kind: str = "secret-finding"
) -> TriageSummary:
    """Classify every signal of `kind` not yet triaged by this classifier.

    Outputs are rung-1 (association): an independent judgment about a signal,
    never a causal claim. Each enrichment links back to its signal fingerprint.
    """
    already = select(Enrichment.signal_fingerprint).where(Enrichment.classifier == classifier.name)
    q = select(Signal).where(Signal.kind == kind, Signal.fingerprint.notin_(already))
    signals = (await session.execute(q)).scalars().all()

    summary = TriageSummary(total=0)
    for sig in signals:
        c = classifier.classify(sig.payload or {})
        if await store_enrichment(session, sig.fingerprint, classifier.name, c):
            summary.total += 1
            summary.by_label[c.label] = summary.by_label.get(c.label, 0) + 1
            if c.label == "real-exposure":
                summary.real_findings.append((sig.fingerprint, sig.payload or {}, c))
    return summary
