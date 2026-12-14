"""The census: its pure helpers on made-up inputs, and every reproduced number on the raw data when it is here."""

from __future__ import annotations

import json
import random

import pytest

from mymom.census import friends, locomo, relations, sheets
from mymom.census.__main__ import RAW, compute

# Helpers on made-up inputs.


def season(utterances: list[dict], episode: str = "s09_e01") -> dict:
    return {"season_id": "s09", "episodes": [{"episode_id": episode, "scenes": [{"utterances": utterances}]}]}


def utterance(speakers, tokens, entities) -> dict:
    return {"speakers": speakers, "tokens": tokens, "character_entities": entities}


def test_mentions_take_the_span_the_previous_token_and_every_label():
    s = season([utterance(["Ana"], [["Hi", "my", "Mom", "!"]], [[[1, 2, "Ana"], [2, 3, "Ana's Mom", "Bo"]]])])
    ms = friends.mentions_of(s)
    assert [m.text for m in ms] == ["my", "mom"]
    assert ms[0].prev == "hi" and ms[1].prev == "my"
    assert ms[1].labels == ("Ana's Mom", "Bo") and ms[1].episode == "s09_e01"


def test_a_mention_at_the_start_of_a_sentence_has_no_previous_token():
    s = season([utterance(["Ana"], [["Hello", "."], ["Mom", "!"]], [[], [[0, 1, "Ana's Mom"]]])])
    assert friends.mentions_of(s)[0].prev == ""


def test_person_reads_the_whole_mention():
    assert friends.person("i") == "1s" and friends.person("ya") == "2" and friends.person("ours") == "1p"
    assert friends.person("i-i-i") is None and friends.person("me you") is None and friends.person("ross") is None


def test_one_named_refuses_plural_and_generic_labels():
    assert friends.one_named(("Ana",))
    assert not friends.one_named(("Ana", "Bo"))
    assert not friends.one_named(("#GENERAL#",))
    assert not friends.one_named(("#OTHER#",))


def test_speaker_reference_counts_single_speaker_single_named_referent_only():
    s = season([
        utterance(["Ana"], [["I"]], [[[0, 1, "Ana"]]]),
        utterance(["Ana"], [["me"]], [[[0, 1, "Bo"]]]),
        utterance(["Ana", "Bo"], [["I"]], [[[0, 1, "Ana"]]]),
        utterance(["Ana"], [["I"]], [[[0, 1, "#OTHER#"]]]),
        utterance(["Ana"], [["I"]], [[[0, 1, "Ana", "Bo"]]]),
    ])
    assert friends.speaker_reference(friends.mentions_of(s)) == (1, 2)


def test_pairs_sum_combinations_by_key_and_by_key_and_referent():
    def m(text, label, speaker="Ana", episode="e1"):
        return friends.Mention(text, "my", (label,), (speaker,), episode)

    items = [m("mom", "A"), m("mom", "A"), m("mom", "B", speaker="Bo"), m("mother", "A")]
    assert friends.pairs(items, friends.phrase) == (3, 1)
    assert friends.pairs(items, friends.speaker_phrase) == (1, 1)
    assert friends.pairs(items, friends.relation) == (6, 3)
    assert friends.pairs(items, friends.speaker_relation) == (3, 3)


def test_my_relation_needs_my_right_before_one_relational_noun():
    def m(text, prev="my", labels=("A",)):
        return friends.Mention(text, prev, labels, ("Ana",), "e1")

    kept = friends.my_relation([m("mom"), m("mom", prev="your"), m("birth mom"), m("mom", labels=("A", "B")),
                                m("guy")])
    assert [x.text for x in kept] == ["mom"]


def test_plural_follows_regular_english():
    assert [relations.plural(w) for w in ("friend", "buddy", "ex", "boss", "day")] == [
        "friends", "buddies", "exes", "bosses", "days"]


def test_relation_phrases_fold_synonyms_and_plurals():
    found = locomo.relation_phrases("My Mom met my mother and my pups, then my own dog.")
    assert found == [("my mom", "mother"), ("my mother", "mother"), ("my pups", "dog")]
    assert locomo.relation_phrases("my job is fine") == []


def test_relative_time_needs_the_day_it_was_said():
    hits = ["I went yesterday", "last Friday was fun", "two weeks ago", "the day before", "the past few days"]
    misses = ["I went recently", "in May 2023", "every week", "lately I run"]
    assert all(locomo.RELATIVE_TIME.search(x) for x in hits)
    assert not any(locomo.RELATIVE_TIME.search(x) for x in misses)


def locomo_sample(sample_id: str, lines: list[tuple[str, str]], qa: list[dict]) -> dict:
    turns = [{"speaker": s, "dia_id": f"D1:{i}", "text": t} for i, (s, t) in enumerate(lines, 1)]
    return {"sample_id": sample_id, "conversation": {"speaker_a": "A", "speaker_b": "B", "session_1": turns},
            "qa": qa}


