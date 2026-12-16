from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Iterable

from scp.models import RawSignal
from scp.sources.base import Family


def _epoch(iso: str) -> float:
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()


class GuardrailSource:
    """Ingests pulse-guardrails reports (G4 secret findings + registry drift) as
    SERVER_SIDE signals.

    This is a different independence family from git: the commit is the
    developer's own claim (same-host); the guardrail finding is an independent
    analysis run on a separate surface. Secret findings are timestamped at the
    offending COMMIT's date so they cluster with that commit during
    reconstruction — git + guardrail then corroborate as two families.
    """

    name = "guardrail"

    def __init__(self, report_dir: str, node: str = "pulse-guardrails"):
        self.report_dir = report_dir
        self.node = node

    def fetch(self) -> Iterable[RawSignal]:
        for path in sorted(Path(self.report_dir).glob("*.json")):
            data = json.loads(path.read_text())
            if not isinstance(data, dict):
                continue
            default_ts = path.stat().st_mtime
            if "newFindings" in data or "allFindings" in data:
                yield from self._secret_findings(data, default_ts)
            elif "portCollisions" in data:
                yield from self._registry_drift(data, default_ts)

    def _secret_findings(self, report: dict, default_ts: float) -> Iterable[RawSignal]:
        findings = report.get("newFindings") or report.get("allFindings") or []
        for f in findings:
            ts = _epoch(f["date"]) if f.get("date") else default_ts
            yield RawSignal(
                source="guardrail", kind="secret-finding", family=Family.SERVER_SIDE,
                node=self.node, ts_start=ts, ts_end=ts,
                payload={"ruleId": f.get("ruleId"), "file": f.get("file"),
                         "commit": f.get("commit"), "redactedMatch": f.get("redactedMatch")},
                fingerprint=f"guardrail:secret:{f['fingerprint']}",
            )

    def _registry_drift(self, audit: dict, default_ts: float) -> Iterable[RawSignal]:
        ts = _epoch(audit["scannedAt"]) if audit.get("scannedAt") else default_ts

        def drift(kind_key: str, key: str, payload: dict) -> RawSignal:
            return RawSignal(
                source="guardrail", kind="registry-drift", family=Family.SERVER_SIDE,
                node=self.node, ts_start=ts, ts_end=ts,
                payload={"type": kind_key, **payload},
                fingerprint=f"guardrail:drift:{kind_key}:{key}",
            )

        for port, ids in (audit.get("portCollisions") or {}).items():
            yield drift("port-collision", str(port), {"port": port, "ids": ids})
        for svc in audit.get("missingFromRegistry") or []:
            yield drift("missing", svc, {"service": svc})
        for svc in audit.get("danglingEntries") or []:
            yield drift("dangling", svc, {"service": svc})
        for svc in audit.get("needsGrounding") or []:
            yield drift("needs-grounding", svc, {"service": svc})
