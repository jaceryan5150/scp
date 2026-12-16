# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [SemVer](https://semver.org/) (pre-1.0; `version` in `pyproject.toml` is the single source of truth).

## [Unreleased]

## [0.2.1] — 2026-05-27

### Changed

- Gap report and evidence now use AFK-attested **active hours** (sum of not-afk spans) instead of raw block span, which over-counted window-foreground-while-AFK time. Block `duration_hours` (span) is retained for display.

## [0.2.0] — 2026-05-26

### Added

- Reconstruction (gap-clustering) of signals into work-blocks.
- Convergence scoring: noisy-OR undeniability with a physical-independence floor (same-host signals alone never read "undeniable").
- Desktop (AFK + window), browser, and calendar (.ics) sources; calendar is the first server-side independent family.
- Outputs: per-day gap report (`scp gap`) and per-block evidence bundles (`scp evidence`).
- CLI: `blocks`, `gap`, `evidence`, `ingest-desktop`, `ingest-browser`, `ingest-calendar`.

## [0.1.0] — 2026-05-26

### Added

- **Unified signal substrate** — one `signal` table shape for every sensor (`source`, `kind`, independence `family`, `node`, `ts_start`/`ts_end` interval, optional `lat`/`lng`, raw `payload` JSONB, `fingerprint`). No ConnectWise/CRM coupling in the core. (Alembic `0001`.)
- **`Source` protocol + `Family` enum** (`same-host` / `server-side` / `fieldnode-physical`) — the independence taxonomy the convergence scorer will use.
- **Git source** — yields one raw, unjudged `RawSignal` per commit (author + since filter; `--no-merges`); `fingerprint = git:{sha}`.
- **Idempotent ingest** — `ON CONFLICT(fingerprint) DO NOTHING`; re-ingesting is a no-op; dedupes the same commit across multiple checkouts.
- **CLI** — `scp ingest-git <paths>` and `scp count`.
- **Server-side defaults** on `actor`, `payload`, `ingested_at` so non-ORM writers stay safe (Alembic `0002`).

### Notes

- Foundation milestone. Dogfood: 1,617 signals reconstructed from `~/projects` (Mar 23 → present), idempotent on re-run. 7 tests green against a sandbox Postgres.
- Deferred to later milestones: reconstruction, convergence scoring, desktop/browser/calendar sources, gap report, evidence bundles, FieldNode hardware.
