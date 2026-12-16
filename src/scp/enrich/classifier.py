from __future__ import annotations

import json
from typing import Callable, Protocol

from pydantic import BaseModel

VALID_LABELS = {"real-exposure", "example-placeholder"}


class Classification(BaseModel):
    label: str
    confidence: float
    rationale: str


def build_prompt(finding: dict) -> str:
    """Prompt for a local model to judge a secret-scanner finding."""
    return (
        "You are a security triage assistant. Classify a secret-scanner finding as "
        "EXACTLY one of:\n"
        "  real-exposure       — a live/production credential that genuinely leaked\n"
        "  example-placeholder — a template/dummy value (e.g. in a .env.example file)\n\n"
        f"file: {finding.get('file')}\n"
        f"rule: {finding.get('ruleId')}\n"
        f"commit: {finding.get('commit')}\n"
        f"redacted match: {finding.get('redactedMatch')}\n\n"
        "Heuristics: .env.example / sample / template files hold placeholder creds. "
        "A real production host (e.g. *.rlwy.net) or a personal settings.local.json with a "
        "live connection string is a real-exposure.\n\n"
        'Respond with ONLY JSON: {"label": "...", "confidence": 0.0-1.0, "rationale": "<one line>"}'
    )


def parse_response(text: str) -> Classification:
    """Extract + validate a Classification from model output (tolerates prose)."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("no JSON object in response")
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError as e:
        raise ValueError(f"malformed JSON: {e}") from e
    label = data.get("label")
    if label not in VALID_LABELS:
        raise ValueError(f"invalid label: {label!r}")
    confidence = max(0.0, min(1.0, float(data.get("confidence", 0.5))))
    rationale = str(data.get("rationale", ""))[:480]
    return Classification(label=label, confidence=confidence, rationale=rationale)


def heuristic_label(finding: dict) -> Classification:
    """Deterministic fallback / stub. Errs toward real-exposure when unsure."""
    f = (finding.get("file") or "").lower()
    match = (finding.get("redactedMatch") or "").lower()
    rule = (finding.get("ruleId") or "").lower()
    if ".env.example" in f or f.endswith(".example") or "sample" in f or "template" in f:
        return Classification(label="example-placeholder", confidence=0.6,
                              rationale="example/template file — placeholder creds")
    if "rlwy.net" in match or "settings.local.json" in f or "railway" in rule:
        return Classification(label="real-exposure", confidence=0.6,
                              rationale="live production connection string")
    return Classification(label="real-exposure", confidence=0.5,
                          rationale="unclassified — defaulting to caution")


class Classifier(Protocol):
    name: str

    def classify(self, finding: dict) -> Classification: ...


class StubClassifier:
    """Deterministic, no model dependency. For tests + as an offline fallback."""
    name = "stub"

    def classify(self, finding: dict) -> Classification:
        return heuristic_label(finding)


class OllamaClassifier:
    """Local LLM via Ollama. No egress — a colleague's data stays on-box."""

    def __init__(self, model: str = "qwen2.5:3b", base_url: str = "http://localhost:11434",
                 transport: Callable[[str], str] | None = None):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.name = f"ollama:{model}"
        self._transport = transport or self._http_transport

    def _http_transport(self, prompt: str) -> str:
        import httpx

        r = httpx.post(
            f"{self.base_url}/api/generate",
            json={"model": self.model, "prompt": prompt, "stream": False, "format": "json"},
            timeout=120,
        )
        r.raise_for_status()
        return r.json().get("response", "")

    def classify(self, finding: dict) -> Classification:
        try:
            return parse_response(self._transport(build_prompt(finding)))
        except Exception:
            # Never crash a batch on one bad response: fall back to the heuristic,
            # capped low so a fallback is never mistaken for a model judgment.
            fb = heuristic_label(finding)
            return Classification(label=fb.label, confidence=min(fb.confidence, 0.5),
                                  rationale=f"[fallback] {fb.rationale}")
