from scp.sources.git_source import GitSource
from scp.sources.base import Family


def test_git_source_yields_one_signal_per_commit(git_repo):
    src = GitSource(paths=[str(git_repo)], authors={"jryan"}, since="2026-01-01")
    sigs = list(src.fetch())
    assert len(sigs) == 2
    subjects = {s.payload["subject"] for s in sigs}
    assert subjects == {"first commit", "second commit"}
    s = sigs[0]
    assert s.source == "git"
    assert s.kind == "commit"
    assert s.family == Family.SAME_HOST
    assert s.fingerprint.startswith("git:")
    assert s.ts_start == s.ts_end  # commits are point events


def test_git_source_filters_by_author(git_repo):
    src = GitSource(paths=[str(git_repo)], authors={"nobody"}, since="2026-01-01")
    assert list(src.fetch()) == []
