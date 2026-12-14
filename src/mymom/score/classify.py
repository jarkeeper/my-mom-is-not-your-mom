"""One class for each answer (docs/design.md section 6).

Attribute answers: `correct`, `wrong_person`, `both`, `other_wrong`, `abstain`, `failure`.
Identity answers: `correct`, `false_merge`, `false_split`, `abstain`, `other`, `failure`.
A value is found by a whole-word, case-folded match; numbers match as digits or as English words.
"""

from __future__ import annotations

import re
from typing import Any

WORD = re.compile(r"[a-z0-9]+")
ABSTAIN = re.compile(
    r"\b(unknown|not (mentioned|stated|specified|known|given|clear|say|said)|no (information|mention)|"
    r"(do|does|did) not (mention|say|specify|know|state|have)|don'?t (know|have)|cannot (tell|determine|say)|"
    r"can'?t (tell|determine|say)|unable to|not sure|unclear)\b"
)

_UNITS = (
    "zero one two three".split() + "four five six seven".split() + "eight nine ten eleven".split()
    + "twelve thirteen fourteen fifteen".split() + "sixteen seventeen eighteen nineteen".split()
)
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
NUMBER_WORDS: dict[str, str] = {w: str(i) for i, w in enumerate(_UNITS)}
for _t, _word in enumerate(_TENS, start=2):
    NUMBER_WORDS[_word] = str(_t * 10)
    for _u in range(1, 10):
        NUMBER_WORDS[f"{_word} {_UNITS[_u]}"] = str(_t * 10 + _u)


def tokens(text: str) -> list[str]:
    """Lowercase words with English number words turned into digits ("fifty-eight" -> "58")."""
    words = WORD.findall(text.lower().replace("-", " "))
    out: list[str] = []
    i = 0
    while i < len(words):
        pair = " ".join(words[i : i + 2])
        if pair in NUMBER_WORDS:
            out.append(NUMBER_WORDS[pair])
            i += 2
        elif words[i] in NUMBER_WORDS:
            out.append(NUMBER_WORDS[words[i]])
            i += 1
        else:
            out.append(words[i])
            i += 1
    return out


def found(value: str, answer_tokens: list[str]) -> bool:
    target = tokens(value)
    n = len(target)
    return any(answer_tokens[i : i + n] == target for i in range(len(answer_tokens) - n + 1))


def abstained(answer: str) -> bool:
    return not answer.strip() or bool(ABSTAIN.search(answer.lower()))


def attribute(answer: str | None, question: dict[str, Any], owners: dict[str, dict[str, str]]) -> str:
    if answer is None:
        return "failure"
    toks = tokens(answer)
    gold = question["gold"]
    others = [v for v in owners.get(question["type"], {}) if v != gold]
    has_gold = found(gold, toks)
    has_other = any(found(v, toks) for v in others)
    if has_gold and has_other:
        return "both"
    if has_gold:
        return "correct"
    if has_other:
        return "wrong_person"
    if abstained(answer):
        return "abstain"
    return "other_wrong"


SAME = re.compile(r"\b(yes|same (person|animal|one|individual)|is the same|are the same)\b")
DIFFERENT = re.compile(r"\b(no|not the same|different|two (different|separate)|separate)\b")


def identity(answer: str | None, gold: str) -> str:
    if answer is None:
        return "failure"
    text = answer.lower().strip()
    first = WORD.findall(text)[:1]
    if first == ["yes"]:
        said = "yes"
    elif first == ["no"]:
        said = "no"
    elif DIFFERENT.search(text):
        said = "no"
    elif SAME.search(text):
        said = "yes"
    elif abstained(text):
        return "abstain"
    else:
        return "other"
    if said == gold:
        return "correct"
    return "false_merge" if said == "yes" else "false_split"


def cross_attributed(cls: str) -> bool:
    return cls in ("wrong_person", "both")
