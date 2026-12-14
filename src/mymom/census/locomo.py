"""LoCoMo's ten conversations: "my" + relation turns, relations both speakers use, relative time in evidence.

A turn is one entry of `conversation["session_N"]`. Only a turn's `text` is read, never an image caption.
"""

from __future__ import annotations

import json
import random
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from mymom.census.relations import FREE_TEXT

SESSION = re.compile(r"session_\d+")
MY_WORD = re.compile(r"\bmy\s+([a-z]+)")

_UNIT = (
    r"(?:week|weekend|month|year|night|morning|evening|afternoon|summer|winter|spring|fall|autumn"
    r"|monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
)
# An expression that needs the day it was said to resolve to a date. Vague words (recently, lately, soon) are not.
RELATIVE_TIME = re.compile(
    r"\b(?:"
    r"yesterday|today|tonight|tomorrow"
    rf"|(?:last|next|this|past) {_UNIT}"
    r"|(?:last|next|past|few|couple of) (?:few )?(?:days|weeks|months|years)"
    r"|ago"
    r"|the (?:other|previous|next|following) (?:day|week|month|year|night|weekend)"
    r"|the (?:day|week|month|year|night|weekend) (?:before|after)"
    r")\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Turn:
    conversation: str
    dia_id: str
    speaker: str
    text: str


def load(path: Path) -> list[dict]:
    return json.loads(Path(path).read_text())


def turns(samples: Iterable[dict]) -> list[Turn]:
    out: list[Turn] = []
    for sample in samples:
        for key, value in sample["conversation"].items():
            if SESSION.fullmatch(key):
                for t in value:
                    out.append(Turn(sample["sample_id"], t["dia_id"], t["speaker"], t.get("text", "")))
    return out


def relation_phrases(text: str) -> list[tuple[str, str]]:
    """Every "my X" in the text where X is a relational noun: (the two-word phrase, the relation)."""
    out = []
    for match in MY_WORD.finditer(text.lower()):
        noun = match.group(1)
        if noun in FREE_TEXT:
            out.append((f"my {noun}", FREE_TEXT[noun]))
    return out


def hit_turns(all_turns: Sequence[Turn]) -> list[Turn]:
    return [t for t in all_turns if relation_phrases(t.text)]


def shared_relation_conversations(all_turns: Sequence[Turn]) -> tuple[int, int]:
    """(conversations where both speakers say "my" + the same relation, all conversations)."""
    speakers: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    conversations = {t.conversation for t in all_turns}
    for t in all_turns:
        for _, rel in relation_phrases(t.text):
            speakers[t.conversation][rel].add(t.speaker)
    shared = sum(1 for c in conversations if any(len(s) >= 2 for s in speakers[c].values()))
    return shared, len(conversations)


def evidence_ids(evidence: Iterable[str]) -> list[str]:
    """Evidence entries split into dialogue ids; one entry can hold several ("D1:3; D1:5")."""
    return [part for entry in evidence for part in re.split(r"[;,\s]+", entry.strip()) if part]


def relative_time_questions(samples: Iterable[dict], category: int = 2) -> tuple[int, int, list[str]]:
    """(questions of the category whose evidence turns hold a relative time expression, all of them,
    evidence ids that name no turn)."""
    hit = total = 0
    unknown: list[str] = []
    for sample in samples:
        by_id = {t.dia_id: t for t in turns([sample])}
        for qa in sample["qa"]:
            if qa.get("category") != category:
                continue
            total += 1
            texts = []
            for dia_id in evidence_ids(qa.get("evidence", [])):
                if dia_id in by_id:
                    texts.append(by_id[dia_id].text)
                else:
                    unknown.append(f"{sample['sample_id']}/{dia_id}")
            hit += any(RELATIVE_TIME.search(x) for x in texts)
    return hit, total, unknown


def stratified(pools: dict[str, list], k: int, rng: random.Random) -> list:
    """Up to k items drawn round robin across the pools (each shuffled), so every pool gives an equal share
    where it can and a small pool's shortfall is taken from the others."""
    queues = {name: rng.sample(items, len(items)) for name, items in sorted(pools.items())}
    out: list = []
    while len(out) < k and any(queues.values()):
        for name in sorted(queues):
            if queues[name] and len(out) < k:
                out.append(queues[name].pop())
    return out
