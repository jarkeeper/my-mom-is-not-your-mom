"""Refuse a commit that would publish a key, private words, or text from the source datasets.

Checks the staged files (default) or every tracked file (--all):

- key patterns (API keys, private key blocks, tokens);
- words listed one per line in `local/denylist.txt` (ignored by git, so the list itself is never published);
- any run of six or more words that also occurs in a Friends transcript or a LoCoMo turn under `data/raw/`
  (skipped, with a warning, when the raw data is not on this machine).

Exit status 1 and a list of findings if anything is found. Standard library only.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DENYLIST = ROOT / "local" / "denylist.txt"
N = 6

KEY_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{20,}"),
    re.compile(r"sk-ant-[A-Za-z0-9_\-]{10,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"glpat-[A-Za-z0-9_\-]{10,}"),
    re.compile(r"gh[pous]_[A-Za-z0-9]{20,}"),
    re.compile(r"(?i)(api[_-]?key|secret|token)\s*[:=]\s*['\"][^'\"\s]{12,}['\"]"),
]

WORD = re.compile(r"[a-z0-9']+")


def words(text: str) -> list[str]:
    return WORD.findall(text.lower())


def shingles(text: str) -> set[tuple[str, ...]]:
    w = words(text)
    return {tuple(w[i : i + N]) for i in range(len(w) - N + 1)}


def source_texts() -> list[str]:
    texts: list[str] = []
    friends = RAW / "friends" / "character-mining" / "json"
    for path in sorted(friends.glob("friends_season_*.json")):
        season = json.loads(path.read_text())
        for episode in season["episodes"]:
            for scene in episode["scenes"]:
                for utterance in scene["utterances"]:
                    texts.append(utterance.get("transcript") or "")
    locomo = RAW / "locomo" / "locomo" / "data" / "locomo10.json"
    if locomo.exists():
        for sample in json.loads(locomo.read_text()):
            conversation = sample["conversation"]
            for key, value in conversation.items():
                if re.fullmatch(r"session_\d+", key):
                    texts.extend(turn.get("text", "") for turn in value)
    return texts


def files(all_tracked: bool) -> list[Path]:
    args = ["git", "ls-files"] if all_tracked else ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"]
    out = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [ROOT / line for line in out.splitlines() if line]


ALLOW = ROOT / "scripts" / "leakcheck-allow.txt"


def allowed() -> set[tuple[str, ...]]:
    """Runs read by hand and found to be everyday phrases, one a line as `run | why`; never a dataset's own text."""
    if not ALLOW.exists():
        return set()
    out = set()
    for line in ALLOW.read_text().splitlines():
        run = line.split("|", 1)[0].strip()
        if run and not run.startswith("#"):
            out.add(tuple(words(run)))
    return out


def main() -> int:
    all_tracked = "--all" in sys.argv[1:]
    deny = []
    if DENYLIST.exists():
        deny = [w.strip().lower() for w in DENYLIST.read_text().splitlines() if w.strip()]
    else:
        print("leakcheck: warning: local/denylist.txt not found, private words not checked", file=sys.stderr)
    texts = source_texts()
    if not texts:
        print("leakcheck: warning: no raw data under data/raw, dataset text not checked", file=sys.stderr)
    source: set[tuple[str, ...]] = set()
    for t in texts:
        source |= shingles(t)
    source -= allowed()

    findings: list[str] = []
    for path in files(all_tracked):
        if not path.is_file() or path.suffix in {".png", ".pdf", ".lock"} or path.name == "uv.lock":
            continue
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(ROOT)
        for pattern in KEY_PATTERNS:
            if pattern.search(text):
                findings.append(f"{rel}: looks like a key ({pattern.pattern[:24]}...)")
        lowered = text.lower()
        for word in deny:
            if word in lowered:
                findings.append(f"{rel}: contains a denylisted word")
        hits = shingles(text) & source
        if hits:
            findings.append(f"{rel}: shares {len(hits)} run(s) of {N} words with the source datasets")
    for f in findings:
        print("leakcheck:", f, file=sys.stderr)
    if findings:
        return 1
    print(f"leakcheck: clean ({'all tracked' if all_tracked else 'staged'} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
