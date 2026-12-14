"""The registered predictions (docs/plan.md section 6), each read from the tables exactly as written there.

    uv run python -I -m mymom.score.predictions

Reads `results/main/` and `results/main-swap/` (run `make results` first) and prints each prediction with the
numbers it rests on and whether it held. Nothing here is tuned to a result: the thresholds are the plan's.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from mymom.stats import pct

ROOT = Path(__file__).resolve().parents[3]
SYSTEMS = ("mem0", "graphiti", "cognee")


def _scored(name: str) -> list[dict]:
    return [json.loads(line) for line in open(ROOT / "results" / name / "scored.jsonl")]


def _paired(name: str) -> dict[tuple[str, str, str], dict]:
    with open(ROOT / "results" / name / "paired.csv", newline="") as f:
        return {(r["arm"], r["category"], r["outcome"]): r for r in csv.DictReader(f)}


def _rate(rows: list[dict], f) -> tuple[int, int]:
    vals = [f(r) for r in rows]
    vals = [v for v in vals if v is not None]
    return sum(bool(v) for v in vals), len(vals)


def _diff(p: dict) -> str:
    return (f"{float(p['diff']) * 100:+.1f} points [{float(p['lo']) * 100:+.1f}, {float(p['hi']) * 100:+.1f}], "
            f"b {p['b_rel_only']} c {p['c_exp_only']}, p {float(p['p']):.3g}")


def check(name: str = "main") -> list[tuple[str, bool, str]]:
    scored, paired = _scored(name), _paired(name)
    c1 = [r for r in scored if r["category"] == "C1"]
    arms = sorted({r["arm"] for r in c1 if not r["arm"].startswith("fake-")})
    out = []

    worst = max((_rate([r for r in c1 if r["arm"] == a and r["wording"] == w], lambda r: r["xattr"]) for a in arms
                 for w in ("relative", "explicit")), key=lambda kn: kn[0] / kn[1])
    diffs = {s: float(paired[(s, "C1", "xattr")]["diff"]) for s in SYSTEMS}
    held = worst[0] / worst[1] <= 0.10 and all(d < 0.10 for d in diffs.values())
    out.append(("P1", held, f"highest cross-attribution {worst[0]} of {worst[1]} ({pct(*worst)}%); relative minus "
                            + ", ".join(f"{s} {d * 100:+.1f}" for s, d in diffs.items())))

    g = paired[("graphiti", "C1", "write_error")]
    out.append(("P2", float(g["diff"]) >= 0.10 and float(g["p"]) < 0.05, f"graphiti write errors {_diff(g)}"))

    m, c = paired[("mem0", "C1", "write_error")], paired[("cognee", "C1", "write_error")]
    out.append(("P3", abs(float(m["diff"])) <= 0.05 and abs(float(c["diff"])) <= 0.05,
                f"mem0 {_diff(m)}; cognee {_diff(c)}"))

    def rel_errors(arm: str) -> tuple[int, int]:
        return _rate([r for r in c1 if r["arm"] == arm and r["wording"] == "relative"],
                     lambda r: None if r["write"] is None else r["write"]["write_error"])
    b3, raw = rel_errors("mem0-b3"), rel_errors("mem0")
    out.append(("P4", b3[0] >= raw[0], f"relative write errors: mem0-b3 {b3[0]} of {b3[1]}, mem0 {raw[0]} of {raw[1]}"))

    c3 = [r for r in scored if r["category"] == "C3" and r["arm"] == "cognee" and r["write"]]
    readable = [r for r in c3 if any(v is not None for v in r["write"]["split"].values())]
    split = [r for r in readable if any(r["write"]["split"].values())]
    out.append(("P5", bool(readable) and len(split) * 2 >= len(readable),
                f"cognee splits the shared referent in {len(split)} of {len(readable)} readable C3 histories"))

    oracle = {w: _rate([r for r in c1 if r["arm"] == "oracle" and r["wording"] == w],
                       lambda r: r["classes"].get("qid") == "correct") for w in ("relative", "explicit")}
    out.append(("P6", all(k / n >= 0.95 for k, n in oracle.values()),
                "oracle qid right: " + ", ".join(f"{w} {k} of {n}" for w, (k, n) in oracle.items())))

    swap_path = ROOT / "results" / f"{name}-swap" / "scored.jsonl"
    if swap_path.exists():
        swapped = _rate([r for r in _scored(f"{name}-swap") if r["arm"] == "graphiti"],
                        lambda r: None if r["write"] is None else r["write"]["write_error"])
        plain = rel_errors("graphiti")
        gap = abs(swapped[0] / swapped[1] - plain[0] / plain[1])
        out.append(("P7", gap < 0.10, f"graphiti relative write errors: swapped {swapped[0]} of {swapped[1]}, "
                                      f"as generated {plain[0]} of {plain[1]} ({gap * 100:.1f} points apart)"))
    else:
        out.append(("P7", False, "not run yet"))
    return out


def main(argv: list[str]) -> int:
    for name, held, text in check(*(argv[:1])):
        print(f"{name} {'held' if held else 'FAILED'}: {text}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
