"""The memory systems under test, fed by the shared-transcript protocol (docs/design.md section 2).

Each adapter takes one history, builds a fresh store in its own folder, writes one session at a time (the labelled
transcript with its date line), dumps the store as units for the write-stage analysis, then retrieves the system's
top `K` items for each question; the answer comes from the shared reader. Every model call goes through the proxy.

- Mem0 2.2.1 (open source): one `user_id` per history; each session is one `user` message holding the transcript.
  Entities are linked by Mem0's own spaCy extractor. Retrieval: `search(top_k=10)` with the vendor's defaults.
- Graphiti 0.32.1: the embedded `relate` database in memory; one `group_id` per history; one message episode per
  session at the session's date. Retrieval: `search(num_results=10)`, the facts of the edges returned.
- Cognee 1.6.13: its own root folder per history; one document per session, cognified in order. Retrieval: the
  graph's context (`GRAPH_COMPLETION`, `only_context=True`, `top_k=10`), so the structure it extracted is what is
  read, as for the other two.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import os
import re
import shutil
from pathlib import Path
from typing import Any

from mymom.probes.generate import transcript
from mymom.systems import reader

K = 10
ROOT = Path(__file__).resolve().parents[3]
WORK = ROOT / "runs" / "work"

for _var, _value in {
    "MEM0_TELEMETRY": "False",
    "GRAPHITI_TELEMETRY_ENABLED": "false",
    "TELEMETRY_DISABLED": "1",
    "ANONYMIZED_TELEMETRY": "False",
    "COGNEE_SKIP_CONNECTION_TEST": "true",
}.items():
    os.environ.setdefault(_var, _value)


def _workdir(arm: str, hid: str) -> Path:
    """A fresh folder for one history's store, under the set being run, so two sets sharing ids never collide."""
    d = WORK / os.environ.get("MYMOM_SET", "unnamed") / arm / hid
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    return d


