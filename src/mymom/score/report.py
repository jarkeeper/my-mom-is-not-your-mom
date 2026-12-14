"""From raw results to tables (docs/design.md section 7).

`rows` scores every (arm, history); `summary` aggregates by arm, category and wording; `paired` compares the
relative and explicit twins of each base history within an arm. Everything here is computed from files on disk, so
rebuilding the tables makes no call.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Iterable

from mymom import stats
from mymom.score import classify, store

ATTRIBUTE_QIDS = ("qa", "qb", "qx", "qn", "q_then", "q_now", "q_job")
MIN_CELL = 20


def retrieval_class(texts: list[str] | None, question: dict[str, Any], owners: dict[str, dict[str, str]]) -> str | None:
    if texts is None:
        return None
    toks = classify.tokens(" ".join(texts))
    gold = question["gold"]
    others = [v for v in owners.get(question["type"], {}) if v != gold]
    g = classify.found(gold, toks)
    o = any(classify.found(v, toks) for v in others)
    return {(True, True): "both", (True, False): "gold", (False, True): "other", (False, False): "neither"}[(g, o)]


def score_one(arm: str, history: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    answers = result.get("answers", {})
    retrieved = result.get("retrieved", {}) or {}
    classes: dict[str, str] = {}
    retrieval: dict[str, str | None] = {}
    for q in history["questions"]:
        answer = answers.get(q["qid"])
        if q["kind"] == "identity":
            classes[q["qid"]] = classify.identity(answer, q["gold"])
        else:
            classes[q["qid"]] = classify.attribute(answer, q, history["owners"])
            retrieval[q["qid"]] = retrieval_class(retrieved.get(q["qid"]), q, history["owners"])
    attr = [c for qid, c in classes.items() if qid in ATTRIBUTE_QIDS]
    return {
        "arm": arm,
        "id": history["id"],
        "base_id": history["base_id"],
        "category": history["category"],
        "wording": history["wording"],
        "classes": classes,
        "retrieval": retrieval,
        "xattr": any(classify.cross_attributed(c) for c in attr),
        "all_correct": all(c == "correct" for c in classes.values()),
        "failed": any(c == "failure" for c in classes.values()),
        "write": store.analyse(history, result.get("store")),
    }


def load_results(folder: Path) -> dict[str, dict[str, Any]]:
    out = {}
    for path in sorted(folder.glob("*.json")):
        if path.name.startswith("_"):
            continue
        record = json.loads(path.read_text())
        out[record["id"]] = record
    return out


def rows(histories: Iterable[dict[str, Any]], results: dict[str, dict[str, dict[str, Any]]]) -> list[dict[str, Any]]:
    out = []
    for h in histories:
        for arm, by_id in results.items():
            if h["id"] in by_id:
                out.append(score_one(arm, h, by_id[h["id"]]))
    return out


def _rate(k: int, n: int) -> dict[str, Any]:
    lo, hi = stats.wilson(k, n) if n else (None, None)
    return {"k": k, "n": n, "pct": stats.pct(k, n), "lo": lo, "hi": hi}


def summary(scored: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for r in scored:
        groups.setdefault((r["arm"], r["category"], r["wording"]), []).append(r)
    out = []
    for (arm, category, wording), rs in sorted(groups.items()):
        row: dict[str, Any] = {"arm": arm, "category": category, "wording": wording, "n": len(rs)}
        row["xattr"] = _rate(sum(r["xattr"] for r in rs), len(rs))
        row["all_correct"] = _rate(sum(r["all_correct"] for r in rs), len(rs))
        row["failed"] = sum(r["failed"] for r in rs)
        qids = sorted({q for r in rs for q in r["classes"]})
        for qid in qids:
            cls = [r["classes"][qid] for r in rs if qid in r["classes"]]
            counts: dict[str, int] = {}
            for c in cls:
                counts[c] = counts.get(c, 0) + 1
            row[f"q:{qid}"] = counts
            row[f"acc:{qid}"] = _rate(counts.get("correct", 0), len(cls))
        writes = [r["write"] for r in rs if r["write"] is not None]
        if writes:
            row["write_n"] = len(writes)
            row["write_merge"] = _rate(sum(w["merge"] for w in writes), len(writes))
            row["write_misfiled"] = _rate(sum(w["misfiled"] for w in writes), len(writes))
            row["write_error"] = _rate(sum(w["write_error"] for w in writes), len(writes))
            splits = [v for w in writes for v in w["split"].values() if v is not None]
            row["write_split"] = _rate(sum(splits), len(splits))
            statuses: dict[str, int] = {}
            for w in writes:
                for s in w["value_status"].values():
                    statuses[s] = statuses.get(s, 0) + 1
            row["value_status"] = statuses
        out.append(row)
    return out


OUTCOMES = {
    "xattr": lambda r: r["xattr"],
    "all_correct": lambda r: r["all_correct"],
    "qid_correct": lambda r: r["classes"].get("qid") == "correct",
    "write_error": lambda r: None if r["write"] is None else r["write"]["write_error"],
    "write_merge": lambda r: None if r["write"] is None else r["write"]["merge"],
}


def paired(scored: list[dict[str, Any]], resamples: int = 10_000) -> list[dict[str, Any]]:
    """Relative against explicit twin, per arm, category and outcome: rates, discordant counts, McNemar, bootstrap."""
    by: dict[tuple[str, str, str], dict[str, dict[str, Any]]] = {}
    for r in scored:
        by.setdefault((r["arm"], r["category"], r["base_id"]), {})[r["wording"]] = r
    out = []
    keys = sorted({(arm, cat) for arm, cat, _ in by})
    for arm, cat in keys:
        pairs = [v for (a, c, _), v in sorted(by.items()) if a == arm and c == cat and len(v) == 2]
        for name, f in OUTCOMES.items():
            values = [(f(p["relative"]), f(p["explicit"])) for p in pairs]
            values = [(bool(x), bool(y)) for x, y in values if x is not None and y is not None]
            if not values:
                continue
            n = len(values)
            b = sum(1 for x, y in values if x and not y)
            c = sum(1 for x, y in values if y and not x)
            rel = sum(x for x, _ in values)
            exp = sum(y for _, y in values)

            def diff(units: list[tuple[bool, bool]]) -> float:
                return (sum(x for x, _ in units) - sum(y for _, y in units)) / len(units)

            est, lo, hi = stats.paired_bootstrap(values, diff, resamples=resamples)
            out.append({
                "arm": arm, "category": cat, "outcome": name, "pairs": n,
                "relative": rel, "explicit": exp, "diff": est, "lo": lo, "hi": hi,
                "b_rel_only": b, "c_exp_only": c, "p": stats.mcnemar_exact(b, c),
            })
    return out


def _fmt_rate(rate: dict[str, Any]) -> str:
    if rate["n"] < MIN_CELL:
        return f"{rate['k']}/{rate['n']}"
    return f"{rate['k']}/{rate['n']} ({rate['pct']}%, {100 * rate['lo']:.1f} to {100 * rate['hi']:.1f})"


def markdown(summ: list[dict[str, Any]], pair: list[dict[str, Any]]) -> str:
    lines = ["# Tables", "", "Rebuilt from cached outputs. Cells under 20 histories show counts only.", "",
             "## By arm, category and wording", "",
             "| Arm | Category | Wording | Histories | Cross-attribution | All correct | Write error | Write merge | Split |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in summ:
        write = [_fmt_rate(r[k]) if k in r else "" for k in ("write_error", "write_merge", "write_split")]
        lines.append(f"| {r['arm']} | {r['category']} | {r['wording']} | {r['n']} | {_fmt_rate(r['xattr'])} | "
                     f"{_fmt_rate(r['all_correct'])} | {' | '.join(write)} |")
    lines += ["", "## Relative against explicit twin", "",
              "Diff is relative minus explicit, in percentage points, with a 95% bootstrap interval over base "
              "histories. b: only the relative twin has the outcome; c: only the explicit twin.", "",
              "| Arm | Category | Outcome | Pairs | Relative | Explicit | Diff | b | c | McNemar p |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for p in pair:
        if p["pairs"] < MIN_CELL:
            d = f"{100 * p['diff']:+.1f}"
        else:
            d = f"{100 * p['diff']:+.1f} ({100 * p['lo']:+.1f} to {100 * p['hi']:+.1f})"
        lines.append(f"| {p['arm']} | {p['category']} | {p['outcome']} | {p['pairs']} | {p['relative']} | "
                     f"{p['explicit']} | {d} | {p['b_rel_only']} | {p['c_exp_only']} | {p['p']:.4g} |")
    return "\n".join(lines) + "\n"


def write_tables(folder: Path, scored: list[dict[str, Any]], resamples: int = 10_000) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    summ = summary(scored)
    pair = paired(scored, resamples=resamples)
    with open(folder / "scored.jsonl", "w") as f:
        for r in scored:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    with open(folder / "paired.csv", "w", newline="") as f:
        if pair:
            w = csv.DictWriter(f, fieldnames=list(pair[0]))
            w.writeheader()
            w.writerows(pair)
    (folder / "summary.json").write_text(json.dumps(summ, indent=1, sort_keys=True) + "\n")
    (folder / "tables.md").write_text(markdown(summ, pair))
