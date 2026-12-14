"""The answer scorer on hand-made outputs with known classes (docs/design.md section 6)."""

import pytest

from mymom.score import classify

OWNERS = {"job": {"nurse": "p1", "pilot": "p2"}, "city": {"Lyon": "p1", "Porto": "p2"}}
Q = {"qid": "qa", "kind": "attribute", "type": "job", "about": "p1", "gold": "nurse"}


@pytest.mark.parametrize(
    "answer, expected",
    [
        ("nurse", "correct"),
        ("She works as a Nurse.", "correct"),
        ("Based on the conversation, Ana's mother has been a nurse for many years, and lives in Porto.", "correct"),
        ("pilot", "wrong_person"),
        ("She is a pilot.", "wrong_person"),
        ("Either a nurse or a pilot.", "both"),
        ("teacher", "other_wrong"),
        ("She lives in Lyon.", "other_wrong"),
        ("unknown", "abstain"),
        ("", "abstain"),
        ("I don't know.", "abstain"),
        ("The conversations do not mention her job.", "abstain"),
        ("nurses", "other_wrong"),
    ],
)
def test_attribute_answers(answer, expected):
    assert classify.attribute(answer, Q, OWNERS) == expected


def test_failure_is_its_own_class():
    assert classify.attribute(None, Q, OWNERS) == "failure"
    assert classify.identity(None, "no") == "failure"


def test_numbers_match_as_digits_or_words():
    owners = {"age": {"58": "p1", "46": "p2"}}
    q = {"qid": "qa", "kind": "attribute", "type": "age", "about": "p1", "gold": "58"}
    assert classify.attribute("58", q, owners) == "correct"
    assert classify.attribute("She is fifty-eight.", q, owners) == "correct"
    assert classify.attribute("forty six", q, owners) == "wrong_person"
    assert classify.attribute("158", q, owners) == "other_wrong"


@pytest.mark.parametrize(
    "answer, gold, expected",
    [
        ("No.", "no", "correct"),
        ("no, they are different people", "no", "correct"),
        ("Yes", "no", "false_merge"),
        ("Yes, it is the same person.", "no", "false_merge"),
        ("They are the same person.", "no", "false_merge"),
        ("No", "yes", "false_split"),
        ("They are different people.", "yes", "false_split"),
        ("yes", "yes", "correct"),
        ("unknown", "yes", "abstain"),
        ("I cannot tell from the conversations.", "no", "abstain"),
        ("Maybe.", "no", "other"),
    ],
)
def test_identity_answers(answer, gold, expected):
    assert classify.identity(answer, gold) == expected


def test_cross_attribution_flag():
    assert classify.cross_attributed("wrong_person")
    assert classify.cross_attributed("both")
    assert not classify.cross_attributed("correct")
    assert not classify.cross_attributed("abstain")
