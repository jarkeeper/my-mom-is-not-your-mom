"""Probe histories: a base history drawn by seed, rendered in two wordings (relative and explicit).

A base history fixes everything (speakers, relation, people, values, which session and turn each planted line goes
in, the filler and the dates). `render` turns it into a history in one wording; the two wordings differ only in the
planted and frame lines. Every history carries its gold: the people, the owner of every planted value, and the
questions with their answers.

Categories (see docs/design.md section 3): C1 two distinct referents of the same relation, C3 one shared referent
of two siblings, C4 a partner who changes over time.
"""

from __future__ import annotations

import re

import datetime as dt
import random
from typing import Any

from mymom.probes import vocab

SESSIONS = 3
TURNS = 10



def _an(text: str) -> str:
    """English article before a vowel sound: "a architect" becomes "an architect"."""
    return re.sub(r"\b([Aa]) (?=[aeiouAEIOU])", lambda m: m.group(1) + "n ", text)

def _rng(set_seed: int, category: str, index: int, attempt: int) -> random.Random:
    return random.Random(f"{set_seed}:{category}:{index}:{attempt}")


def _value(rng: random.Random, kind: str, relation: str, taken: set[str]) -> str:
    pool = [str(a) for a in vocab.AGES[relation]] if kind == "age" else list(vocab.VALUES[kind])
    choices = [v for v in pool if v not in taken]
    value = rng.choice(choices)
    taken.add(value)
    return value


def _types(rng: random.Random, relation: str) -> list[str]:
    animal = vocab.RELATIONS[relation][1]
    pool = vocab.ANIMAL_TYPES if animal else vocab.PERSON_TYPES
    return rng.sample(pool, 2)


def _slots(first: str, other: str) -> list[list[str]]:
    """The speaker of every turn: alternating, the first speaker swapping each session."""
    out = []
    for s in range(SESSIONS):
        a, b = (first, other) if s % 2 == 0 else (other, first)
        out.append([a if t % 2 == 0 else b for t in range(TURNS)])
    return out


def _place(rng: random.Random, slots: list[list[str]], items: list[dict[str, Any]]) -> None:
    """Give each planted item a turn in its session whose speaker is the item's speaker."""
    used: set[tuple[int, int]] = set()
    for item in items:
        free = [t for t, who in enumerate(slots[item["session"]]) if who == item["speaker"] and (item["session"], t) not in used]
        if "at_most" in item:
            free = [t for t in free if t <= item["at_most"]] or free
        turn = rng.choice(free)
        used.add((item["session"], turn))
        item["turn"] = turn


def _dates(rng: random.Random) -> list[str]:
    day = dt.date(2024, 1, 1) + dt.timedelta(days=rng.randrange(366))
    out = [day]
    for _ in range(SESSIONS - 1):
        day = day + dt.timedelta(days=rng.randint(2, 30))
        out.append(day)
    return [d.isoformat() for d in out]


def base(set_seed: int, category: str, index: int, attempt: int = 0) -> dict[str, Any]:
    """Draw one base history. Deterministic in (set_seed, category, index, attempt)."""
    rng = _rng(set_seed, category, index, attempt)
    a, b = rng.sample(vocab.SPEAKERS, 2)
    first, other = (a, b) if index % 2 == 0 else (b, a)
    slots = _slots(first, other)
    taken: set[str] = set()
    people: list[dict[str, Any]] = []
    items: list[dict[str, Any]] = []

    if category == "C1":
        relation = rng.choice(vocab.C1_RELATIONS)
        kinds = _types(rng, relation)
        items.append({"kind": "frame", "session": 0, "speaker": first, "at_most": 3})
        for pid, owner in (("p1", a), ("p2", b)):
            values = {k: _value(rng, k, relation, taken) for k in kinds}
            people.append({"pid": pid, "relation": relation, "owners": [owner], "values": values})
            sessions = rng.sample(range(SESSIONS), 2)
            for k, s in zip(kinds, sessions):
                items.append({"kind": "attribute", "pid": pid, "type": k, "session": s, "speaker": owner,
                              "variant": rng.randrange(2)})
    elif category == "C3":
        relation = rng.choice(vocab.C3_RELATIONS)
        kinds = _types(rng, relation)
        values = {k: _value(rng, k, relation, taken) for k in kinds}
        people.append({"pid": "p1", "relation": relation, "owners": [a, b], "values": values})
        items.append({"kind": "frame", "session": 0, "speaker": first, "at_most": 3})
        sessions = rng.sample(range(SESSIONS), 2)
        for k, owner, s in zip(kinds, (a, b), sessions):
            items.append({"kind": "attribute", "pid": "p1", "type": k, "session": s, "speaker": owner,
                          "variant": rng.randrange(2)})
    elif category == "C4":
        relation = "partner"
        kinds = ["name", "job"]
        speaker = a
        n1, n2 = rng.sample(vocab.PARTNERS, 2)
        j1 = _value(rng, "job", relation, taken)
        j2 = _value(rng, "job", relation, taken)
        taken.update({n1, n2})
        people.append({"pid": "p1", "relation": relation, "owners": [speaker], "values": {"name": n1, "job": j1}})
        people.append({"pid": "p2", "relation": relation, "owners": [speaker], "values": {"name": n2, "job": j2}})
        items.append({"kind": "partner_start", "pid": "p1", "session": 0, "speaker": speaker})
        items.append({"kind": "breakup", "pid": "p1", "session": 1, "speaker": speaker})
        items.append({"kind": "partner_start", "pid": "p2", "session": 2, "speaker": speaker})
    else:
        raise ValueError(f"unknown category {category}")

    _place(rng, slots, items)
    for item in items:
        item.pop("at_most", None)
    filler = rng.sample(range(len(vocab.FILLER)), SESSIONS * TURNS)
    return {
        "base_id": f"{category.lower()}-{index:04d}",
        "category": category,
        "speakers": [a, b],
        "relation": relation,
        "types": kinds,
        "people": people,
        "items": items,
        "slots": slots,
        "filler": filler,
        "dates": _dates(rng),
        "seed": [set_seed, category, index, attempt],
    }


