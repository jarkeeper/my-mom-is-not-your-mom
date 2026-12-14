"""The write-stage analysis on hand-made stores: tags that are not people, numbers in dates, and a real merge."""

from mymom.probes import generate
from mymom.score.store import analyse, referent, undated


def history():
    b = generate.base(3, "C1", 0, 0)
    return generate.render(b, "relative")


def unit(text, *entities):
    return {"id": text[:8], "text": text, "entities": list(entities)}


def test_a_date_tag_shared_by_both_people_is_not_a_merge():
    h = history()
    (p1, p2), (s1, s2) = h["people"], h["speakers"]
    v1, v2 = next(iter(p1["values"].values())), next(iter(p2["values"].values()))
    store = {"units": [unit(f"{s1}'s {p1['relation']} {v1}, said in April.", s1, "April"),
                       unit(f"{s2}'s {p2['relation']} {v2}, said in April.", s2, "April")]}
    a = analyse(h, store)
    assert a["merged_entities"] == [] and not a["merge"]


def test_a_relation_entity_holding_both_peoples_values_is_a_merge():
    h = history()
    (p1, p2), (s1, s2) = h["people"], h["speakers"]
    v1, v2 = next(iter(p1["values"].values())), next(iter(p2["values"].values()))
    rel = p1["relation"]
    store = {"units": [unit(f"{s1}'s {rel} {v1}.", s1, f"the {rel}"), unit(f"{s2}'s {rel} {v2}.", s2, f"the {rel}")]}
    assert analyse(h, store)["merge"]


def test_numbers_inside_dates_are_not_values():
    assert "6" not in undated("on the night of December 6, 2024").split()
    assert "45" in undated("turning 45 during 2024").split()
    assert "2024" not in undated("on 2024-10-23 and in 2025")


def test_referent_words_follow_the_relation():
    assert referent("kiras brother", "brother") and referent("Mother", "mom") and referent("her manager", "boss")
    assert not referent("April", "brother") and not referent("existing detail", "dog")


def test_a_missing_value_is_not_a_split():
    h = history()
    (p1, _), (s1, _) = h["people"], h["speakers"]
    v1 = next(iter(p1["values"].values()))
    store = {"units": [unit(f"{s1}'s {p1['relation']} {v1}.", s1, f"{s1}s {p1['relation']}")]}
    assert analyse(h, store)["split"][p1["pid"]] is None


def test_two_held_values_on_two_entities_is_a_split():
    h = history()
    (p1, _), (s1, _) = h["people"], h["speakers"]
    v1, v2 = list(p1["values"].values())[:2]
    rel = p1["relation"]
    store = {"units": [unit(f"{s1}'s {rel} {v1}.", f"{s1}s {rel}"), unit(f"A {rel} {v2}.", f"the {rel} of {s1}")]}
    assert analyse(h, store)["split"][p1["pid"]] is True
