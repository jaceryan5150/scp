import os
import subprocess
import pytest
import pytest_asyncio
from sqlalchemy import text
from scp.db import make_engine, make_sessionmaker
from scp.models import Base


@pytest.fixture
def git_repo(tmp_path):
    """A real temporary git repo with two commits by a known author."""
    repo = tmp_path / "demo"
    repo.mkdir()
    def run(*args):
        subprocess.run(["git", "-C", str(repo), *args], check=True,
                       capture_output=True)
    run("init", "-q")
    run("config", "user.name", "jryan")
    run("config", "user.email", "j@example.com")
    (repo / "a.txt").write_text("one\n")
    run("add", "-A")
    run("commit", "-q", "-m", "first commit", "--date=2026-04-01T10:00:00")
    (repo / "a.txt").write_text("one\ntwo\n")
    run("add", "-A")
    run("commit", "-q", "-m", "second commit", "--date=2026-04-01T11:00:00")
    return repo


@pytest_asyncio.fixture
async def session():
    """Real sandbox Postgres (SCP_TEST_DATABASE_URL). Truncated per test."""
    url = os.environ["SCP_TEST_DATABASE_URL"]
    engine = make_engine(url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(text("TRUNCATE signal, enrichment RESTART IDENTITY"))
    Session = make_sessionmaker(engine)
    async with Session() as s:
        yield s
    await engine.dispose()
