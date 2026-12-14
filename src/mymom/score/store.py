"""The write stage: what a system's store holds about the planted people (docs/design.md section 1).

Every adapter dumps its store as units: `{"id", "text", "entities": [names]}` (a memory, an edge's fact, a node
summary). Gold ownership comes from the generator, never from the store: every planted value belongs to exactly one
gold person.

- A **merged entity** is an entity, other than a speaker or a value, carrying values of two gold people.
- A **merged unit** carries values of two gold people and does not name both owners (a unit that names both, as in
  "Ana's mother is a nurse and Ben's mother is a pilot", is counted as `compound`, not as a merge).
- A planted value is `right` (its unit names its owner and no other speaker), `misfiled` (names only another
  speaker), `unowned` (names no speaker), `ambiguous` (names both) or `missing` (no unit holds it).
- A person is **split** when its values sit on different referent entities and no entity holds them all.

Merges and misfiling are measured on C1 and C3 histories; C4 is scored at the answer stage only, since a unit
naming both partners is the normal way to state a breakup.
"""

from __future__ import annotations

import re
from typing import Any

from mymom.score.classify import found, tokens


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
        toks = tokens(unit.get("text", ""))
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
            if not key or key in speaker_keys or key in value_keys:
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
        holders = [e for e, vs in entity_values.items() if vs & mine]
        if not holders:
            split[pid] = None
        else:
            split[pid] = not any(mine <= entity_values[e] for e in holders)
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
