from __future__ import annotations
import asyncio

import typer
from sqlalchemy import func, select

from scp.db import make_engine, make_sessionmaker
from scp.entered import load_logged_csv
from scp.evidence import write_evidence_csv
from scp.ingest import ingest
from scp.models import Signal
from scp.pipeline import reconstruct_scored
from scp.report import gap_report
from scp.sources.git_source import GitSource
from scp.sources.aw import AwClient, BrowserSource, DesktopSource
from scp.sources.calendar_source import CalendarSource
from scp.sources.guardrail_source import GuardrailSource
from scp.enrich.classifier import OllamaClassifier
from scp.enrich.triage import run_triage

app = typer.Typer(help="SCP — stigmergic capture platform")


async def _ingest_git_async(url, paths, authors, since) -> int:
    engine = make_engine(url)
    Session = make_sessionmaker(engine)
    src = GitSource(paths=paths, authors=authors, since=since)
    async with Session() as s:
        n = await ingest(s, src.fetch())
    await engine.dispose()
    return n


async def _ingest_source_async(url, source) -> int:
    engine = make_engine(url)
    Session = make_sessionmaker(engine)
    async with Session() as s:
        n = await ingest(s, source.fetch())
    await engine.dispose()
    return n


async def _ingest_calendar_async(url, ics_path) -> int:
    return await _ingest_source_async(url, CalendarSource(ics_path))


async def _blocks_async(url, merge_gap_minutes: int = 30):
    engine = make_engine(url)
    Session = make_sessionmaker(engine)
    async with Session() as s:
        scored = await reconstruct_scored(s, merge_gap_minutes=merge_gap_minutes)
    await engine.dispose()
    return scored


async def _gap_async(url, logged_by_day, merge_gap_minutes: int = 30):
    scored = await _blocks_async(url, merge_gap_minutes)
    return gap_report(scored, logged_by_day)


async def _evidence_async(url, out_path, merge_gap_minutes: int = 30) -> int:
    scored = await _blocks_async(url, merge_gap_minutes)
    return write_evidence_csv(scored, out_path)


async def _count_async(url) -> int:
    engine = make_engine(url)
    Session = make_sessionmaker(engine)
    async with Session() as s:
        total = (await s.execute(select(func.count()).select_from(Signal))).scalar_one()
    await engine.dispose()
    return total


@app.command("ingest-git")
def ingest_git(
    paths: list[str] = typer.Argument(...),
    since: str = typer.Option("2026-03-23"),
    author: list[str] = typer.Option(None, help="repeatable; empty = all authors"),
):
    """Ingest git commit history from PATHS into the substrate."""
    from scp.config import Settings
    authors = set(author) if author else None
    n = asyncio.run(_ingest_git_async(Settings().database_url, paths, authors, since))
    typer.echo(f"ingested {n} new signals")


@app.command("ingest-calendar")
def ingest_calendar(ics_path: str = typer.Argument(...)):
    """Ingest a .ics calendar export (server-side independent family)."""
    from scp.config import Settings
    n = asyncio.run(_ingest_calendar_async(Settings().database_url, ics_path))
    typer.echo(f"ingested {n} new signals")


@app.command("ingest-guardrail")
def ingest_guardrail(report_dir: str = typer.Argument(...)):
    """Ingest pulse-guardrails reports (secret findings + registry drift) as
    SERVER_SIDE signals — an independence family distinct from git commits."""
    from scp.config import Settings
    n = asyncio.run(_ingest_source_async(Settings().database_url, GuardrailSource(report_dir)))
    typer.echo(f"ingested {n} new signals")


@app.command("ingest-desktop")
def ingest_desktop(since: str = typer.Option(...), until: str = typer.Option(...)):
    """Ingest ActivityWatch AFK + window activity in [since, until] (ISO8601)."""
    from scp.config import Settings
    s = Settings()
    client = AwClient(s.aw_base_url, s.aw_host_header)
    n = asyncio.run(_ingest_source_async(
        s.database_url, DesktopSource(client, since, until)))
    typer.echo(f"ingested {n} new signals")


