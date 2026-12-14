"""Run-to-run noise (docs/plan.md section 5.2): the replicate set against the same histories in the main run.

    uv run python -I -m mymom.score.controls [<main set>]

Reads `results/<main>/scored.jsonl` and `results/<main>-rep/scored.jsonl` (run `make results` first). For each
system and outcome: on how many histories the two independent runs disagree, and the relative minus explicit
effect measured on the same pairs in each run.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from mymom.score.report import OUTCOMES
from mymom.stats import pct

ROOT = Path(__file__).resolve().parents[3]


def _scored(name: str) -> dict[tuple[str, str], dict]:
    return {(r["arm"], r["id"]): r for r in map(json.loads, open(ROOT / "results" / name / "scored.jsonl"))}


def _effect(rows: list[dict], f) -> tuple[int, int, int]:
    """Pairs with a value in both wordings, and how many are true in each wording."""
    by: dict[str, dict[str, bool]] = {}
    for r in rows:
        v = f(r)
        if v is not None:
            by.setdefault(r["base_id"], {})[r["wording"]] = bool(v)
    pairs = [p for p in by.values() if len(p) == 2]
    return len(pairs), sum(p["relative"] for p in pairs), sum(p["explicit"] for p in pairs)


def report(main: str = "main") -> str:
    first, again = _scored(main), _scored(f"{main}-rep")
    lines = ["| arm | outcome | histories | changed | first run: rel, exp of pairs | replicate: rel, exp of pairs |",
             "| --- | --- | ---: | ---: | --- | --- |"]
    for arm in sorted({a for a, _ in again}):
        keys = [k for k in again if k[0] == arm and k in first]
        for name in ("xattr", "write_error", "all_correct"):
            f = OUTCOMES[name]
            both = [(f(first[k]), f(again[k])) for k in keys]
            both = [(x, y) for x, y in both if x is not None and y is not None]
            changed = sum(bool(x) != bool(y) for x, y in both)
            n1, r1, e1 = _effect([first[k] for k in keys], f)
            n2, r2, e2 = _effect([again[k] for k in keys], f)
            lines.append(f"| {arm} | {name} | {len(both)} | {changed} ({pct(changed, len(both))}%) | "
                         f"{r1}, {e1} of {n1} | {r2}, {e2} of {n2} |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(report(*sys.argv[1:2]))