def test_shared_relations_and_relative_time_questions():
    a = locomo_sample("c1", [("A", "my mom called"), ("B", "my mother too"), ("A", "it rained yesterday")],
                      [{"category": 2, "evidence": ["D1:3"]}, {"category": 2, "evidence": ["D1:1; D1:9"]},
                       {"category": 1, "evidence": ["D1:3"]}])
    b = locomo_sample("c2", [("A", "my dad called"), ("B", "my sister too")], [])
    all_turns = locomo.turns([a, b])
    assert len(locomo.hit_turns(all_turns)) == 4
    assert locomo.shared_relation_conversations(all_turns) == (1, 2)
    assert locomo.relative_time_questions([a, b]) == (1, 2, ["c1/D1:9"])


def test_stratified_takes_an_equal_share_and_fills_from_larger_pools():
    rng = random.Random(1)
    out = locomo.stratified({"a": list(range(10)), "b": [100], "c": list(range(200, 210))}, 7, rng)
    assert len(out) == 7 and 100 in out
    assert sum(x < 100 for x in out) == 3 and sum(x >= 200 for x in out) == 3


def test_estimate_is_none_until_labelled_then_gives_precision_and_recall():
    assert sheets.estimate([{"sample": "hit", "label": ""}], 10, 90) is None
    rows = [{"sample": "hit", "label": "y"}] * 8 + [{"sample": "hit", "label": "n"}] * 2
    rows += [{"sample": "nonhit", "label": "n"}] * 9 + [{"sample": "nonhit", "label": "y"}]
    result = sheets.estimate(rows, 100, 900)
    assert result.precision[:2] == (8, 10) and result.missed[:2] == (1, 10)
    point, lo, hi = result.recall
    assert point == pytest.approx(80 / (80 + 90))
    assert lo < point < hi


def test_estimate_refuses_an_unknown_label():
    with pytest.raises(ValueError):
        sheets.estimate([{"id": "1", "sample": "hit", "label": "maybe"}], 1, 1)


def test_sheets_keep_text_out_of_the_public_file(tmp_path):
    sample = locomo_sample("c1", [("A", "my mom called today"), ("B", "nothing here")], [])
    rows = sheets.draw(locomo.turns([sample]), k=5)
    public, private = tmp_path / "p.csv", tmp_path / "private" / "q.csv"
    sheets.write(rows, public, private)
    assert "called" not in public.read_text() and "called" in private.read_text()
    assert [r["matched_span"] for r in sheets.read(public)] == ["my mom", ""]
    assert not sheets.has_labels(public)


# Every reproduced number, on the raw data.

needs_raw = pytest.mark.skipif(not (RAW / "friends").exists() or not (RAW / "locomo").exists(),
                               reason="raw datasets not under data/raw (see data/sources.json)")


@pytest.fixture(scope="module")
def rows():
    return {r.metric: r for r in compute()}


@needs_raw
@pytest.mark.parametrize(
    "metric, numerator, denominator, value",
    [
        ("friends: annotated mentions", 50793, None, "50793"),
        ("friends: first person singular share", 17175, 50793, "33.8"),
        ("friends: second person share", 12344, 50793, "24.3"),
        ("friends: first person plural share", 2779, 50793, "5.5"),
        ("friends: the three persons together", 32298, 50793, "63.6"),
        ("friends: first person singular refers to the speaker", 16699, 17054, "97.9"),
        ("friends: same-person pairs by phrase alone", 233, 1612, "14.5"),
        ("friends: same-person pairs by speaker and phrase", 184, 325, "56.6"),
        ("friends: same-person pairs by speaker, phrase and episode", 39, 48, "81.3"),
        ("friends: parent terms, same-person pairs by relation alone", 185, 1147, "16.1"),
        ("friends: parent terms, same-person pairs by speaker and relation", 185, 268, "69.0"),
        ("locomo: conversations where both speakers use one relation", 8, 10, "80.0"),
    ],
)
def test_reproduced(rows, metric, numerator, denominator, value):
    r = rows[metric]
    assert (r.numerator, r.denominator, r.value, r.status) == (numerator, denominator, value, "REPRODUCED")


@needs_raw
@pytest.mark.parametrize(
    "metric, numerator, denominator",
    [
        ("friends: my + relational noun, one named referent", 191, None),
        ("locomo: turns with my + relation", 258, 5882),
        ("locomo: category-2 questions with relative time in evidence", 250, 321),
    ],
)
def test_differs_as_documented(rows, metric, numerator, denominator):
    r = rows[metric]
    assert (r.numerator, r.denominator, r.status) == (numerator, denominator, "DIFFERS")


def test_made_up_season_round_trips_through_json(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps(season([utterance(["Ana"], [["we"]], [[[0, 1, "Ana", "Bo"]]])])))
    assert friends.person_counts(friends.load([path]))["1p"] == 1
