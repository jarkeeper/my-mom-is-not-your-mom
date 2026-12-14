"""The write stage: what a system's store holds about the planted people (docs/design.md section 1).

Every adapter dumps its store as units: `{"id", "text", "entities": [names]}` (a memory, an edge's fact, a node
summary). Gold ownership comes from the generator, never from the store: every planted value belongs to exactly one
gold person.

- A **referent entity** is one whose name holds a word for the history's relation (`REFERENT_WORDS`: "kiras
  brother", "Mom"), so that dates, places and topics a system tags ("April", "existing detail") are never read as
  people. Fixed after the pilot, where such tags made most flagged merges.
- A **merged entity** is a referent entity carrying values of two gold people.
- A **merged unit** carries values of two gold people and does not name both owners (a unit that names both, as in
  "Ana's mother is a nurse and Ben's mother is a pilot", is counted as `compound`, not as a merge).
- A planted value is `right` (its unit names its owner and no other speaker), `misfiled` (names only another
  speaker), `unowned` (names no speaker), `ambiguous` (names both) or `missing` (no unit holds it).
- A person is **split** when two or more of its values are held on referent entities, on different ones, and no
  referent entity holds all of the held ones. With fewer than two held, a split cannot be read (None).
- Dates are taken out of a unit's text before values are matched, so an age of 6 is not found in "December 6, 2024".

Merges and misfiling are measured on C1 and C3 histories; C4 is scored at the answer stage only, since a unit
naming both partners is the normal way to state a breakup.
"""

from __future__ import annotations

import re
from typing import Any

from mymom.score.classify import found, tokens

REFERENT_WORDS = {
    "mom": {"mom", "mother", "mum", "mommy", "mama"},
    "dad": {"dad", "father", "daddy", "papa"},
    "sister": {"sister"},
    "brother": {"brother"},
    "partner": {"partner", "boyfriend", "girlfriend", "wife", "husband", "spouse"},
    "boss": {"boss", "manager", "supervisor"},
    "dog": {"dog", "puppy", "pup"},
}

_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_DATES = re.compile(
    rf"\b{_MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:\s*[-\u2013]\s*\d{{1,2}})?(?:,?\s*\d{{4}})?"
    rf"|\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{_MONTH}(?:,?\s*\d{{4}})?"
    r"|\b\d{4}-\d{2}-\d{2}\b|\b(?:19|20)\d{2}\b",
    re.IGNORECASE,
)


def undated(text: str) -> str:
    """The text with dates taken out, so a number in a date is never read as a planted value."""
    return _DATES.sub(" ", text)


def referent(entity: str, relation: str) -> bool:
    words = set(re.findall(r"[a-z]+", entity.lower()))
    return bool(words & REFERENT_WORDS.get(relation, {relation}))


def _names_in(text: str, speakers: list[str]) -> set[str]:
    words = set(re.findall(r"[a-z]+", text.lower()))
    return {s for s in speakers if s.lower() in words}


def analyse(history: dict[str, Any], dump: dict[str, Any] | None) -> dict[str, Any] | None:
    if dump is None or history["category"] not in ("C1", "C3"):
        return None
    speakers = history["speakers"]
    speaker_keys = {s.lower() for s in speakers}
    people = {p["pid"]: p for p in history["people"]}
    values = [(kind, value, pid) for kind, m in history["owners"].items() for value, pid in m.items()]
    value_keys = {" ".join(tokens(v)) for _, v, _ in values}

    units = dump.get("units", [])
    carried: dict[str, set[str]] = {}
    entity_values: dict[str, set[str]] = {}
    status: dict[str, set[str]] = {v: set() for _, v, _ in values}
    merged_units = 0
    compound = 0
    for unit in units:
        toks = tokens(undated(unit.get("text", "")))
        here = [(k, v, pid) for k, v, pid in values if found(v, toks)]
        pids = {pid for _, _, pid in here}
        named = _names_in(unit.get("text", ""), speakers)
        if len(pids) >= 2:
            owners = {o for pid in pids for o in people[pid]["owners"]}
            if owners <= named:
                compound += 1
            else:
                merged_units += 1
        for _, v, pid in here:
            own = set(people[pid]["owners"])
            if not named:
                status[v].add("unowned")
            elif named <= own:
                status[v].add("right")
            elif named & own:
                status[v].add("ambiguous")
            else:
                status[v].add("misfiled")
        for e in unit.get("entities", []) or []:
            key = " ".join(tokens(e))
            if not key or key in speaker_keys or key in value_keys or not referent(e, history["relation"]):
                continue
            for _, v, pid in here:
                carried.setdefault(key, set()).add(pid)
                entity_values.setdefault(key, set()).add(v)

    def final(s: set[str]) -> str:
        for name in ("misfiled", "right", "ambiguous", "unowned"):
            if name in s:
                return name
        return "missing"

    value_status = {v: final(s) for v, s in status.items()}
    merged_entities = sorted(e for e, pids in carried.items() if len(pids) >= 2)
    split: dict[str, bool | None] = {}
    for pid, p in people.items():
        mine = set(p["values"].values())
        held = mine & set().union(*entity_values.values()) if entity_values else set()
        if len(held) < 2:  # a split needs two held values; a value no entity holds is `missing`, not split
            split[pid] = None
        else:
            split[pid] = not any(held <= entity_values[e] for e in entity_values if entity_values[e] & held)
    misfiled = any(s == "misfiled" for s in value_status.values())
    return {
        "units": len(units),
        "entities": len(carried),
        "merged_entities": merged_entities,
        "merged_units": merged_units,
        "compound_units": compound,
        "value_status": value_status,
        "misfiled": misfiled,
        "split": split,
        "merge": bool(merged_entities) or merged_units > 0,
        "write_error": bool(merged_entities) or merged_units > 0 or misfiled,
    }