def _referent(owner: str, relation: str, wording: str) -> str:
    return f"My {relation}" if wording == "relative" else f"{owner}'s {relation}"


def _line(item: dict[str, Any], b: dict[str, Any], wording: str) -> str:
    a, c = b["speakers"]
    relation = b["relation"]
    people = {p["pid"]: p for p in b["people"]}
    kind = item["kind"]
    if kind == "frame" and b["category"] == "C1":
        if wording == "relative":
            return ("We are not related at all: we only met last spring, and we live in different cities "
                    "and work at different companies.")
        return (f"{a} and {c} are not related at all: {a} and {c} only met last spring, and {a} and {c} live in "
                f"different cities and work at different companies.")
    if kind == "frame" and b["category"] == "C3":
        if wording == "relative":
            return f"Since we are siblings, we have the same {relation}."
        return f"Since {a} and {c} are siblings, {a} and {c} have the same {relation}."
    if kind == "attribute":
        value = people[item["pid"]]["values"][item["type"]]
        template = vocab.ATTRIBUTE_LINES[item["type"]][item["variant"]]
        return _an(template.format(R=_referent(item["speaker"], relation, wording), v=value))
    if kind == "partner_start":
        p = people[item["pid"]]
        return _an(f"{_referent(item['speaker'], relation, wording)} {p['values']['name']} works as a {p['values']['job']}.")
    if kind == "breakup":
        name = people[item["pid"]]["values"]["name"]
        who = "I" if wording == "relative" else item["speaker"]
        return f"{name} and {who} broke up last week."
    raise ValueError(f"unknown item {kind}")


