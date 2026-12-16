# SCP — Stigmergic Capture Platform

A self-first, sensor-agnostic engine that captures passive work-traces — digital today, physical by design — as
raw, **unjudged signals**, then scores their **independent convergence** into work-blocks. The output
is an auditable evidence bundle: a block, the independent signal families that corroborate it, and a
score — never a silent assertion.

## Why

Most activity trackers decide what matters up front and throw the rest away. SCP inverts that: capture
broadly and neutrally, then let independent corroboration — not a single source's say-so — earn a
signal its weight. A block backed by one noisy source stays low-confidence; a block three independent
families agree on is trustworthy. The score reports its own evidence.

## How it works

```
sources → signals (unjudged) → gap-clustering → work-blocks → independent-convergence scoring → evidence bundles
```

- **Sources / adapters** — one interface; software sources run in-process (git, calendar, desktop,
  browser). A physical-sensor adapter that posts to an HTTP ingest endpoint is designed, not yet
  built — the interface is sensor-agnostic by construction. Includes a *guardrail source* that turns
  security/registry findings into server-side signals.
- **Signals** — timestamped, family-tagged, deduplicated (partial-unique index); no client/ticket
  centrality in the core.
- **Scoring** — independent-family convergence; same-host corroboration is capped so one machine can't
  manufacture confidence.
- **Evidence bundles** — the block + its corroboration + score, exportable and self-verifying.
- **Export plugins** — propose entries → human confirms → push. A CSV exporter ships; ConnectWise /
  Harvest / Toggl are planned plugins. Any one exporter is a plugin, not the spine.

## Stack

Python 3.12 · SQLAlchemy (async) · Typer (CLI) · PostgreSQL 16 (+ pgvector available).

## Tests

```
pip install -e . && pip install pytest
pytest                    # unit suite
```

Database-integration tests require a Postgres test database:

```
export SCP_TEST_DATABASE_URL=postgresql://localhost/scp_test
pytest
```

## License

MIT — see `LICENSE`.