@app.command("ingest-browser")
def ingest_browser(since: str = typer.Option(...), until: str = typer.Option(...)):
    """Ingest ActivityWatch browser tab activity in [since, until] (ISO8601)."""
    from scp.config import Settings
    s = Settings()
    client = AwClient(s.aw_base_url, s.aw_host_header)
    n = asyncio.run(_ingest_source_async(
        s.database_url, BrowserSource(client, since, until)))
    typer.echo(f"ingested {n} new signals")


@app.command("blocks")
def blocks(merge_gap_minutes: int = typer.Option(30, "--gap")):
    """Reconstruct work-blocks from the substrate and print their convergence."""
    from scp.config import Settings
    scored = asyncio.run(_blocks_async(Settings().database_url, merge_gap_minutes))
    for block, r in scored:
        fams = ",".join(f"{k}:{v}" for k, v in sorted(r.families.items()))
        typer.echo(
            f"{block.ts_start:%Y-%m-%d %H:%M}–{block.ts_end:%H:%M} "
            f"{block.duration_hours:4.1f}h  [{r.label} {r.score}]  {fams}"
        )
    typer.echo(f"\n{len(scored)} blocks")


@app.command("gap")
def gap(logged: str = typer.Option(None, "--logged", help="CSV: date,hours"),
        merge_gap_minutes: int = typer.Option(30, "--gap")):
    """Show per-day reconstructed work vs the entered record."""
    from scp.config import Settings
    logged_by_day = load_logged_csv(logged) if logged else {}
    report = asyncio.run(_gap_async(Settings().database_url, logged_by_day, merge_gap_minutes))
    tr = tl = 0.0
    for dg in report:
        typer.echo(f"{dg.day}  recon {dg.reconstructed_hours:7.2f}h  "
                   f"logged {dg.logged_hours:7.2f}h  gap {dg.gap_hours:+7.2f}h")
        tr += dg.reconstructed_hours
        tl += dg.logged_hours
    typer.echo(f"TOTAL  recon {tr:.1f}h  logged {tl:.1f}h  gap {tr - tl:+.1f}h")


@app.command("evidence")
def evidence(out: str = typer.Option("evidence.csv", "--out"),
             merge_gap_minutes: int = typer.Option(30, "--gap")):
    """Write per-block evidence bundles (score + family receipts) to CSV."""
    from scp.config import Settings
    n = asyncio.run(_evidence_async(Settings().database_url, out, merge_gap_minutes))
    typer.echo(f"wrote {n} evidence rows to {out}")


async def _triage_async(url, classifier):
    engine = make_engine(url)
    Session = make_sessionmaker(engine)
    async with Session() as s:
        summary = await run_triage(s, classifier)
    await engine.dispose()
    return summary


@app.command("triage")
def triage(model: str = typer.Option("qwen2.5:3b", "--model")):
    """Triage guardrail secret-findings as real-exposure vs example-placeholder
    using a LOCAL model (Ollama). Rung-1 (association); no data leaves the box."""
    from scp.config import Settings
    summary = asyncio.run(_triage_async(Settings().database_url, OllamaClassifier(model=model)))
    typer.echo(f"triaged {summary.total} finding(s)")
    for label, n in sorted(summary.by_label.items()):
        typer.echo(f"  {label}: {n}")
    if summary.real_findings:
        typer.echo("\nReal exposures:")
        for fp, payload, c in summary.real_findings:
            commit = (payload.get("commit") or "?")[:8]
            typer.echo(f"  {commit}  {payload.get('file', '?')}  ({c.confidence:.2f}) {c.rationale}")


@app.command("count")
def count():
    """Print the number of signals in the substrate."""
    from scp.config import Settings
    typer.echo(asyncio.run(_count_async(Settings().database_url)))
