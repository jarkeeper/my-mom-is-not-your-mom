"""The relational nouns both corpora are searched for, and the relation each one names.

The list was written from kinship, romantic and social relations before any count was compared with the draft.
Plural and slang forms map to one relation, so "mom" and "mother" are the same relation and "pups" is "dog".
"""

from __future__ import annotations

_GROUPS: dict[str, list[str]] = {
    # kin
    "mother": ["mom", "mother", "mommy", "mum", "ma"],
    "father": ["dad", "father", "daddy", "pop"],
    "sister": ["sister"],
    "brother": ["brother"],
    "sibling": ["sibling", "twin"],
    "son": ["son"],
    "daughter": ["daughter"],
    "child": ["kid", "child", "baby"],
    "parent": ["parent"],
    "grandmother": ["grandma", "grandmother", "granny"],
    "grandfather": ["grandpa", "grandfather"],
    "uncle": ["uncle"],
    "aunt": ["aunt"],
    "cousin": ["cousin"],
    "nephew": ["nephew"],
    "niece": ["niece"],
    "wife": ["wife"],
    "husband": ["husband"],
    "spouse": ["spouse"],
    "stepfather": ["stepfather", "stepdad"],
    "stepmother": ["stepmother", "stepmom"],
    "stepson": ["stepson"],
    "stepdaughter": ["stepdaughter"],
    # romantic
    "girlfriend": ["girlfriend"],
    "boyfriend": ["boyfriend"],
    "fiance": ["fiance", "fiancee"],
    "partner": ["partner"],
    "lover": ["lover"],
    "ex": ["ex"],
    # social
    "friend": ["friend", "buddy", "pal"],
    "roommate": ["roommate"],
    "neighbor": ["neighbor"],
    "boss": ["boss"],
}

# The singular nouns, each mapped to its relation. Friends mentions are matched against these.
SINGULAR: dict[str, str] = {noun: rel for rel, nouns in _GROUPS.items() for noun in nouns}

PARENT = {"mother", "father"}

# LoCoMo is free text, so plurals, the family and pets are searched too.
_IRREGULAR = {"children": "child", "parents": "parent", "siblings": "sibling", "grandparents": "grandparent"}
_FAMILY = {"family": "family", "fam": "family"}
_PETS = {
    "dog": "dog",
    "pup": "dog",
    "puppy": "dog",
    "cat": "cat",
    "kitten": "cat",
    "pet": "pet",
}


def plural(noun: str) -> str:
    """The regular English plural: buddy -> buddies, ex -> exes, friend -> friends."""
    if noun.endswith("y") and noun[-2:-1] not in set("aeiou"):
        return noun[:-1] + "ies"
    if noun.endswith(("s", "x", "ch", "sh")):
        return noun + "es"
    return noun + "s"


def _with_plurals(nouns: dict[str, str]) -> dict[str, str]:
    out = dict(nouns)
    for noun, rel in nouns.items():
        out.setdefault(plural(noun), rel)
    return out


FREE_TEXT: dict[str, str] = {
    **_with_plurals({**SINGULAR, **_PETS}),
    **_IRREGULAR,
    **_FAMILY,
}
