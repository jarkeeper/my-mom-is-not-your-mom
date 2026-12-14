"""Rebuild every table from the raw results on disk; makes no model call.

    uv run python -I -m mymom.score [<set> ...]

With no set, every set under `results/raw/` is scored. Writes `results/<set>/` (tables.md, summary.json,
paired.csv, scored.jsonl).
"""

from __future__ import annotations

import sys
from pathlib import Path

from mymom.probes.__main__ import load
from mymom.score import report

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "results" / "raw"


def score_set(name: str) -> Path:
    histories = load(name)
    results = {arm.name: report.load_results(arm) for arm in sorted((RAW / name).iterdir()) if arm.is_dir()}
    scored = report.rows(histories, results)
    out = ROOT / "results" / name
    report.write_tables(out, scored)
    return out


def main(argv: list[str]) -> int:
    names = argv or sorted(p.name for p in RAW.iterdir() if p.is_dir()) if RAW.exists() else argv
    for name in names:
        print(f"{name}: tables in {score_set(name).relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
