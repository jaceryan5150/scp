from __future__ import annotations
from dataclasses import dataclass

from scp.sources.base import Family

# Production signals (you MADE something) are hard to fake; presence is not.
PRODUCTION_KINDS = {"commit", "message_sent", "file_saved", "checkin"}
PRODUCTION_STRENGTH = 0.8
PRESENCE_STRENGTH = 0.4

# Only these families satisfy the physical-independence floor (spec invariant #4).
INDEPENDENT_FAMILIES = {Family.SERVER_SIDE.value, Family.FIELDNODE_PHYSICAL.value}
UNDENIABLE_THRESHOLD = 0.7


@dataclass
class ConvergenceResult:
    score: float           # 0..1 undeniability
    label: str             # "single-camera" | "corroborated" | "undeniable"
    families: dict         # family -> strength (the evidence bundle)


def score_block(block) -> ConvergenceResult:
    """Undeniability via noisy-OR over all evidence families.

    score = 1 - PRODUCT over families of (1 - strength_of_family).
    Independence is the LABEL gate, not the score formula: 'undeniable' requires
    >=1 physically-independent family AND score >= threshold; same-host signals
    alone cap at 'single-camera' regardless of score."""
    families: dict[str, float] = {}
    for sig in block.signals:
        strength = PRODUCTION_STRENGTH if sig.kind in PRODUCTION_KINDS else PRESENCE_STRENGTH
        families[sig.family] = max(families.get(sig.family, 0.0), strength)

    product = 1.0
    for strength in families.values():
        product *= (1.0 - strength)
    score = round(1.0 - product, 4)

    has_independent = any(f in INDEPENDENT_FAMILIES for f in families)
    if not has_independent:
        label = "single-camera"
    elif score >= UNDENIABLE_THRESHOLD:
        label = "undeniable"
    else:
        label = "corroborated"
    return ConvergenceResult(score=score, label=label, families=families)
