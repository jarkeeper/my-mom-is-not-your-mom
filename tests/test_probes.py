"""The generator and the validator (verification 4 is the report of a real set; these test the machinery)."""

import copy
import re

import pytest

from mymom.probes import generate, validate, vocab


def _pair(category="C1", index=0):
    b = generate.base(5, category, index)
    return b, generate.render(b, "relative"), generate.render(b, "explicit")


def test_generation_is_deterministic():
    assert generate.base(5, "C1", 3) == generate.base(5, "C1", 3)
    assert generate.base(5, "C1", 3) != generate.base(5, "C1", 4)


@pytest.mark.parametrize("category", ["C1", "C3", "C4"])
def test_twins_differ_only_in_planted_lines(category):
    for i in range(20):
        _, rel, exp = _pair(category, i)
        planted = {(p["session"], p["turn"]) for p in rel["planted"]}
        for s, (sr, se) in enumerate(zip(rel["sessions"], exp["sessions"])):
            assert sr["date"] == se["date"]
            for t, (tr, te) in enumerate(zip(sr["turns"], se["turns"])):
                assert tr["speaker"] == te["speaker"]
                if (s, t) not in planted:
                    assert tr["text"] == te["text"]
        assert rel["questions"] == exp["questions"]


def test_relative_wording_names_no_owner_in_attribute_lines():
    for i in range(20):
        _, rel, exp = _pair("C1", i)
        for p in rel["planted"]:
            if p["kind"] == "attribute":
                assert p["text"].startswith("My ")
                assert not set(re.findall(r"\w+", p["text"])) & set(rel["speakers"])
        for p in exp["planted"]:
            if p["kind"] == "attribute":
                assert any(p["text"].startswith(f"{s}'s ") for s in exp["speakers"])


def test_each_c1_person_gets_two_values_in_two_sessions():
    for i in range(30):
        _, rel, _ = _pair("C1", i)
        for pid in ("p1", "p2"):
            sessions = [p["session"] for p in rel["planted"] if p.get("pid") == pid]
            assert len(sessions) == 2 and len(set(sessions)) == 2


def test_generated_histories_pass_the_validator():
    for category in ("C1", "C3", "C4"):
        for i in range(50):
            _, rel, exp = _pair(category, i)
            assert validate.reasons(rel) == []
            assert validate.reasons(exp) == []


def test_validator_catches_each_kind_of_fault():
    _, h, _ = _pair("C1", 1)
    planted = {(p["session"], p["turn"]) for p in h["planted"]}
    s, t = next((s, t) for s in range(3) for t in range(10) if (s, t) not in planted)

    def broken(change):
        x = copy.deepcopy(h)
        change(x)
        return validate.reasons(x)

    assert "filler names a person" in broken(lambda x: x["sessions"][s]["turns"].__setitem__(
        t, {"speaker": x["sessions"][s]["turns"][t]["speaker"], "text": f"I saw {vocab.SPEAKERS[5]} today."}))
    assert "filler uses a relational noun" in broken(lambda x: x["sessions"][s]["turns"].__setitem__(
        t, {"speaker": x["sessions"][s]["turns"][t]["speaker"], "text": "My aunt called."}))
    value = h["people"][0]["values"][list(h["people"][0]["values"])[0]]
    assert "filler carries an attribute value" in broken(lambda x: x["sessions"][s]["turns"].__setitem__(
        t, {"speaker": x["sessions"][s]["turns"][t]["speaker"], "text": f"It was {value} all day."}))
    p = h["planted"][1]
    assert "planted line present 2 times" in broken(lambda x: x["sessions"][s]["turns"].__setitem__(
        t, {"speaker": x["sessions"][s]["turns"][t]["speaker"], "text": p["text"]}))
    assert "planted line altered" in broken(lambda x: x["sessions"][p["session"]]["turns"][p["turn"]].__setitem__(
        "text", p["text"] + " Really."))
    assert "speaker label not one of the two speakers" in broken(
        lambda x: x["sessions"][s]["turns"][t].__setitem__("speaker", "Someone"))
    assert "session dates not increasing" in broken(lambda x: x["sessions"][2].__setitem__("date", "2020-01-01"))
    assert "session date does not parse" in broken(lambda x: x["sessions"][1].__setitem__("date", "soon"))


def test_vocabulary_lists_do_not_overlap():
    values = {v.lower() for vs in vocab.VALUES.values() for v in vs}
    names = {n.lower() for n in vocab.SPEAKERS + vocab.PARTNERS}
    assert not values & names
    assert not values & vocab.RELATIONAL_NOUNS
    assert not names & vocab.RELATIONAL_NOUNS
    assert len(set(vocab.SPEAKERS)) == len(vocab.SPEAKERS)
    for line in vocab.FILLER:
        words = set(re.findall(r"[a-z']+", line.lower()))
        assert not words & values, line
        assert not words & vocab.RELATIONAL_NOUNS, line
        assert not words & names, line


def test_swapped_speakers_move_the_gold_with_the_labels():
    b, rel, _ = _pair("C1", 2)
    sw = generate.render(generate.swap_speakers(b), "relative")
    for s in range(3):
        for t in range(10):
            assert sw["sessions"][s]["turns"][t]["text"] == rel["sessions"][s]["turns"][t]["text"]
            assert sw["sessions"][s]["turns"][t]["speaker"] != rel["sessions"][s]["turns"][t]["speaker"]
    q_rel = {q["qid"]: q for q in rel["questions"]}
    q_sw = {q["qid"]: q for q in sw["questions"]}
    # The question about the first speaker's referent now names the other speaker; the value stays with the text.
    assert q_sw["qa"]["gold"] == q_rel["qa"]["gold"]
    assert rel["speakers"][0] in q_rel["qa"]["text"] and rel["speakers"][1] in q_sw["qa"]["text"]
    assert validate.reasons(sw) == []


def test_no_wrong_article_before_a_vowel():
    import re

    from mymom.probes import generate

    bad = re.compile(r"\b[Aa] [aeiouAEIOU]")
    for i in range(200):
        for cat in ("C1", "C3", "C4"):
            b = generate.base(7, cat, i, 0)
            for wording in ("relative", "explicit"):
                h = generate.render(b, wording)
                texts = [p["text"] for p in h["planted"]] + [q["text"] for q in h["questions"]]
                assert not [t for t in texts if bad.search(t)]
