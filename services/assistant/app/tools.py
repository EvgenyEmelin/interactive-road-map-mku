import asyncio
import json
import os
from dataclasses import dataclass
from typing import Annotated

import httpx
from langchain_core.messages import ToolMessage
from langchain_core.tools import InjectedToolCallId, tool
from langgraph.prebuilt import ToolRuntime
from langgraph.types import Command

from .gigachat_client import embed_texts
from .repository import AssistantRepository
from .schemas import SourceChunk

ROADS_URL = os.getenv("ROADS_SERVICE_URL", "http://roads:8000").rstrip("/")
INFRA_URL = os.getenv("INFRASTRUCTURE_SERVICE_URL", "http://infrastructure:8000").rstrip("/")


@dataclass
class AgentContext:
    repo: AssistantRepository
    auth_header: str | None


@tool
async def search_gost_and_docs(
    query: str,
    runtime: ToolRuntime[AgentContext],
    tool_call_id: Annotated[str, InjectedToolCallId],
    road_id: str | None = None,
) -> Command:
    """Поиск норм в ГОСТах (Р 52289, Р 52766 и др.) и проектной документации улиц (ПОДД).
    Аргумент query — поисковый запрос, road_id — опциональный ID выбранной на карте дороги."""
    ctx = runtime.context
    query_vec = (await embed_texts([query], is_query=True))[0]
    rows = await ctx.repo.search_similar_chunks(query_vec=query_vec, road_id=road_id, limit=5)

    if not rows:
        payload = json.dumps(
            {"found": 0, "message": "Подходящие фрагменты в ГОСТах и ПОДД не найдены."},
            ensure_ascii=False,
        )
        return Command(
            update={
                "messages": [ToolMessage(content=payload, tool_call_id=tool_call_id)],
            }
        )

    new_sources: list[SourceChunk] = []
    snippets = []
    for chunk, dist in rows:
        similarity = round(max(0.0, 1.0 - dist), 4)
        new_sources.append(
            SourceChunk(
                document_id=chunk.document_id,
                title=chunk.title,
                source_type=chunk.source_type,
                road_id=chunk.road_id,
                page_num=chunk.page_num,
                chunk_index=chunk.chunk_index,
                content=chunk.content[:300],
                score=similarity,
            )
        )
        snippets.append(
            {
                "title": chunk.title,
                "page": chunk.page_num,
                "text": chunk.content,
            }
        )

    payload = json.dumps({"found": len(snippets), "fragments": snippets}, ensure_ascii=False)
    return Command(
        update={
            "sources": new_sources,
            "messages": [ToolMessage(content=payload, tool_call_id=tool_call_id)],
        }
    )


@tool
async def get_uds_summary(runtime: ToolRuntime[AgentContext]) -> str:
    """Получить живую сводную статистику по всем дорогам, пешеходным переходам и светофорам на карте."""
    ctx = runtime.context
    headers = {"Authorization": ctx.auth_header} if ctx.auth_header else {}

    async with httpx.AsyncClient(timeout=15.0) as client:
        roads_res, cw_res, tl_res = await asyncio.gather(
            client.get(f"{ROADS_URL}/roads", headers=headers),
            client.get(f"{INFRA_URL}/crosswalks", headers=headers),
            client.get(f"{INFRA_URL}/traffic-lights", headers=headers),
        )

    roads = roads_res.json() if roads_res.status_code == 200 else []
    crosswalks = cw_res.json() if cw_res.status_code == 200 else []
    traffic_lights = tl_res.json() if tl_res.status_code == 200 else []

    total_length_km = round(sum(float(r.get("length_m") or 0) for r in roads) / 1000, 2)
    unregulated_cw = sum(1 for c in crosswalks if c.get("kind") == "unregulated")
    near_school_cw = sum(1 for c in crosswalks if c.get("near_school"))
    no_island_4plus = sum(
        1 for c in crosswalks if (c.get("lanes_count") or 0) >= 4 and not c.get("safety_island")
    )
    broken_lights = sum(
        1 for t in traffic_lights if t.get("technical_condition") in ("needs_repair", "critical")
    )

    return json.dumps(
        {
            "roads_count": len(roads),
            "total_length_km": total_length_km,
            "crosswalks_total": len(crosswalks),
            "crosswalks_unregulated": unregulated_cw,
            "crosswalks_near_school": near_school_cw,
            "crosswalks_4plus_lanes_without_island": no_island_4plus,
            "traffic_lights_total": len(traffic_lights),
            "traffic_lights_need_repair": broken_lights,
        },
        ensure_ascii=False,
    )


@tool
async def search_map_objects(query: str, runtime: ToolRuntime[AgentContext]) -> str:
    """Найти на карте конкретные улицы, пешеходные переходы или светофоры по названию или адресу."""
    ctx = runtime.context
    headers = {"Authorization": ctx.auth_header} if ctx.auth_header else {}
    q = query.lower().strip()

    async with httpx.AsyncClient(timeout=15.0) as client:
        roads_res, cw_res, tl_res = await asyncio.gather(
            client.get(f"{ROADS_URL}/roads", headers=headers),
            client.get(f"{INFRA_URL}/crosswalks", headers=headers),
            client.get(f"{INFRA_URL}/traffic-lights", headers=headers),
        )

    roads = roads_res.json() if roads_res.status_code == 200 else []
    crosswalks = cw_res.json() if cw_res.status_code == 200 else []
    traffic_lights = tl_res.json() if tl_res.status_code == 200 else []

    matched_roads = [
        {"id": r["id"], "name": r["name"], "length_m": r.get("length_m")}
        for r in roads
        if q in (r.get("name") or "").lower()
    ][:10]

    road_ids = {r["id"] for r in matched_roads}
    matched_cw = [
        {
            "id": c["id"],
            "road_id": c.get("road_id"),
            "kind": c.get("kind"),
            "lanes_count": c.get("lanes_count"),
            "safety_island": c.get("safety_island"),
            "near_school": c.get("near_school"),
        }
        for c in crosswalks
        if c.get("road_id") in road_ids or q in (c.get("notes") or "").lower()
    ][:10]

    matched_tl = [
        {
            "id": t["id"],
            "intersection_name": t.get("intersection_name"),
            "road_id": t.get("road_id"),
            "technical_condition": t.get("technical_condition"),
        }
        for t in traffic_lights
        if q in (t.get("intersection_name") or "").lower() or t.get("road_id") in road_ids
    ][:10]

    return json.dumps(
        {
            "roads": matched_roads,
            "crosswalks": matched_cw,
            "traffic_lights": matched_tl,
        },
        ensure_ascii=False,
    )


ALL_TOOLS = [search_gost_and_docs, get_uds_summary, search_map_objects]
