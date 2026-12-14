"""The Friends character-identification annotations: mentions, pronoun shares, "my" + relation pairs.

A mention is one entry `[start, end, label, ...]` of an utterance's `character_entities`, with token offsets into
the sentence of the same index in `tokens`. Its text is those tokens joined by spaces and lowercased.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from math import comb
from pathlib import Path
from typing import Callable, Hashable, Iterable, Sequence

from mymom.census.relations import PARENT, SINGULAR

FIRST_SINGULAR = frozenset({"i", "me", "my", "mine", "myself"})
SECOND = frozenset({"you", "your", "yours", "yourself", "yourselves", "ya"})
FIRST_PLURAL = frozenset({"we", "us", "our", "ours", "ourselves"})


@dataclass(frozen=True)
class Mention:
    text: str
    prev: str  # the token before the span in the same sentence, lowercased; "" at the start
    labels: tuple[str, ...]
    speakers: tuple[str, ...]
    episode: str


def mentions_of(season: dict) -> list[Mention]:
    out: list[Mention] = []
    for episode in season["episodes"]:
        for scene in episode["scenes"]:
            for utterance in scene["utterances"]:
                sentences = utterance["tokens"]
                for index, entities in enumerate(utterance.get("character_entities") or []):
                    tokens = sentences[index]
                    for start, end, *labels in entities:
                        out.append(
                            Mention(
                                text=" ".join(tokens[start:end]).lower(),
                                prev=tokens[start - 1].lower() if start > 0 else "",
                                labels=tuple(labels),
                                speakers=tuple(utterance["speakers"]),
                                episode=episode["episode_id"],
                            )
                        )
    return out


def load(paths: Iterable[Path]) -> list[Mention]:
    out: list[Mention] = []
    for path in paths:
        out.extend(mentions_of(json.loads(Path(path).read_text())))
    return out


def person(text: str) -> str | None:
    """'1s', '2' or '1p' when the whole mention is a pronoun of that person, else None."""
    if text in FIRST_SINGULAR:
        return "1s"
    if text in SECOND:
        return "2"
    if text in FIRST_PLURAL:
        return "1p"
    return None


def one_named(labels: Sequence[str]) -> bool:
    """One gold referent that is a character, not #GENERAL#, #OTHER# or #ALL#."""
    return len(labels) == 1 and not labels[0].startswith("#")


def person_counts(mentions: Sequence[Mention]) -> Counter:
    return Counter(person(m.text) for m in mentions)


def speaker_reference(mentions: Sequence[Mention]) -> tuple[int, int]:
    """First person singular mentions in a one-speaker utterance with one named referent: (the speaker, all)."""
    pool = [m for m in mentions if person(m.text) == "1s" and len(m.speakers) == 1 and one_named(m.labels)]
    return sum(m.labels[0] == m.speakers[0] for m in pool), len(pool)


def my_relation(mentions: Sequence[Mention]) -> list[Mention]:
    """Mentions whose whole span is one relational noun right after "my", with one named referent."""
    return [m for m in mentions if m.prev == "my" and m.text in SINGULAR and one_named(m.labels)]


def pairs(items: Sequence[Mention], key: Callable[[Mention], Hashable]) -> tuple[int, int]:
    """(pairs with the same key, of them the pairs with the same referent): sums of C(n, 2) over groups."""
    by_key = Counter(key(m) for m in items)
    by_key_and_referent = Counter((key(m), m.labels) for m in items)
    return sum(comb(n, 2) for n in by_key.values()), sum(comb(n, 2) for n in by_key_and_referent.values())


def phrase(m: Mention) -> tuple:
    return (m.text,)


def speaker_phrase(m: Mention) -> tuple:
    return (m.speakers, m.text)


def speaker_phrase_episode(m: Mention) -> tuple:
    return (m.speakers, m.text, m.episode)


def relation(m: Mention) -> tuple:
    return (SINGULAR[m.text],)


def speaker_relation(m: Mention) -> tuple:
    return (m.speakers, SINGULAR[m.text])


def parent_terms(items: Sequence[Mention]) -> list[Mention]:
    return [m for m in items if SINGULAR[m.text] in PARENT]
