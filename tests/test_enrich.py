from __future__ import annotations

import pytest
from sqlalchemy import func, select

from scp.enrich.classifier import (
    Classification,
    OllamaClassifier,
    StubClassifier,
    build_prompt,
    heuristic_label,
    parse_response,
)
from scp.enrich.triage import run_triage, store_enrichment
from scp.ingest import ingest
from scp.models import Enrichment, RawSignal
from scp.sources.base import Family

RAILWAY = {
    "file": ".claude/settings.local.json",
    "ruleId": "railway-postgres-url",
    "redactedMatch": "postgresql://postgres:Sup***@shinkansen.proxy.rlwy.net:41717/railway",
    "commit": "a3b9dfb2",
}
ENV_EXAMPLE = {
    "file": "services/auth/.env.example",
    "ruleId": "postgres-url-inline-password",
    "redactedMatch": "postgresql://pulse:pul***@localhost:5436/pulse",
    "commit": "5bf84035",
}


# ---- pure: prompt + parsing ----

def test_build_prompt_includes_finding_context_and_the_two_labels():
    p = build_prompt(RAILWAY)
    assert "settings.local.json" in p
    assert "railway-postgres-url" in p
    assert "real-exposure" in p and "example-placeholder" in p


def test_parse_response_valid_json():
    c = parse_response('{"label":"real-exposure","confidence":0.9,"rationale":"live railway creds"}')
    assert c.label == "real-exposure"
    assert c.confidence == 0.9
    assert "railway" in c.rationale


def test_parse_response_extracts_json_embedded_in_prose():
    c = parse_response('Sure!\n{"label":"example-placeholder","confidence":0.8,"rationale":"env example"}\nDone')
    assert c.label == "example-placeholder"


def test_parse_response_clamps_confidence():
    assert parse_response('{"label":"real-exposure","confidence":5,"rationale":"x"}').confidence == 1.0


def test_parse_response_rejects_unknown_label():
    with pytest.raises(ValueError):
        parse_response('{"label":"maybe","confidence":0.5,"rationale":"x"}')


def test_parse_response_rejects_non_json():
    with pytest.raises(ValueError):
        parse_response("no json here at all")


# ---- heuristic + stub ----

def test_heuristic_flags_env_example_as_placeholder():
    assert heuristic_label(ENV_EXAMPLE).label == "example-placeholder"


def test_heuristic_flags_railway_settings_as_real():
    assert heuristic_label(RAILWAY).label == "real-exposure"


def test_stub_classifier_matches_heuristic():
    s = StubClassifier()
    assert s.classify(ENV_EXAMPLE).label == "example-placeholder"
    assert s.classify(RAILWAY).label == "real-exposure"


# ---- OllamaClassifier with injected transport (no live model needed) ----

def test_ollama_parses_good_transport():
    oc = OllamaClassifier(model="m", transport=lambda p: '{"label":"real-exposure","confidence":0.95,"rationale":"r"}')
    assert oc.classify(RAILWAY).label == "real-exposure"


def test_ollama_falls_back_to_heuristic_on_garbage_without_crashing():
    oc = OllamaClassifier(model="m", transport=lambda p: "the model rambled with no json")
    c = oc.classify(ENV_EXAMPLE)
    assert c.label == "example-placeholder"  # heuristic fallback
    assert c.confidence <= 0.6  # fallback is low-confidence


# ---- DB-backed (needs SCP_TEST_DATABASE_URL) ----

def _finding_raw(fp: str, payload: dict) -> RawSignal:
    return RawSignal(
        source="guardrail", kind="secret-finding", family=Family.SERVER_SIDE,
        node="pulse-guardrails", ts_start=1.0, ts_end=1.0,
        payload=payload, fingerprint=fp,
    )


@pytest.mark.asyncio
async def test_store_enrichment_is_idempotent(session):
    c = Classification(label="real-exposure", confidence=0.9, rationale="r")
    await store_enrichment(session, "fp1", "stub", c)
    await store_enrichment(session, "fp1", "stub", c)
    n = (await session.execute(
        select(func.count()).select_from(Enrichment).where(Enrichment.signal_fingerprint == "fp1")
    )).scalar_one()
    assert n == 1


@pytest.mark.asyncio
async def test_run_triage_classifies_only_secret_findings_and_summarizes(session):
    await ingest(session, [
        _finding_raw("guardrail:secret:railway", RAILWAY),
        _finding_raw("guardrail:secret:envexample", ENV_EXAMPLE),
    ])
    # a git commit signal that must NOT be triaged
    await ingest(session, [RawSignal(
        source="git", kind="commit", family=Family.SAME_HOST, node="n",
        ts_start=1.0, ts_end=1.0, payload={"sha": "abc"}, fingerprint="git:abc",
    )])

    summary = await run_triage(session, StubClassifier())

    assert summary.total == 2  # only the two secret-findings
    assert summary.by_label["real-exposure"] == 1
    assert summary.by_label["example-placeholder"] == 1

    rows = (await session.execute(select(Enrichment))).scalars().all()
    assert {r.signal_fingerprint for r in rows} == {"guardrail:secret:railway", "guardrail:secret:envexample"}
    assert all(r.rung == "association" for r in rows)


@pytest.mark.asyncio
async def test_run_triage_is_idempotent_skips_already_triaged(session):
    await ingest(session, [_finding_raw("guardrail:secret:railway", RAILWAY)])
    first = await run_triage(session, StubClassifier())
    second = await run_triage(session, StubClassifier())
    assert first.total == 1
    assert second.total == 0  # nothing new to triage