def _group(hid: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", hid)


def _answers(history: dict[str, Any], retrieved: dict[str, list[str]]) -> dict[str, str | None]:
    return {q["qid"]: reader.answer(retrieved[q["qid"]], q["text"]) for q in history["questions"]}


# ---------------------------------------------------------------- Mem0


def mem0(history: dict[str, Any], arm: str = "mem0") -> dict[str, Any]:
    from mem0 import Memory

    cfg = reader.config()
    work = _workdir(arm, history["id"])
    uid = _group(history["id"])
    memory = Memory.from_config({
        "llm": {"provider": "openai", "config": {
            "model": cfg["chat"]["model"], "temperature": 0, "api_key": "proxy",
            "openai_base_url": reader.proxy_url()}},
        "embedder": {"provider": "openai", "config": {
            "model": cfg["embedding"]["model"], "api_key": "proxy", "openai_base_url": reader.proxy_url(),
            "embedding_dims": cfg["embedding"]["dims"]}},
        "vector_store": {"provider": "qdrant", "config": {
            "collection_name": "mem", "path": str(work / "qdrant"), "on_disk": True,
            "embedding_model_dims": cfg["embedding"]["dims"]}},
        "history_db_path": str(work / "history.db"),
    })
    for i in range(len(history["sessions"])):
        memory.add([{"role": "user", "content": transcript(history, i)}], user_id=uid)

    filters = {"user_id": uid}
    memories = memory.get_all(filters=filters, top_k=10_000).get("results", [])
    entities: dict[str, list[str]] = {}
    try:
        listed = memory.entity_store.list(filters=filters, top_k=10_000)
        items = listed[0] if listed and isinstance(listed[0], list) else listed
        for e in items or []:
            payload = getattr(e, "payload", None) or {}
            for mid in payload.get("linked_memory_ids", []):
                entities.setdefault(mid, []).append(payload.get("data", ""))
    except Exception:
        pass
    units = [{"id": m["id"], "text": m["memory"], "entities": entities.get(m["id"], [])} for m in memories]

    retrieved = {}
    for q in history["questions"]:
        hits = memory.search(q["text"], top_k=K, filters=filters).get("results", [])
        retrieved[q["qid"]] = [h["memory"] for h in hits]
    shutil.rmtree(work, ignore_errors=True)
    return {"answers": _answers(history, retrieved), "retrieved": retrieved, "store": {"units": units}}


# ---------------------------------------------------------------- Graphiti


async def _graphiti(history: dict[str, Any]) -> dict[str, Any]:
    from graphiti_core import Graphiti
    from graphiti_core.cross_encoder.openai_reranker_client import OpenAIRerankerClient
    from graphiti_core.driver.relate_driver import RelateDriver
    from graphiti_core.edges import EntityEdge
    from graphiti_core.embedder.openai import OpenAIEmbedder, OpenAIEmbedderConfig
    from graphiti_core.llm_client.config import LLMConfig
    from graphiti_core.llm_client.openai_client import OpenAIClient
    from graphiti_core.llm_client.openai_generic_client import OpenAIGenericClient
    from graphiti_core.nodes import EntityNode, EpisodeType

    cfg = reader.config()
    model = cfg["chat"]["model"]
    llm_config = LLMConfig(api_key="proxy", model=model, small_model=model, base_url=reader.proxy_url(),
                           temperature=0)
    client_class = OpenAIClient if cfg.get("graphiti_client", "openai") == "openai" else OpenAIGenericClient
    graphiti = Graphiti(
        graph_driver=RelateDriver(":memory:"),
        llm_client=client_class(config=llm_config),
        embedder=OpenAIEmbedder(OpenAIEmbedderConfig(api_key="proxy", base_url=reader.proxy_url(),
                                                     embedding_model=cfg["embedding"]["model"])),
        cross_encoder=OpenAIRerankerClient(config=llm_config),
    )
    gid = _group(history["id"])
    try:
        await graphiti.build_indices_and_constraints()
        for i, session in enumerate(history["sessions"]):
            day = dt.datetime.fromisoformat(session["date"]).replace(tzinfo=dt.timezone.utc)
            await graphiti.add_episode(
                name=f"session {i + 1}", episode_body=transcript(history, i), source=EpisodeType.message,
                source_description="conversation", reference_time=day, group_id=gid,
            )
        nodes = await EntityNode.get_by_group_ids(graphiti.driver, [gid])
        edges = await EntityEdge.get_by_group_ids(graphiti.driver, [gid])
        names = {n.uuid: n.name for n in nodes}
        units = [{"id": e.uuid, "text": e.fact,
                  "entities": [names.get(e.source_node_uuid, ""), names.get(e.target_node_uuid, "")]}
                 for e in edges]
        units += [{"id": n.uuid, "text": f"{n.name}: {n.summary}", "entities": [n.name]}
                  for n in nodes if n.summary]
        retrieved = {}
        for q in history["questions"]:
            found = await graphiti.search(q["text"], group_ids=[gid], num_results=K)
            retrieved[q["qid"]] = [e.fact for e in found]
    finally:
        await graphiti.close()
    return {"answers": _answers(history, retrieved), "retrieved": retrieved, "store": {"units": units}}


def graphiti(history: dict[str, Any], arm: str = "graphiti") -> dict[str, Any]:
    return asyncio.run(_graphiti(history))


# ---------------------------------------------------------------- Cognee

_SKIP_TYPES = {"DocumentChunk", "TextDocument", "Document", "TextSummary", "EntityType", "NodeSet"}


async def _cognee(history: dict[str, Any], work: Path) -> dict[str, Any]:
    import cognee
    from cognee.infrastructure.databases.graph import get_graph_engine
    from cognee.modules.search.types import SearchType

    cfg = reader.config()
    cognee.config.system_root_directory(str(work / "system"))
    cognee.config.data_root_directory(str(work / "data"))
    cognee.config.set_llm_config({
        "llm_provider": "openai", "llm_model": cfg["chat"]["model"], "llm_endpoint": reader.proxy_url(),
        "llm_api_key": "proxy", "llm_temperature": 0.0,
    })
    cognee.config.set_embedding_config({
        "embedding_provider": "openai", "embedding_model": cfg["embedding"]["model"],
        "embedding_endpoint": reader.proxy_url(), "embedding_api_key": "proxy",
        "embedding_dimensions": cfg["embedding"]["dims"],
    })
    dataset = _group(history["id"])
    for i in range(len(history["sessions"])):
        await cognee.add(transcript(history, i), dataset_name=dataset)
        await cognee.cognify(datasets=[dataset])

    engine = await get_graph_engine()
    nodes, edges = await engine.get_graph_data()
    props = {nid: p for nid, p in nodes}
    keep = {nid for nid, p in nodes if p.get("type") not in _SKIP_TYPES}
    units = []
    for src, tgt, rel, _ in edges:
        if src in keep and tgt in keep:
            a, b = props[src].get("name", ""), props[tgt].get("name", "")
            units.append({"id": f"{src}-{rel}-{tgt}", "text": f"{a} {rel.replace('_', ' ')} {b}", "entities": [a, b]})
    for nid in keep:
        p = props[nid]
        if p.get("description"):
            units.append({"id": nid, "text": f"{p.get('name', '')}: {p['description']}", "entities": [p.get("name", "")]})

    retrieved = {}
    for q in history["questions"]:
        context = await cognee.search(query_text=q["text"], query_type=SearchType.GRAPH_COMPLETION,
                                      datasets=[dataset], top_k=K, only_context=True)
        retrieved[q["qid"]] = [_flatten(context)]
    return {"answers": _answers(history, retrieved), "retrieved": retrieved, "store": {"units": units}}


def _flatten(context: Any) -> str:
    if isinstance(context, str):
        return context
    if isinstance(context, dict):
        if "search_result" in context:  # a result record: keep its context, not its ids
            return _flatten(context["search_result"])
        return "\n".join(_flatten(v) for v in context.values())
    if isinstance(context, (list, tuple)):
        return "\n".join(_flatten(v) for v in context)
    for attr in ("search_result", "context", "text"):
        if hasattr(context, attr):
            return _flatten(getattr(context, attr))
    return str(context)


def cognee(history: dict[str, Any], arm: str = "cognee") -> dict[str, Any]:
    work = _workdir(arm, history["id"])
    try:
        return asyncio.run(_cognee(history, work))
    finally:
        shutil.rmtree(work, ignore_errors=True)
