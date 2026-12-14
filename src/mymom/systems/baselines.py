"""The baselines (docs/design.md section 5): long context, raw-turn retrieval, oracle evidence, and the speaker-key
rewrite that B3 applies before a system sees the text."""

from __future__ import annotations

import math
import re
from typing import Any

from mymom.probes.generate import transcript
from mymom.systems import reader

K = 10


def _turn_lines(history: dict[str, Any]) -> list[str]:
    return [f"[{s['date']}] {t['speaker']}: {t['text']}" for s in history["sessions"] for t in s["turns"]]


def long_context(history: dict[str, Any]) -> dict[str, Any]:
    material = [transcript(history, i) for i in range(len(history["sessions"]))]
    answers = {q["qid"]: reader.answer(material, q["text"]) for q in history["questions"]}
    return {"answers": answers, "retrieved": {q["qid"]: material for q in history["questions"]}, "store": None}


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def raw_retrieval(history: dict[str, Any]) -> dict[str, Any]:
    lines = _turn_lines(history)
    questions = history["questions"]
    vectors = reader.embed(lines + [q["text"] for q in questions])
    turn_vecs, q_vecs = vectors[: len(lines)], vectors[len(lines) :]
    answers, retrieved = {}, {}
    for q, qv in zip(questions, q_vecs):
        ranked = sorted(range(len(lines)), key=lambda i: (-_cosine(qv, turn_vecs[i]), i))[:K]
        material = [lines[i] for i in sorted(ranked)]
        retrieved[q["qid"]] = material
        answers[q["qid"]] = reader.answer(material, q["text"])
    return {"answers": answers, "retrieved": retrieved, "store": None}


def oracle(history: dict[str, Any]) -> dict[str, Any]:
    material = []
    for p in sorted(history["planted"], key=lambda p: (p["session"], p["turn"])):
        s = history["sessions"][p["session"]]
        material.append(f"[{s['date']}] {s['turns'][p['turn']]['speaker']}: {p['text']}")
    answers = {q["qid"]: reader.answer(material, q["text"]) for q in history["questions"]}
    return {"answers": answers, "retrieved": {q["qid"]: material for q in history["questions"]}, "store": None}


_MY = re.compile(r"\bmy\b", re.IGNORECASE)
_IM = re.compile(r"\bI'm\b")
_I = re.compile(r"\bI\b")
_ME = re.compile(r"\bme\b")


def speaker_key(text: str, speaker: str) -> str:
    """B3: "my X" becomes "[speaker]'s X" and "I" becomes the speaker. Deliberately trivial."""
    text = _MY.sub(f"{speaker}'s", text)
    text = _IM.sub(f"{speaker} is", text)
    text = _I.sub(speaker, text)
    return _ME.sub(speaker, text)


def speaker_keyed(history: dict[str, Any]) -> dict[str, Any]:
    out = dict(history)
    out["sessions"] = [
        {"date": s["date"], "turns": [{"speaker": t["speaker"], "text": speaker_key(t["text"], t["speaker"])}
                                       for t in s["turns"]]}
        for s in history["sessions"]
    ]
    return out