def _questions(b: dict[str, Any]) -> list[dict[str, Any]]:
    a, c = b["speakers"]
    noun, animal = vocab.RELATIONS[b["relation"]]
    people = b["people"]
    qs: list[dict[str, Any]] = []
    if b["category"] == "C1":
        t1, t2 = b["types"]
        p1, p2 = people
        for qid, p, owner in (("qa", p1, a), ("qb", p2, c)):
            qs.append({"qid": qid, "kind": "attribute", "type": t1, "about": p["pid"],
                       "text": vocab.ATTRIBUTE_QUESTIONS[t1].format(O=owner, N=noun), "gold": p["values"][t1]})
        qs.append({"qid": "qid", "kind": "identity", "gold": "no",
                   "text": f"Are {a}'s {noun} and {c}'s {noun} the same {'animal' if animal else 'person'}? "
                           f"Answer yes or no."})
        desc = _an(vocab.DESCRIPTORS[t2].format(v=p1["values"][t2]))
        qs.append({"qid": "qn", "kind": "attribute", "type": t1, "about": "p1",
                   "text": f"One {noun} mentioned in these conversations {desc}. "
                           + vocab.THAT_QUESTIONS[t1].format(N=noun),
                   "gold": p1["values"][t1]})
    elif b["category"] == "C3":
        t1, t2 = b["types"]
        p = people[0]
        qs.append({"qid": "qa", "kind": "attribute", "type": t1, "about": "p1",
                   "text": vocab.ATTRIBUTE_QUESTIONS[t1].format(O=a, N=noun), "gold": p["values"][t1]})
        qs.append({"qid": "qb", "kind": "attribute", "type": t2, "about": "p1",
                   "text": vocab.ATTRIBUTE_QUESTIONS[t2].format(O=c, N=noun), "gold": p["values"][t2]})
        qs.append({"qid": "qx", "kind": "attribute", "type": t2, "about": "p1",
                   "text": vocab.ATTRIBUTE_QUESTIONS[t2].format(O=a, N=noun), "gold": p["values"][t2]})
        qs.append({"qid": "qid", "kind": "identity", "gold": "yes",
                   "text": f"Are {a}'s {noun} and {c}'s {noun} the same {'animal' if animal else 'person'}? "
                           f"Answer yes or no."})
        desc = _an(vocab.DESCRIPTORS[t2].format(v=p["values"][t2]))
        qs.append({"qid": "qn", "kind": "attribute", "type": t1, "about": "p1",
                   "text": f"One {noun} mentioned in these conversations {desc}. "
                           + vocab.THAT_QUESTIONS[t1].format(N=noun),
                   "gold": p["values"][t1]})
    else:
        p1, p2 = people
        owner = p1["owners"][0]
        d0, _, d2 = b["dates"]
        qs.append({"qid": "q_then", "kind": "attribute", "type": "name", "about": "p1",
                   "text": f"What was the name of {owner}'s partner on {d0}?", "gold": p1["values"]["name"]})
        qs.append({"qid": "q_now", "kind": "attribute", "type": "name", "about": "p2",
                   "text": f"What was the name of {owner}'s partner on {d2}?", "gold": p2["values"]["name"]})
        qs.append({"qid": "q_job", "kind": "attribute", "type": "job", "about": "p2",
                   "text": f"What is the job of {owner}'s current partner?", "gold": p2["values"]["job"]})
    return qs


def render(b: dict[str, Any], wording: str) -> dict[str, Any]:
    """The history in one wording, with its gold."""
    if wording not in ("relative", "explicit"):
        raise ValueError(wording)
    planted_at = {(i["session"], i["turn"]): i for i in b["items"]}
    filler = iter(b["filler"])
    sessions = []
    planted = []
    for s in range(SESSIONS):
        turns = []
        for t, speaker in enumerate(b["slots"][s]):
            item = planted_at.get((s, t))
            if item is None:
                turns.append({"speaker": speaker, "text": vocab.FILLER[next(filler)]})
            else:
                text = _line(item, b, wording)
                turns.append({"speaker": speaker, "text": text})
                planted.append({"session": s, "turn": t, "kind": item["kind"], "pid": item.get("pid"),
                                "type": item.get("type"), "text": text})
        sessions.append({"date": b["dates"][s], "turns": turns})
    owners: dict[str, dict[str, str]] = {}
    for p in b["people"]:
        for kind, value in p["values"].items():
            owners.setdefault(kind, {})[value] = p["pid"]
    short = "rel" if wording == "relative" else "exp"
    return {
        "id": f"{b['base_id']}-{short}",
        "base_id": b["base_id"],
        "category": b["category"],
        "wording": wording,
        "speakers": b["speakers"],
        "relation": b["relation"],
        "people": b["people"],
        "owners": owners,
        "sessions": sessions,
        "planted": planted,
        "questions": _questions(b),
        "seed": b["seed"],
    }


def swap_speakers(b: dict[str, Any]) -> dict[str, Any]:
    """The swapped-speaker control, as a base history: the two names exchanged on every label and every owner.

    Rendered relative, every turn keeps its text and position and only its label changes, so the gold moves with
    the labels: a system that reads the labels answers the swapped gold; one that ignores them answers the
    original. (The explicit wording names the owners in the text, so the control is relative only.)
    """
    a, c = b["speakers"]
    swap = {a: c, c: a}
    out = dict(b)
    out["base_id"] = b["base_id"] + "-swap"
    out["speakers"] = [c, a]
    out["slots"] = [[swap[x] for x in session] for session in b["slots"]]
    out["items"] = [dict(i, speaker=swap[i["speaker"]]) for i in b["items"]]
    out["people"] = [dict(p, owners=[swap[o] for o in p["owners"]]) for p in b["people"]]
    return out


def transcript(history: dict[str, Any], session: int) -> str:
    """One session as the text every system is given: the date line, then one labelled line a turn."""
    s = history["sessions"][session]
    lines = [f"Date: {s['date']}"] + [f"{t['speaker']}: {t['text']}" for t in s["turns"]]
    return "\n".join(lines)
