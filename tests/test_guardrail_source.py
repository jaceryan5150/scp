from __future__ import annotations

import json
from datetime import datetime, timezone

from scp.sources.base import Family
from scp.sources.guardrail_source import GuardrailSource


def _write(path, obj):
    path.write_text(json.dumps(obj))


def test_secret_findings_become_server_side_signals_at_commit_time(tmp_path):
    _write(
        tmp_path / "2026-06-25-scan.json",
        {
            "scannedAt": "2026-06-25T16:00:00Z",
            "repo": "ExampleOrg/example-service",
            "range": "baseline",
            "allFindings": [],
            "newFindings": [
                {
                    "ruleId": "railway-postgres-url",
                    "description": "Railway Postgres connection string",
                    "file": ".claude/settings.local.json",
                    "startLine": 249,
                    "commit": "a3b9dfb2",
                    "author": "devuser",
                    "email": "admin@example.com",
                    "date": "2026-06-02T10:12:22Z",
                    "fingerprint": "a3b9dfb2:.claude/settings.local.json:railway-postgres-url:249",
                    "redactedMatch": "postgresql://postgres:Sup***@shinkansen.proxy.rlwy.net:41717/railway",
                }
            ],
        },
    )

    sigs = list(GuardrailSource(str(tmp_path)).fetch())

    assert len(sigs) == 1
    s = sigs[0]
    assert s.source == "guardrail"
    assert s.kind == "secret-finding"
    assert s.family == Family.SERVER_SIDE  # independent of the dev's machine
    assert s.payload["commit"] == "a3b9dfb2"
    assert s.fingerprint.startswith("guardrail:secret:")
    # timestamped at the COMMIT date (so it clusters with that commit), not scan time
    assert datetime.fromtimestamp(s.ts_start, tz=timezone.utc).date().isoformat() == "2026-06-02"


def test_registry_audit_drift_becomes_server_side_signals(tmp_path):
    _write(
        tmp_path / "registry-audit.json",
        {
            "ok": False,
            "total": 34,
            "scannedAt": "2026-06-25T16:00:00Z",
            "portCollisions": {"3018": ["workflows", "intent-crawler"]},
            "missingFromRegistry": [],
            "danglingEntries": [],
            "needsGrounding": ["network-topology"],
        },
    )

    sigs = list(GuardrailSource(str(tmp_path)).fetch())
    kinds = {s.kind for s in sigs}

    assert kinds == {"registry-drift"}
    assert all(s.family == Family.SERVER_SIDE for s in sigs)
    assert any("3018" in s.fingerprint for s in sigs)
    assert any("network-topology" in s.fingerprint for s in sigs)


def test_fingerprints_are_stable_for_idempotent_reingest(tmp_path):
    report = {
        "scannedAt": "2026-06-25T16:00:00Z",
        "repo": "r",
        "range": "baseline",
        "newFindings": [
            {
                "ruleId": "railway-postgres-url",
                "file": "f",
                "startLine": 1,
                "commit": "c",
                "date": "2026-06-02T00:00:00Z",
                "fingerprint": "fp-1",
                "redactedMatch": "x",
            }
        ],
    }
    _write(tmp_path / "a.json", report)
    fp1 = [s.fingerprint for s in GuardrailSource(str(tmp_path)).fetch()]
    fp2 = [s.fingerprint for s in GuardrailSource(str(tmp_path)).fetch()]
    assert fp1 == fp2 == ["guardrail:secret:fp-1"]
