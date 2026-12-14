"""The owner's check of the scorer (verification 5): 100 scored answers, labelled by hand, blind to arm and wording.

    uv run python -I -m mymom.score.labels draw <set>     # writes the sheet and its key
    uv run python -I -m mymom.score.labels agree <set>    # the scorer against the sheet's labels (Codex's consensus)
    uv run python -I -m mymom.score.labels sheet <set>    # a blank copy for the owner: answers-<set>-owner.csv
    uv run python -I -m mymom.score.labels agree <set> owner   # the owner against the scorer and against Codex

`draw` takes every answer of every arm on the set, scores it, and draws 50 the scorer calls wrong and 50 it calls
correct with seed 20261213 (errors oversampled to half the sheet). The sheet (`data/labels/answers-<set>.csv`)
shows the question, the right answer, the other person's value of the same kind and the answer; nothing about
the arm, the wording or the scorer's class. Its key (`data/labels/private/answers-<set>-key.json`, not in git,
drawn again identically from the seed) holds those. The labeller fills the `label` column with one of: correct,
wrong_person, both, other_wrong, abstain (for a yes or no question: correct, false_merge, false_split, abstain,
other).

The sheet's own label column holds the consensus of three blind Codex runs. The owner labels a blank copy
(`sheet`), made from the same rows with the label column emptied, so the owner never sees Codex's labels or the
scorer's class while labelling.
"""

from __future__ import annotations

import csv
import json
import random
import sys
from pathlib import Path

from mymom.probes.__main__ import load
from mymom.score import classify, report
from mymom.stats import pct, wilson

ROOT = Path(__file__).resolve().parents[3]
LABELS = ROOT / "data" / "labels"
SEED = 20261213
FIELDS = ["item", "question", "right_answer", "other_value", "answer", "label"]


def items(name: str) -> list[dict]:
    histories = {h["id"]: h for h in load(name)}
    out = []
    for folder in sorted((ROOT / "results" / "raw" / name).iterdir()):
        if not folder.is_dir() or folder.name.startswith("fake-"):
            continue
        for hid, result in report.load_results(folder).items():
            h = histories[hid]
            for q in h["questions"]:
                answer = (result.get("answers") or {}).get(q["qid"])
                if answer is None:
                    continue
                if q["kind"] == "identity":
                    scored, other = classify.identity(answer, q["gold"]), ""
                else:
                    scored = classify.attribute(answer, q, h["owners"])
                    other = "; ".join(v for v in h["owners"].get(q["type"], {}) if v != q["gold"])
                out.append({"arm": folder.name, "id": hid, "qid": q["qid"], "question": q["text"],
                            "right_answer": q["gold"], "other_value": other, "answer": answer, "scored": scored})
    return out


def draw(name: str, size: int = 100) -> Path:
    pool = items(name)
    rng = random.Random(SEED)
    wrong = [i for i in pool if i["scored"] != "correct"]
    right = [i for i in pool if i["scored"] == "correct"]
    picked = rng.sample(wrong, min(size // 2, len(wrong)))
    picked += rng.sample(right, size - len(picked))
    rng.shuffle(picked)
    LABELS.mkdir(parents=True, exist_ok=True)
    (LABELS / "private").mkdir(exist_ok=True)
    sheet = LABELS / f"answers-{name}.csv"
    with open(sheet, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for n, i in enumerate(picked, 1):
            w.writerow({"item": n, **{k: i[k] for k in FIELDS[1:5]}, "label": ""})
    key = [{"item": n, **{k: i[k] for k in ("arm", "id", "qid", "scored")}} for n, i in enumerate(picked, 1)]
    (LABELS / "private" / f"answers-{name}-key.json").write_text(json.dumps(key, indent=1) + "\n")
    return sheet


def read(path: Path) -> dict[int, str]:
    with open(path, newline="") as f:
        return {int(r["item"]): r["label"].strip().lower() for r in csv.DictReader(f)}


def sheet(name: str) -> Path:
    """A blank copy of the sheet for the owner; refuses to overwrite a copy that already holds a label."""
    out = LABELS / f"answers-{name}-owner.csv"
    if out.exists() and any(read(out).values()):
        raise SystemExit(f"{out.name} already holds labels: not overwritten")
    with open(LABELS / f"answers-{name}.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({**r, "label": ""})
    return out


def compare(labels: dict[int, str], against: dict[int, str], who: str, what: str, key: dict) -> list[str]:
    done = [n for n, lab in labels.items() if lab]
    same = [n for n in done if labels[n] == against[n]]
    lo, hi = wilson(len(same), len(done))
    lines = [f"{who} against {what}: {len(same)} of {len(done)}, {pct(len(same), len(done))}% "
             f"(95% interval {lo * 100:.1f} to {hi * 100:.1f})"]
    for cls in sorted({against[n] for n in done}):
        ns = [n for n in done if against[n] == cls]
        lines.append(f"  {what} says {cls}: {who} agrees on {sum(labels[n] == cls for n in ns)} of {len(ns)}")
    for n in sorted(set(done) - set(same)):
        lines.append(f"  item {n}: {what} {against[n]}, {who} {labels[n]} ({key[n]['arm']}, {key[n]['id']}, "
                     f"{key[n]['qid']})")
    return lines


def agree(name: str, labeller: str = "") -> str:
    key = {k["item"]: k for k in json.loads((LABELS / "private" / f"answers-{name}-key.json").read_text())}
    scored = {n: k["scored"] for n, k in key.items()}
    codex = read(LABELS / f"answers-{name}.csv")
    if not labeller:
        if not any(codex.values()):
            return "not labelled yet"
        return "\n".join(compare(codex, scored, "the labeller", "the scorer", key))
    owner = read(LABELS / f"answers-{name}-{labeller}.csv")
    n = sum(bool(v) for v in owner.values())
    if not n:
        return "not labelled yet"
    unknown = sorted({v for v in owner.values() if v} - ALLOWED)
    lines = [f"{labeller}: {n} of {len(owner)} labelled" + (f"; labels not in the rules: {unknown}" if unknown else "")]
    lines += compare(owner, scored, labeller, "the scorer", key)
    lines += compare(owner, codex, labeller, "Codex's consensus", key)
    return "\n".join(lines)


ALLOWED = {"correct", "wrong_person", "both", "other_wrong", "abstain", "false_merge", "false_split", "other"}


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("draw", "agree", "sheet") or not 2 <= len(argv) <= (3 if argv[0] == "agree" else 2):
        print(__doc__)
        return 2
    if argv[0] == "draw":
        print(draw(argv[1]))
    elif argv[0] == "sheet":
        print(sheet(argv[1]))
    else:
        print(agree(*argv[1:]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
