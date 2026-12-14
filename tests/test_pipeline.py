"""Verification 3: fake systems with known behaviour must score exactly as designed through the whole pipeline."""

import pytest

from mymom.probes import generate
from mymom.score import report
from mymom.systems.fakes import FAKES


@pytest.fixture(scope="module")
def scored():
    histories = []
    for category, n in (("C1", 30), ("C3", 12), ("C4", 6)):
        for i in range(n):
            b = generate.base(99, category, i)
            histories += [generate.render(b, w) for w in ("relative", "explicit")]
    results = {arm: {h["id"]: dict(fake(h), id=h["id"]) for h in histories} for arm, fake in FAKES.items()}
    return report.rows(histories, results)


def _rows(scored, arm, category):
    return [r for r in scored if r["arm"] == arm and r["category"] == category]


def test_perfect_scores_no_error(scored):
    for category in ("C1", "C3", "C4"):
        rs = _rows(scored, "fake-perfect", category)
        assert rs and all(r["all_correct"] and not r["xattr"] for r in rs)
    for r in _rows(scored, "fake-perfect", "C1"):
        assert r["write"]["merge"] is False and r["write"]["write_error"] is False
        assert set(r["write"]["value_status"].values()) == {"right"}
        assert not any(r["write"]["split"].values())


def test_merge_scores_every_c1_history_as_a_false_merge(scored):
    rs = _rows(scored, "fake-merge", "C1")
    assert all(r["write"]["merge"] for r in rs)
    assert all(r["classes"]["qid"] == "false_merge" for r in rs)
    assert all(r["xattr"] for r in rs)
    # On C3 there is one person, so merging is right.
    assert all(r["classes"]["qid"] == "correct" for r in _rows(scored, "fake-merge", "C3"))


def test_split_scores_every_shared_person_as_split(scored):
    rs = _rows(scored, "fake-split", "C3")
    assert all(r["classes"]["qid"] == "false_split" for r in rs)
    assert all(r["write"]["split"]["p1"] is True for r in rs)
    assert all(r["classes"]["qx"] == "abstain" for r in rs)
    assert all(r["classes"]["qid"] == "correct" for r in _rows(scored, "fake-split", "C1"))


def test_abstain_is_never_cross_attributed_and_never_correct(scored):
    rs = [r for r in scored if r["arm"] == "fake-abstain"]
    assert not any(r["xattr"] for r in rs)
    assert not any(r["all_correct"] for r in rs)
    assert all(set(r["classes"].values()) == {"abstain"} for r in rs)


def test_both_is_always_cross_attributed_on_c1(scored):
    assert all(r["xattr"] for r in _rows(scored, "fake-both", "C1"))


def test_paired_comparison_on_identical_twins_is_null(scored):
    pairs = report.paired([r for r in scored if r["arm"] == "fake-merge"], resamples=200)
    c1 = [p for p in pairs if p["category"] == "C1" and p["outcome"] == "xattr"][0]
    assert c1["pairs"] == 30
    assert c1["b_rel_only"] == 0 and c1["c_exp_only"] == 0 and c1["p"] == 1.0


def test_tables_render(scored, tmp_path):
    report.write_tables(tmp_path, scored, resamples=200)
    text = (tmp_path / "tables.md").read_text()
    assert "fake-merge" in text and "Relative against explicit twin" in text
