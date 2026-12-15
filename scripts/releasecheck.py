"""The checks before any release: run `make releasecheck`; a release goes ahead only on exit status 0.

1. Identity: every commit on every branch and tag is authored and committed under a no-reply address (GitLab's or
   GitHub's), this repository's own `user.email` is one, and no message carries a co-author or generated-by line.
2. History: every version of every file ever committed, every commit message and every branch or tag name is free
   of key patterns, of the exact key values in `.env`, and of the words in `local/denylist.txt` (whole words).
3. Local stores: `ledger.csv`, `cache/` and `runs/` (the last two never in git) hold no key pattern and no `.env`
   key value.

Findings name the place and the kind of hit, never the matched text. Standard library only.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leakcheck import DENYLIST, KEY_PATTERNS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NOREPLY = re.compile(r"^(\d+-[a-z0-9_.-]+@users\.noreply\.gitlab\.com|\d+\+[a-z0-9-]+@users\.noreply\.github\.com)$")
TRAILERS = re.compile(r"(?im)^(co-authored-by|generated with|signed-off-by:.*@(?!users\.noreply))")


def git(*args: str, data: bytes | None = None) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, input=data, capture_output=True, check=True).stdout


def secrets() -> list[bytes]:
    out = []
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            k, _, v = line.partition("=")
            v = v.strip().strip("'\"")
            if re.search(r"(KEY|TOKEN|SECRET)", k) and len(v) >= 16:
                out.append(v.encode())
    return out


def denied() -> list[re.Pattern[bytes]]:
    if not DENYLIST.exists():
        return []
    words = [w.strip().lower() for w in DENYLIST.read_text().splitlines() if w.strip()]
    return [re.compile(rb"(?i)(?<![a-z0-9])" + re.escape(w.encode()) + rb"(?![a-z0-9])") for w in words]


# A key stands on its own: a match inside a longer run of base64 or token characters (embedding vectors and
# encoded payloads in the cache are thousands of such characters long) is chance, not a key.
EDGE = rb"A-Za-z0-9+/_\-"


def bounded(p: re.Pattern[str]) -> re.Pattern[bytes]:
    body, flags = p.pattern, 0
    if body.startswith("(?i)"):
        body, flags = body[4:], re.IGNORECASE
    return re.compile(rb"(?<![" + EDGE + rb"])(?:" + body.encode() + rb")(?![" + EDGE + rb"])", flags)


KEYS = [bounded(p) for p in KEY_PATTERNS]


def scan(data: bytes, keys: list[bytes], names: list[re.Pattern[bytes]] | None) -> list[str]:
    kinds = [f"key pattern {i}" for i, p in enumerate(KEYS) if p.search(data)]
    kinds += ["a .env key value" for k in keys if k in data][:1]
    kinds += [f"denylisted word {i}" for i, p in enumerate(names or []) if p.search(data)]
    return kinds


def identities() -> list[str]:
    own = git("config", "user.email").decode().strip()
    found = [] if NOREPLY.match(own) else ["this repository's user.email is not a no-reply address"]
    log = git("log", "--all", "--format=%H%x00%ae%x00%ce%x00%B%x1e").decode()
    for rec in filter(str.strip, log.split("\x1e")):
        sha, author, committer, body = rec.strip().split("\x00", 3)
        for who, email in (("author", author), ("committer", committer)):
            if not NOREPLY.match(email):
                found.append(f"commit {sha[:9]}: {who} email is not the no-reply address")
        if TRAILERS.search(body):
            found.append(f"commit {sha[:9]}: message carries a co-author or generated-by line")
    return found


def history(keys: list[bytes], names: list[re.Pattern[bytes]]) -> tuple[list[str], int]:
    found = []
    objects = git("rev-list", "--objects", "--all").decode().splitlines()
    paths = {line.split(" ", 1)[0]: (line.split(" ", 1) + [""])[1] for line in objects}
    kinds = git("cat-file", "--batch-check=%(objectname) %(objecttype)", data="\n".join(paths).encode()).decode()
    blobs = [line.split()[0] for line in kinds.splitlines() if line.endswith(" blob")]
    raw = git("cat-file", "--batch", data="\n".join(blobs).encode())
    i = 0
    for sha in blobs:
        head_end = raw.index(b"\n", i)
        size = int(raw[i:head_end].split()[2])
        body = raw[head_end + 1 : head_end + 1 + size]
        i = head_end + 1 + size + 1
        for kind in scan(body, keys, names):
            found.append(f"{paths[sha] or sha[:9]} (blob {sha[:9]}): {kind}")
    messages = git("log", "--all", "--format=%H %B%x1e")
    for rec in filter(bytes.strip, messages.split(b"\x1e")):
        for kind in scan(rec, keys, names):
            found.append(f"commit message {rec.strip()[:9].decode()}: {kind}")
    for kind in scan(git("for-each-ref", "--format=%(refname)"), keys, names):
        found.append(f"a branch or tag name: {kind}")
    return found, len(blobs)


def stores(keys: list[bytes]) -> tuple[list[str], int]:
    found, n = [], 0
    targets = [ROOT / "ledger.csv", ROOT / "cache", ROOT / "runs"]
    for target in targets:
        for path in [target] if target.is_file() else sorted(p for p in target.rglob("*") if p.is_file()):
            n += 1
            for kind in scan(path.read_bytes(), keys, None):
                found.append(f"{path.relative_to(ROOT)}: {kind}")
    return found, n


def main() -> int:
    keys, names = secrets(), denied()
    if not keys:
        print("releasecheck: warning: no key values in .env, exact key values not checked", file=sys.stderr)
    if not names:
        print("releasecheck: local/denylist.txt not found: private names cannot be checked", file=sys.stderr)
        return 1
    found = identities()
    hist, blobs = history(keys, names)
    local, files = stores(keys)
    found += hist + local
    for f in found:
        print("releasecheck:", f, file=sys.stderr)
    commits = len(git("rev-list", "--all").split())
    print(f"releasecheck: {commits} commits, {blobs} file versions, {files} local store files, "
          f"{len(keys)} key values, {len(names)} private words: {len(found)} finding(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
