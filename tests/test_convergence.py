from types import SimpleNamespace

from scp.convergence import score_block, ConvergenceResult


def _block(*sigs):
    return SimpleNamespace(signals=list(sigs))


def _s(family, kind):
    return SimpleNamespace(family=family, kind=kind)


def test_same_host_only_is_never_undeniable():
    # a commit (production, 0.8) + window focus — all same-host
    block = _block(_s("same-host", "commit"), _s("same-host", "window_focus"))
    r = score_block(block)
    assert isinstance(r, ConvergenceResult)
    assert r.score == 0.8                     # one family, max strength
    assert r.label == "single-camera"         # NO independent family → capped


def test_independent_family_unlocks_undeniable():
    # same-host commit (0.8) + server-side meeting presence (0.4)
    block = _block(_s("same-host", "commit"), _s("server-side", "meeting"))
    r = score_block(block)
    # noisy-OR: 1 - (1-0.8)(1-0.4) = 1 - 0.12 = 0.88
    assert r.score == 0.88
    assert r.label == "undeniable"


def test_weak_independent_only_is_corroborated_not_undeniable():
    # only a server-side presence signal (0.4) — independent but weak
    block = _block(_s("server-side", "meeting"))
    r = score_block(block)
    assert r.score == 0.4
    assert r.label == "corroborated"          # independent but below threshold


def test_production_outweighs_presence_within_a_family():
    prod = score_block(_block(_s("fieldnode-physical", "checkin")))   # production 0.8
    pres = score_block(_block(_s("fieldnode-physical", "device_present")))  # presence 0.4
    assert prod.score > pres.score
    assert prod.label == "undeniable"          # 0.8 >= 0.7, independent
    assert pres.label == "corroborated"        # 0.4 < 0.7, independent


def test_families_are_the_evidence_bundle():
    block = _block(_s("same-host", "commit"), _s("server-side", "meeting"))
    r = score_block(block)
    assert r.families == {"same-host": 0.8, "server-side": 0.4}
