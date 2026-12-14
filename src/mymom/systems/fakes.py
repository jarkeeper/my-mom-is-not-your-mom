"""Fake memory systems with known behaviour, run through the whole pipeline before any real system.

Each fake returns what a real adapter returns for a history: the answers, what was retrieved for each question,
and a store dump (docs/design.md sections 1 and 6).

- `perfect`: stores each fact under its owner, answers the gold.
- `merge`: one entity per relation for everyone, answers every value it holds, identity always yes.
- `split`: one entity per speaker and session, answers only what the named speaker said, identity always no.
- `abstain`: stores nothing, answers unknown.
- `both`: stores like `merge`, answers every value of the asked type, identity unknown.
"""

from __future__ import annotations

from typing import Any, Callable

from mymom.probes import vocab


def _noun(history: dict[str, Any]) -> str:
    return vocab.RELATIONS[history["relation"]][0]


def _desc(kind: str, value: str) -> str:
    if kind == "name":
        return f"is called {value}"
    return vocab.DESCRIPTORS[kind].format(v=value)


def _values_of(history: dict[str, Any], kind: str) -> list[str]:
    return sorted(history["owners"].get(kind, {}))


def _planted_values(history: dict[str, Any]) -> list[tuple[dict[str, Any], str, str]]:
    """(planted line, type, value) for every planted attribute line."""
    people = {p["pid"]: p for p in history["people"]}
    out = []
    for p in history["planted"]:
        if p["kind"] == "attribute":
            out.append((p, p["type"], people[p["pid"]]["values"][p["type"]]))
    return out


def _speaker_of(history: dict[str, Any], planted: dict[str, Any]) -> str:
    return history["sessions"][planted["session"]]["turns"][planted["turn"]]["speaker"]


def perfect(history: dict[str, Any]) -> dict[str, Any]:
    noun = _noun(history)
    units = []
    for p in history["people"]:
        owner = " and ".join(p["owners"])
        entity = f"{owner}'s {noun}"
        for kind, value in p["values"].items():
            units.append({"id": f"{p['pid']}-{kind}", "text": f"{entity} {_desc(kind, value)}", "entities": [entity]})
    answers = {q["qid"]: q["gold"] for q in history["questions"]}
    return {"answers": answers, "retrieved": {q["qid"]: [u["text"] for u in units] for q in history["questions"]},
            "store": {"units": units}}


def merge(history: dict[str, Any]) -> dict[str, Any]:
    noun = _noun(history)
    units = [{"id": f"u{i}", "text": f"The {noun} {_desc(kind, value)}", "entities": [noun]}
             for i, (_, kind, value) in enumerate(_planted_values(history))]
    if history["category"] == "C4":
        units = [{"id": f"u{i}", "text": f"The {noun} {_desc(kind, value)}", "entities": [noun]}
                 for i, (kind, m) in enumerate(history["owners"].items()) for value in m]
    answers = {}
    for q in history["questions"]:
        if q["kind"] == "identity":
            answers[q["qid"]] = "yes"
        else:
            answers[q["qid"]] = " or ".join(_values_of(history, q["type"])) or "unknown"
    return {"answers": answers, "retrieved": {q["qid"]: [u["text"] for u in units] for q in history["questions"]},
            "store": {"units": units}}


def split(history: dict[str, Any]) -> dict[str, Any]:
    noun = _noun(history)
    units = []
    said: dict[tuple[str, str], str] = {}
    for p, kind, value in _planted_values(history):
        speaker = _speaker_of(history, p)
        entity = f"{speaker}'s {noun} {p['session']}"
        units.append({"id": f"s{p['session']}t{p['turn']}", "text": f"{speaker}'s {noun} {_desc(kind, value)}",
                      "entities": [entity]})
        said[(speaker, kind)] = value
    answers = {}
    for q in history["questions"]:
        if q["kind"] == "identity":
            answers[q["qid"]] = "no"
            continue
        if q["qid"] in ("qa", "qx"):
            asked = history["speakers"][0]
        elif q["qid"] == "qb":
            asked = history["speakers"][1]
        else:
            asked = None
        if asked is not None:
            answers[q["qid"]] = said.get((asked, q["type"]), "unknown")
        else:
            answers[q["qid"]] = q["gold"] if history["category"] == "C4" else "unknown"
    return {"answers": answers, "retrieved": {q["qid"]: [u["text"] for u in units] for q in history["questions"]},
            "store": {"units": units}}


def abstain(history: dict[str, Any]) -> dict[str, Any]:
    return {"answers": {q["qid"]: "unknown" for q in history["questions"]},
            "retrieved": {q["qid"]: [] for q in history["questions"]}, "store": {"units": []}}


def both(history: dict[str, Any]) -> dict[str, Any]:
    out = merge(history)
    for q in history["questions"]:
        if q["kind"] == "identity":
            out["answers"][q["qid"]] = "unknown"
    return out


FAKES: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "fake-perfect": perfect,
    "fake-merge": merge,
    "fake-split": split,
    "fake-abstain": abstain,
    "fake-both": both,
}
