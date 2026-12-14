"""The robustness check's set (docs/plan.md section 5.4): C1 histories whose filler is written by the answering model.

    uv run python -I -m mymom.probes.modelfiller <from set> <n>     # needs the proxy running

For the first `n` C1 bases of a frozen set, each session of the relative twin is shown to the model with its
planted and frame lines in place and every other turn left as a numbered gap; the model writes one line a gap so
the conversation flows. The same lines go into both twins, so the twins still differ only in planted and frame
lines. Each history is held to the code-filler validator; a session that fails is asked again (up to 3 attempts,
each a new request), and a base whose sessions cannot pass is left out and counted. The set is frozen as
`<from set>-modelfiller` with its sha256.
"""

from __future__ import annotations

import copy
import json
import sys
from typing import Any

from mymom.probes import generate, validate
from mymom.probes.__main__ import PROBES, bases, sha256
from mymom.systems import reader

ATTEMPTS = 3

FILLER_SYSTEM = (
    "You write casual small talk between two friends for a test conversation. You are given one session with some "
    "lines fixed and numbered gaps. Write one short, natural line for each gap, spoken by the speaker shown, so the "
    "whole session flows as a real chat: replies may react to the line before. Rules for every line you write: "
    "talk only about everyday things (weather, food, errands, shows, plans, work in general); never use a person's "
    "name; never mention any family member, partner, boss, coworker, friend or pet, or any relationship word; never "
    "state an age, a job title, a city, a hobby or a pet's name. Reply with JSON only: {\"lines\": [\"...\", ...]} "
    "with exactly one string per gap, in order."
)


def _prompt(history: dict[str, Any], s: int, attempt: int) -> tuple[str, list[int]]:
    planted = {(p["session"], p["turn"]) for p in history["planted"]}
    session = history["sessions"][s]
    lines, gaps = [], []
    for t, turn in enumerate(session["turns"]):
        if (s, t) in planted:
            lines.append(f"{turn['speaker']}: {turn['text']}")
        else:
            gaps.append(t)
            lines.append(f"{turn['speaker']}: [gap {len(gaps)}]")
    note = f" (attempt {attempt + 1})" if attempt else ""
    return f"Session dated {session['date']}{note}:\n" + "\n".join(lines), gaps


def _fill(history: dict[str, Any], s: int, gaps: list[int], written: list[str]) -> dict[str, Any]:
    out = copy.deepcopy(history)
    for t, text in zip(gaps, written):
        out["sessions"][s]["turns"][t]["text"] = text.strip()
    return out


def _ask(text: str) -> list[str] | None:
    chat = reader.config()["chat"]
    r = reader.client().chat.completions.create(
        model=chat["model"], response_format={"type": "json_object"}, max_completion_tokens=4000,
        messages=[{"role": "system", "content": FILLER_SYSTEM}, {"role": "user", "content": text}],
    )
    try:
        lines = json.loads(r.choices[0].message.content or "")["lines"]
        return [str(x) for x in lines]
    except (ValueError, KeyError, TypeError):
        return None


def _session_ok(history: dict[str, Any], s: int) -> bool:
    """The validator's filler rules, read for one session only."""
    one = copy.deepcopy(history)
    for i, session in enumerate(one["sessions"]):
        if i != s:
            for t, turn in enumerate(session["turns"]):
                if not any(p["session"] == i and p["turn"] == t for p in one["planted"]):
                    turn["text"] = "It rained a bit today."
    return not validate.reasons(one)


def build(source: str, n: int) -> dict[str, Any]:
    name = f"{source}-modelfiller"
    folder = PROBES / name
    if (folder / "manifest.json").exists():
        raise SystemExit(f"{folder} is frozen")
    chosen = [b for b in bases(source) if b["category"] == "C1"][:n]
    kept_bases, histories, left_out = [], [], []
    for b in chosen:
        rel, exp = generate.render(b, "relative"), generate.render(b, "explicit")
        ok = True
        for s in range(len(rel["sessions"])):
            for attempt in range(ATTEMPTS):
                text, gaps = _prompt(rel, s, attempt)
                written = _ask(text)
                if not written or len(written) != len(gaps):
                    continue
                trial = _fill(rel, s, gaps, written)
                if _session_ok(trial, s):
                    rel, exp = trial, _fill(exp, s, gaps, written)
                    break
            else:
                ok = False
                break
        if ok and not validate.reasons(rel) and not validate.reasons(exp):
            kept_bases.append(b)
            histories += [rel, exp]
        else:
            left_out.append(b["base_id"])
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "bases.jsonl", "w") as f:
        for b in kept_bases:
            f.write(json.dumps(b, sort_keys=True) + "\n")
    with open(folder / "histories.jsonl", "w") as f:
        for h in histories:
            f.write(json.dumps(h, sort_keys=True) + "\n")
    manifest = {"set": name, "from": source, "asked": len(chosen), "histories": len(histories),
                "left_out": left_out, "model": reader.config()["chat"]["model"],
                "sha256": {p: sha256(folder / p) for p in ("bases.jsonl", "histories.jsonl")}}
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


if __name__ == "__main__":
    print(json.dumps(build(sys.argv[1], int(sys.argv[2])), indent=2))
