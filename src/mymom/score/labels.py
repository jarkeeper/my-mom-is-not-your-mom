"""The owner's check of the scorer (verification 5): 100 scored answers, labelled by hand, blind to arm and wording.

    uv run python -I -m mymom.score.labels draw <set>     # writes the sheet and its key
    uv run python -I -m mymom.score.labels agree <set>    # agreement once the sheet is filled

`draw` takes every answer of every arm on the set, scores it, and draws 50 the scorer calls wrong and 50 it calls
correct with seed 20261213 (errors oversampled to half the sheet). The sheet (`data/labels/answers-<set>.csv`)
shows the question, the right answer, the other person's value of the same kind and the answer; nothing about
the arm, the wording or the scorer's class. Its key (`data/labels/private/answers-<set>-key.json`, not in git,
drawn again identically from the seed) holds those. The labeller fills the `label` column with one of: correct,
wrong_person, both, other_wrong, abstain (for a yes or no question: correct, false_merge, false_split, abstain,
other).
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


def agree(name: str) -> str:
    with open(LABELS / f"answers-{name}.csv", newline="") as f:
        labels = {int(r["item"]): r["label"].strip().lower() for r in csv.DictReader(f)}
    key = {k["item"]: k for k in json.loads((LABELS / "private" / f"answers-{name}-key.json").read_text())}
    done = [n for n, lab in labels.items() if lab]
    if not done:
        return "not labelled yet"
    same = [n for n in done if labels[n] == key[n]["scored"]]
    lo, hi = wilson(len(same), len(done))
    lines = [f"agreement: {len(same)} of {len(done)}, {pct(len(same), len(done))}% "
             f"(95% interval {lo * 100:.1f} to {hi * 100:.1f})"]
    for cls in sorted({key[n]["scored"] for n in done}):
        ns = [n for n in done if key[n]["scored"] == cls]
        k = sum(labels[n] == cls for n in ns)
        lines.append(f"  scored {cls}: the labeller agrees on {k} of {len(ns)}")
    for n in sorted(set(done) - set(same)):
        lines.append(f"  item {n}: scored {key[n]['scored']}, labelled {labels[n]} ({key[n]['arm']}, {key[n]['id']}, "
                     f"{key[n]['qid']})")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] not in ("draw", "agree"):
        print(__doc__)
        return 2
    print(draw(argv[1]) if argv[0] == "draw" else agree(argv[1]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
