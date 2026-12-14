"""The LoCoMo pattern check: a labelling sheet of hits and non-hits, and precision and recall once labelled.

The committed sheet holds ids and the two-word "my X" phrase only. Turn text goes to a private copy that git
ignores, because LoCoMo is never redistributed.

Labels: on a hit row, y when a matched phrase refers to a specific person or animal standing in that relation to
the speaker, n otherwise. On a non-hit row, y when the turn has such a reference that the pattern missed, n
otherwise. A turn is the unit, so a hit row is right when any of its phrases is right.
"""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from mymom.census import locomo
from mymom.stats import wilson

SEED = 20261213
PER_SAMPLE = 100
COLUMNS = ["id", "sample", "conversation", "dia_id", "matched_span", "label"]
YES = {"y", "yes", "1", "true"}
NO = {"n", "no", "0", "false"}


def draw(all_turns: Sequence[locomo.Turn], seed: int = SEED, k: int = PER_SAMPLE) -> list[dict]:
    rng = random.Random(seed)
    hits: dict[str, list] = {}
    misses: dict[str, list] = {}
    for t in all_turns:
        target = hits if locomo.relation_phrases(t.text) else misses
        target.setdefault(t.conversation, []).append(t)
    rows = []
    for sample, pools in (("hit", hits), ("nonhit", misses)):
        for t in locomo.stratified(pools, k, rng):
            spans = "; ".join(p for p, _ in locomo.relation_phrases(t.text)) if sample == "hit" else ""
            rows.append(
                {"sample": sample, "conversation": t.conversation, "dia_id": t.dia_id, "matched_span": spans,
                 "label": "", "turn_text": t.text}
            )
    for i, row in enumerate(rows, 1):
        row["id"] = i
    return rows


def has_labels(path: Path) -> bool:
    if not path.exists():
        return False
    with path.open(newline="") as f:
        return any((row.get("label") or "").strip() for row in csv.DictReader(f))


def write(rows: list[dict], public: Path, private: Path) -> None:
    for path, columns in ((public, COLUMNS), (private, COLUMNS + ["turn_text"])):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


@dataclass(frozen=True)
class Estimate:
    precision: tuple[int, int, float, float]  # right, labelled, Wilson low, Wilson high
    missed: tuple[int, int, float, float]  # turns with a missed reference, labelled, Wilson low, high
    recall: tuple[float, float, float] | None  # point, low, high; None until both samples have labels


def estimate(rows: Sequence[dict], hit_turns: int, nonhit_turns: int) -> Estimate | None:
    """Precision from the hit sample; recall as hits right over hits right plus estimated misses, scaled to the
    whole corpus. The recall interval plugs in the Wilson bounds of both rates (a conservative bound)."""
    labelled = {"hit": [0, 0], "nonhit": [0, 0]}
    for row in rows:
        value = (row.get("label") or "").strip().lower()
        if value in YES or value in NO:
            labelled[row["sample"]][1] += 1
            labelled[row["sample"]][0] += value in YES
        elif value:
            raise ValueError(f"row {row.get('id')}: label {value!r} is not y or n")
    (right, n_hit), (missed, n_non) = labelled["hit"], labelled["nonhit"]
    if n_hit == 0 and n_non == 0:
        return None
    p = (right, n_hit, *wilson(right, n_hit))
    m = (missed, n_non, *wilson(missed, n_non))
    recall = None
    if n_hit and n_non:

        def r(prec: float, miss: float) -> float:
            found = prec * hit_turns
            total = found + miss * nonhit_turns
            return found / total if total else 0.0

        recall = (r(right / n_hit, missed / n_non), r(p[2], m[3]), r(p[3], m[2]))
    return Estimate(p, m, recall)


def read(path: Path) -> list[dict]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))
