"""Run the census.

    python -I -m mymom.census           every number beside the draft's; writes results/census.csv and
                                        data/sources.json
    python -I -m mymom.census sheets    writes the LoCoMo labelling sheets (refuses to overwrite labels)
    python -I -m mymom.census labels    pattern precision and recall from the filled sheet
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from mymom.census import friends, locomo, sheets
from mymom.stats import pct

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data" / "raw"
FRIENDS_REPO = "emorynlp/character-mining"
FRIENDS_COMMIT = "700f6fdadf4133765494d363522d581101e18b6e"
FRIENDS_FILES = [f"json/friends_season_0{n}.json" for n in range(1, 5)]
LOCOMO_REPO = "snap-research/locomo"
LOCOMO_COMMIT = "3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376"
LOCOMO_FILE = "data/locomo10.json"
FRIENDS_DIR = RAW / "friends" / "character-mining"
LOCOMO_DIR = RAW / "locomo" / "locomo"
SHEET = ROOT / "data" / "labels" / "census_patterns.csv"
PRIVATE_SHEET = ROOT / "data" / "labels" / "private" / "census_patterns_with_text.csv"
RESULTS = ROOT / "results" / "census.csv"
SOURCES = ROOT / "data" / "sources.json"


@dataclass(frozen=True)
class Row:
    metric: str
    numerator: int
    denominator: int | None
    draft_numerator: int | None
    draft_denominator: int | None
    draft_value: str
    note: str = ""

    @property
    def value(self) -> str:
        return pct(self.numerator, self.denominator) if self.denominator else str(self.numerator)

    @property
    def status(self) -> str:
        """REPRODUCED when every count the draft states matches; where the draft states no counts, the value."""
        if self.draft_numerator is not None:
            same = self.numerator == self.draft_numerator and (
                self.draft_denominator is None or self.denominator == self.draft_denominator
            )
        else:
            same = self.value == self.draft_value
        return "REPRODUCED" if same else "DIFFERS"


def friends_paths() -> list[Path]:
    return [FRIENDS_DIR / f for f in FRIENDS_FILES]


def locomo_path() -> Path:
    return LOCOMO_DIR / LOCOMO_FILE


def compute() -> list[Row]:
    mentions = friends.load(friends_paths())
    n = len(mentions)
    persons = friends.person_counts(mentions)
    together = persons["1s"] + persons["2"] + persons["1p"]
    is_speaker, single = friends.speaker_reference(mentions)
    mine = friends.my_relation(mentions)
    parents = friends.parent_terms(mine)

    samples = locomo.load(locomo_path())
    all_turns = locomo.turns(samples)
    hits = locomo.hit_turns(all_turns)
    shared, conversations = locomo.shared_relation_conversations(all_turns)
    relative, category2, _ = locomo.relative_time_questions(samples)

    rows = [
        Row("friends: annotated mentions", n, None, 50793, None, "50793"),
        Row("friends: first person singular share", persons["1s"], n, None, None, "33.8"),
        Row("friends: second person share", persons["2"], n, None, None, "24.3"),
        Row("friends: first person plural share", persons["1p"], n, None, None, "5.5"),
        Row("friends: the three persons together", together, n, None, None, "63.6"),
        Row("friends: first person singular refers to the speaker", is_speaker, single, 16699, 17054, "97.9"),
        Row("friends: my + relational noun, one named referent", len(mine), None, 192, None, "192"),
    ]
    for label, key, draft in (
        ("phrase alone", friends.phrase, (233, 1612, "14.5")),
        ("speaker and phrase", friends.speaker_phrase, (184, 325, "56.6")),
        ("speaker, phrase and episode", friends.speaker_phrase_episode, (39, 48, "81.2")),
    ):
        total, same = friends.pairs(mine, key)
        note = "draft rounds 81.25 down; same counts" if draft[2] == "81.2" else ""
        rows.append(Row(f"friends: same-person pairs by {label}", same, total, *draft, note))
    for label, key, draft in (
        ("relation alone", friends.relation, (185, 1147, "16.1")),
        ("speaker and relation", friends.speaker_relation, (185, 268, "69.0")),
    ):
        total, same = friends.pairs(parents, key)
        rows.append(Row(f"friends: parent terms, same-person pairs by {label}", same, total, *draft))
    rows += [
        Row("locomo: turns with my + relation", len(hits), len(all_turns), 251, 5882, pct(251, 5882)),
        Row("locomo: conversations where both speakers use one relation", shared, conversations, 8, 10, "80.0"),
        Row("locomo: category-2 questions with relative time in evidence", relative, category2, 254, 321,
            pct(254, 321)),
    ]
    return rows


def internal_check() -> str:
    mine = friends.my_relation(friends.load(friends_paths()))
    parents = friends.parent_terms(mine)
    sp_total, sp_same = friends.pairs(parents, friends.speaker_phrase)
    sr_total, sr_same = friends.pairs(parents, friends.speaker_relation)
    return (
        f"parent terms by speaker and surface phrase: {sp_same} of {sp_total}; by speaker and relation "
        f"(mom = mother, dad = father): {sr_same} of {sr_total}"
    )


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sources() -> list[dict]:
    entries = []
    for repo, commit, base, files in (
        (FRIENDS_REPO, FRIENDS_COMMIT, FRIENDS_DIR, FRIENDS_FILES),
        (LOCOMO_REPO, LOCOMO_COMMIT, LOCOMO_DIR, [LOCOMO_FILE]),
    ):
        for f in files:
            entries.append({
                "url": f"https://github.com/{repo}/blob/{commit}/{f}",
                "commit": commit,
                "path": str((base / f).relative_to(ROOT)),
                "sha256": sha256(base / f),
            })
    return entries


def write_results(rows: list[Row]) -> None:
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    with RESULTS.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["metric", "numerator", "denominator", "value", "draft value", "status"])
        for r in rows:
            w.writerow([r.metric, r.numerator, r.denominator or "", r.value, r.draft_value, r.status])
    SOURCES.write_text(json.dumps(sources(), indent=2) + "\n")


def report(rows: list[Row]) -> None:
    width = max(len(r.metric) for r in rows)
    print(f"{'metric':<{width}}  {'count':>13}  {'ours':>6}  {'draft':>6}  status")
    for r in rows:
        count = f"{r.numerator} of {r.denominator}" if r.denominator else str(r.numerator)
        line = f"{r.metric:<{width}}  {count:>13}  {r.value:>6}  {r.draft_value:>6}  {r.status}"
        if r.draft_numerator is not None and r.draft_denominator is not None:
            line += f"  (draft {r.draft_numerator} of {r.draft_denominator})"
        if r.note:
            line += f"  [{r.note}]"
        print(line)
    print("internal check:", internal_check())


def main(argv: list[str]) -> int:
    if not RAW.exists():
        print(f"no raw data at {RAW}", file=sys.stderr)
        return 2
    command = argv[0] if argv else "census"
    if command == "census":
        rows = compute()
        report(rows)
        write_results(rows)
        print(f"wrote {RESULTS.relative_to(ROOT)} and {SOURCES.relative_to(ROOT)}")
        return 0
    all_turns = locomo.turns(locomo.load(locomo_path()))
    if command == "sheets":
        if sheets.has_labels(SHEET):
            print(f"{SHEET.relative_to(ROOT)} already holds labels; not overwritten", file=sys.stderr)
            return 1
        rows = sheets.draw(all_turns)
        sheets.write(rows, SHEET, PRIVATE_SHEET)
        print(f"wrote {len(rows)} rows to {SHEET.relative_to(ROOT)} and {PRIVATE_SHEET.relative_to(ROOT)}")
        return 0
    if command == "labels":
        if not SHEET.exists():
            print("no sheet yet: run `python -I -m mymom.census sheets`")
            return 0
        hits = len(locomo.hit_turns(all_turns))
        result = sheets.estimate(sheets.read(SHEET), hits, len(all_turns) - hits)
        if result is None:
            print("not labelled yet")
            return 0
        right, n, lo, hi = result.precision
        print(f"precision: {right} of {n} = {pct(right, n)}% (Wilson 95% {lo * 100:.1f} to {hi * 100:.1f})")
        missed, m, lo, hi = result.missed
        print(f"non-hit turns with a missed reference: {missed} of {m} (Wilson 95% {lo * 100:.1f} to {hi * 100:.1f})")
        if result.recall:
            point, lo, hi = result.recall
            print(f"recall (estimated over {hits} hit and {len(all_turns) - hits} non-hit turns): "
                  f"{point * 100:.1f}% (bounds {lo * 100:.1f} to {hi * 100:.1f})")
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
