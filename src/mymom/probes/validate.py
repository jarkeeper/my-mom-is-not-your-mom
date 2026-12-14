"""The validator: a history is accepted only if its planted lines and filler obey the rules of docs/design.md 3.

Returns the list of reasons a history fails (empty when it passes). The same checks apply to code-written and
model-written filler.
"""

from __future__ import annotations

import datetime as dt
import re
from typing import Any

from mymom.probes import vocab

WORD = re.compile(r"[A-Za-z0-9']+")
ALL_NAMES = {n.lower() for n in vocab.SPEAKERS + vocab.PARTNERS}
ALL_VALUES = {v.lower() for values in vocab.VALUES.values() for v in values}


def _words(text: str) -> set[str]:
    out = set()
    for w in WORD.findall(text.lower()):
        out.add(w)
        if w.endswith("'s"):
            out.add(w[:-2])
    return out


def reasons(history: dict[str, Any]) -> list[str]:
    out: list[str] = []
    speakers = set(history["speakers"])
    planted = {(p["session"], p["turn"]): p["text"] for p in history["planted"]}
    values = [v for p in history["people"] for v in p["values"].values()]
    if len(values) != len(set(values)):
        out.append("planted values not unique")
    history_values = {v.lower() for v in values}

    texts = [t["text"] for s in history["sessions"] for t in s["turns"]]
    for text in planted.values():
        n = sum(1 for t in texts if t == text)
        if n != 1:
            out.append(f"planted line present {n} times")

    previous = None
    for s_index, session in enumerate(history["sessions"]):
        try:
            day = dt.date.fromisoformat(session["date"])
        except (KeyError, ValueError):
            out.append("session date does not parse")
            day = None
        if day is not None and previous is not None and day <= previous:
            out.append("session dates not increasing")
        previous = day or previous
        for t_index, turn in enumerate(session["turns"]):
            if turn.get("speaker") not in speakers:
                out.append("speaker label not one of the two speakers")
            if (s_index, t_index) in planted:
                if turn["text"] != planted[(s_index, t_index)]:
                    out.append("planted line altered")
                continue
            words = _words(turn["text"])
            if words & ALL_NAMES:
                out.append("filler names a person")
            if words & vocab.RELATIONAL_NOUNS:
                out.append("filler uses a relational noun")
            if words & (ALL_VALUES | history_values):
                out.append("filler carries an attribute value")
    return sorted(set(out))
