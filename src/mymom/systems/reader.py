"""The one reader every arm answers through, and the shared embedder (docs/design.md section 5).

Both go to the local proxy (`mymom.proxy`), which caches, bills and holds every call to the pinned models.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]

READER_SYSTEM = (
    "You answer questions about a set of conversations, using only the memory material given to you. "
    "Answer with the shortest phrase that answers the question: one word, a name or a number when possible. "
    "Write numbers as digits. If the material does not contain the answer, reply exactly: unknown. "
    "For a yes or no question, reply yes, no or unknown."
)


def config() -> dict[str, Any]:
    return json.loads((ROOT / "config" / "models.json").read_text())


def proxy_url() -> str:
    return os.environ.get("MYMOM_PROXY", "http://127.0.0.1:8765/v1")


def client():
    from openai import OpenAI

    return OpenAI(base_url=proxy_url(), api_key="proxy", max_retries=2, timeout=300)


def reader_messages(material: list[str], question: str) -> list[dict[str, str]]:
    body = "\n".join(material) if material else "(no memory material)"
    return [
        {"role": "system", "content": READER_SYSTEM},
        {"role": "user", "content": f"Memory material:\n{body}\n\nQuestion: {question}\nAnswer:"},
    ]


def answer(material: list[str], question: str) -> str | None:
    """The reader's answer, or None when the call failed (scored as `failure`, never as wrong)."""
    try:
        chat = config()["chat"]
        params = chat.get("reader_params", {"temperature": 0, "max_tokens": 40})
        r = client().chat.completions.create(
            model=chat["model"], messages=reader_messages(material, question), **params,
        )
        return (r.choices[0].message.content or "").strip()
    except Exception:
        return None


def embed(texts: list[str]) -> list[list[float]]:
    out: list[list[float]] = []
    c = client()
    model = config()["embedding"]["model"]
    for i in range(0, len(texts), 64):
        r = c.embeddings.create(model=model, input=texts[i : i + 64])
        out.extend(d.embedding for d in r.data)
    return out
