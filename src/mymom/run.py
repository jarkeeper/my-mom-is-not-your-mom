"""Run one arm over a frozen probe set.

    uv run python -I -m mymom.run <set> <arm> [--category C1] [--wording relative] [--limit N] [--workers N]

Each history runs in a fresh worker process (no state is shared between histories) and its result is written to
`results/raw/<set>/<arm>/<history id>.json`; a history with a result already is skipped, so a run resumes where it
stopped. A history whose run raised is written with every answer `null` and the error, so it is scored as a
failure, never as a wrong answer. Paid arms need the proxy running (`mymom.proxy`).
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import importlib.metadata as md
import json
import multiprocessing as mp
import os
import sys
import time
import traceback
from pathlib import Path
from typing import Any, Callable

from mymom.probes.__main__ import load

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "results" / "raw"
PAID = {"b1-long", "b2-retrieval", "oracle", "mem0", "mem0-b3", "graphiti", "cognee"}
PACKAGES = ("mem0ai", "graphiti-core", "cognee", "openai")


def arm_function(arm: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    if arm.startswith("fake-"):
        from mymom.systems.fakes import FAKES

        return FAKES[arm]
    from mymom.systems import adapters, baselines

    return {
        "b1-long": baselines.long_context,
        "b2-retrieval": baselines.raw_retrieval,
        "oracle": baselines.oracle,
        "mem0": adapters.mem0,
        "mem0-b3": lambda h: adapters.mem0(baselines.speaker_keyed(h), arm="mem0-b3"),
        "graphiti": adapters.graphiti,
        "cognee": adapters.cognee,
    }[arm]


def run_one(arm: str, history: dict[str, Any]) -> dict[str, Any]:
    start = time.time()
    try:
        out = arm_function(arm)(history)
        error = None
    except Exception:
        out = {"answers": {q["qid"]: None for q in history["questions"]}, "retrieved": {}, "store": None}
        error = traceback.format_exc(limit=6)
    out.update({"id": history["id"], "arm": arm, "error": error, "seconds": round(time.time() - start, 2)})
    return out


def versions() -> dict[str, str]:
    out = {}
    for p in PACKAGES:
        try:
            out[p] = md.version(p)
        except md.PackageNotFoundError:
            pass
    return out


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="mymom.run")
    p.add_argument("set")
    p.add_argument("arm")
    p.add_argument("--category")
    p.add_argument("--wording")
    p.add_argument("--limit", type=int)
    p.add_argument("--ids", help="a file with one history id a line")
    p.add_argument("--workers", type=int, default=4)
    a = p.parse_args(argv)
    os.environ["MYMOM_SET"] = a.set  # read by the workers: each set's stores live in their own folder

    histories = load(a.set)
    if a.category:
        histories = [h for h in histories if h["category"] == a.category]
    if a.wording:
        histories = [h for h in histories if h["wording"] == a.wording]
    if a.ids:
        wanted = set(Path(a.ids).read_text().split())
        histories = [h for h in histories if h["id"] in wanted]
    if a.limit:
        histories = histories[: a.limit]
    out_dir = RAW / a.set / a.arm
    out_dir.mkdir(parents=True, exist_ok=True)
    todo = [h for h in histories if not (out_dir / f"{h['id']}.json").exists()]
    meta = {"arm": a.arm, "set": a.set, "versions": versions(), "date": dt.date.today().isoformat()}
    if a.arm in PAID:
        meta["models"] = json.loads((ROOT / "config" / "models.json").read_text())
    (out_dir / "_meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
    print(f"{a.arm} on {a.set}: {len(todo)} to run, {len(histories) - len(todo)} done", flush=True)

    failures = 0
    ctx = mp.get_context("spawn")
    with cf.ProcessPoolExecutor(max_workers=a.workers, mp_context=ctx, max_tasks_per_child=1) as pool:
        futures = {pool.submit(run_one, a.arm, h): h for h in todo}
        for n, f in enumerate(cf.as_completed(futures), 1):
            h = futures[f]
            try:
                result = f.result()
            except Exception:
                result = {"id": h["id"], "arm": a.arm, "answers": {q["qid"]: None for q in h["questions"]},
                          "retrieved": {}, "store": None, "error": traceback.format_exc(limit=4)}
            failures += result.get("error") is not None
            (out_dir / f"{h['id']}.json").write_text(json.dumps(result, sort_keys=True) + "\n")
            if n % 10 == 0 or n == len(todo):
                print(f"  {n}/{len(todo)} done, {failures} failed", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
