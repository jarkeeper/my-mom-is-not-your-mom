"""Build and freeze a probe set.

    uv run python -I -m mymom.probes build <set> --seed N --c1 N --c3 N --c4 N
    uv run python -I -m mymom.probes check <set>

`build` writes `data/probes/<set>/histories.jsonl` (both wordings of every base history), `bases.jsonl` and
`manifest.json` (counts, validator rejections by reason, sha256 of each file). It refuses to overwrite a frozen set.
`check` recomputes the sha256 and runs the validator again.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path

from mymom.probes import generate, validate

ROOT = Path(__file__).resolve().parents[3]
PROBES = ROOT / "data" / "probes"
ATTEMPTS = 20


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(name: str, seed: int, counts: dict[str, int]) -> dict:
    folder = PROBES / name
    if (folder / "manifest.json").exists():
        raise SystemExit(f"{folder} is frozen; choose another set name")
    rejected: collections.Counter[str] = collections.Counter()
    bases, histories = [], []
    for category, n in counts.items():
        for index in range(n):
            for attempt in range(ATTEMPTS):
                b = generate.base(seed, category, index, attempt)
                rendered = [generate.render(b, w) for w in ("relative", "explicit")]
                problems = sorted({r for h in rendered for r in validate.reasons(h)})
                if not problems:
                    break
                rejected.update(problems)
            else:
                raise SystemExit(f"{category} {index}: no valid history in {ATTEMPTS} attempts")
            bases.append(b)
            histories.extend(rendered)
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "bases.jsonl", "w") as f:
        for b in bases:
            f.write(json.dumps(b, sort_keys=True) + "\n")
    with open(folder / "histories.jsonl", "w") as f:
        for h in histories:
            f.write(json.dumps(h, sort_keys=True) + "\n")
    manifest = {
        "set": name,
        "seed": seed,
        "bases": counts,
        "histories": len(histories),
        "rejected": dict(sorted(rejected.items())),
        "sha256": {p: sha256(folder / p) for p in ("bases.jsonl", "histories.jsonl")},
    }
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def swap(name: str) -> dict:
    """Freeze `<name>-swap`: every C1 base of the set with the speaker labels exchanged, relative wording only."""
    folder = PROBES / f"{name}-swap"
    if (folder / "manifest.json").exists():
        raise SystemExit(f"{folder} is frozen")
    swapped = [generate.swap_speakers(b) for b in bases(name) if b["category"] == "C1"]
    histories = [generate.render(b, "relative") for b in swapped]
    bad = [h["id"] for h in histories if validate.reasons(h)]
    if bad:
        raise SystemExit(f"swapped histories fail the validator: {bad[:5]}")
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "bases.jsonl", "w") as f:
        for b in swapped:
            f.write(json.dumps(b, sort_keys=True) + "\n")
    with open(folder / "histories.jsonl", "w") as f:
        for h in histories:
            f.write(json.dumps(h, sort_keys=True) + "\n")
    manifest = {"set": f"{name}-swap", "from": name, "histories": len(histories), "rejected": {},
                "sha256": {p: sha256(folder / p) for p in ("bases.jsonl", "histories.jsonl")}}
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def load(name: str) -> list[dict]:
    folder = PROBES / name
    manifest = json.loads((folder / "manifest.json").read_text())
    if sha256(folder / "histories.jsonl") != manifest["sha256"]["histories.jsonl"]:
        raise SystemExit(f"{name}: histories.jsonl does not match its manifest")
    return [json.loads(line) for line in (folder / "histories.jsonl").read_text().splitlines()]


def bases(name: str) -> list[dict]:
    return [json.loads(line) for line in (PROBES / name / "bases.jsonl").read_text().splitlines()]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="mymom.probes")
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("name")
    b.add_argument("--seed", type=int, required=True)
    for c in ("c1", "c3", "c4"):
        b.add_argument(f"--{c}", type=int, default=0)
    c = sub.add_parser("check")
    c.add_argument("name")
    s = sub.add_parser("swap", help="the swapped-speaker control: C1 relative histories of a set, labels exchanged")
    s.add_argument("name")
    args = parser.parse_args(argv)
    if args.command == "build":
        counts = {k.upper(): getattr(args, k) for k in ("c1", "c3", "c4") if getattr(args, k)}
        print(json.dumps(build(args.name, args.seed, counts), indent=2))
        return 0
    if args.command == "swap":
        print(json.dumps(swap(args.name), indent=2))
        return 0
    histories = load(args.name)
    bad = {h["id"]: validate.reasons(h) for h in histories if validate.reasons(h)}
    print(f"{args.name}: {len(histories)} histories, sha256 ok, {len(bad)} failing the validator")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
