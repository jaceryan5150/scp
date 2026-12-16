import os
import pytest
from scp.cli import _ingest_git_async, _count_async


@pytest.mark.asyncio
async def test_cli_ingest_git_then_count(git_repo, session):
    url = os.environ["SCP_TEST_DATABASE_URL"]
    n = await _ingest_git_async(url, paths=[str(git_repo)],
                                authors={"jryan"}, since="2026-01-01")
    assert n == 2
    total = await _count_async(url)
    assert total == 2
