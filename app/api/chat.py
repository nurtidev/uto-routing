"""
POST /api/chat

Dispatcher chat assistant powered by Claude with tool use.
Understands natural language queries about the fleet, orders,
and can trigger recommendations/routing on demand.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["chat"])


class ChatMessage(BaseModel):
    role: str   # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []


class ChatResponse(BaseModel):
    reply: str
    map_data: dict | None = None  # vehicles + well coords to show on map


# ── Tool definitions ──────────────────────────────────────────────────────────

_TOOLS = [
    {
        "name": "get_fleet_stats",
        "description": (
            "Возвращает текущую статистику парка: количество машин (всего и свободных), "
            "количество заявок, SLA-соответствие, расчётную экономию км/топлива/тенге."
        ),
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "list_orders",
        "description": (
            "Возвращает список активных заявок из базы данных "
            "(task_id, скважина, приоритет, тип работ, длительность)."
        ),
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "get_recommendations",
        "description": (
            "Подбирает топ-3 подходящей техники для выполнения заявки. "
            "Учитывает расстояние по дорогам, ETA, занятость и SLA. "
            "Результат также отображается на карте."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id": {
                    "type": "string",
                    "description": "ID заявки (например G000002)",
                },
                "priority": {
                    "type": "string",
                    "enum": ["high", "medium", "low"],
                    "description": "Приоритет заявки",
                },
                "destination_uwi": {
                    "type": "string",
                    "description": "UWI скважины (например JET_4416)",
                },
                "duration_hours": {
                    "type": "number",
                    "description": "Длительность работ в часах",
                },
                "task_type": {
                    "type": "string",
                    "description": "Тип работ (цементирование, промывка и т.д.) — необязательно",
                },
            },
            "required": ["task_id", "priority", "destination_uwi", "duration_hours"],
        },
    },
]

_SYSTEM = """Ты — интеллектуальный ассистент диспетчера спецтехники на нефтяном месторождении Жетыбай.

Твои задачи:
- Отвечать на вопросы о состоянии парка и заявках
- Помогать диспетчеру подбирать технику под заявку
- Анализировать SLA и эффективность маршрутов
- Объяснять логику выбора понятным языком

Данные реальные: 116 машин, ~55 заявок на смену, граф дорог 4624 узла.
Отвечай коротко и по делу — как опытный старший диспетчер.
Если нужны данные из системы — используй инструменты.
Отвечай на русском языке."""


# ── Endpoint ──────────────────────────────────────────────────────────────────

@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Dispatcher AI assistant (Claude + tool use)",
    description=(
        "Natural-language interface for the dispatcher. "
        "Claude calls internal tools (fleet stats, order list, recommendations) "
        "and returns a structured reply with optional map data."
    ),
)
async def chat(
    body: ChatRequest,
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    import anthropic
    from app.config import get_settings

    settings = get_settings()
    if not settings.anthropic_api_key:
        return ChatResponse(reply="ANTHROPIC_API_KEY не настроен.")

    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    messages: list[dict] = [
        {"role": m.role, "content": m.content} for m in body.history
    ]
    messages.append({"role": "user", "content": body.message})

    map_data: dict | None = None

    # Agentic loop — allow up to 5 tool-call rounds
    for _ in range(5):
        resp = await client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            system=_SYSTEM,
            tools=_TOOLS,
            messages=messages,
        )

        if resp.stop_reason == "end_turn":
            texts = [b.text for b in resp.content if hasattr(b, "text")]
            return ChatResponse(reply="\n".join(texts).strip(), map_data=map_data)

        if resp.stop_reason != "tool_use":
            break

        # Execute all tool calls in this round
        tool_results = []
        for block in resp.content:
            if block.type != "tool_use":
                continue
            result = await _run_tool(block.name, block.input, db)
            # Capture map_data if tool produced it
            if isinstance(result, dict) and "map_data" in result:
                map_data = result.pop("map_data")
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": str(result),
            })

        messages.append({"role": "assistant", "content": resp.content})
        messages.append({"role": "user", "content": tool_results})

    # Fallback — extract any text from last response
    texts = [b.text for b in resp.content if hasattr(b, "text")]
    return ChatResponse(reply="\n".join(texts).strip() or "Не удалось получить ответ.", map_data=map_data)


# ── Tool implementations ───────────────────────────────────────────────────────

async def _run_tool(name: str, inputs: dict, db: AsyncSession) -> Any:
    if name == "get_fleet_stats":
        return await _fleet_stats(db)
    if name == "list_orders":
        return await _list_orders(db)
    if name == "get_recommendations":
        return await _recommendations(inputs, db)
    return {"error": f"Unknown tool: {name}"}


async def _fleet_stats(db: AsyncSession) -> dict:
    from app.core.fleet_state import get_fleet_state
    from app.core.graph_service import get_graph_service
    from app.core.orders import get_orders_as_tasks

    fleet = await get_fleet_state(db)
    free = sum(1 for v in fleet.vehicles if v.free_at_minutes <= 0)
    svc = get_graph_service()

    try:
        tasks = await get_orders_as_tasks(db)
        order_count = len(tasks)
    except Exception:
        order_count = 0

    return {
        "vehicle_count": fleet.vehicle_count,
        "free_vehicles": free,
        "busy_vehicles": fleet.vehicle_count - free,
        "order_count": order_count,
        "graph_nodes": svc.node_count if svc else 0,
        "graph_edges": svc.edge_count if svc else 0,
    }


async def _list_orders(db: AsyncSession) -> list[dict]:
    from app.core.orders import get_orders_as_tasks

    try:
        tasks = await get_orders_as_tasks(db)
        return [
            {
                "task_id": t["task_id"],
                "destination_uwi": t["destination_uwi"],
                "priority": t["priority"],
                "task_type": t.get("task_type"),
                "duration_hours": t.get("planned_duration_hours"),
            }
            for t in tasks[:25]
        ]
    except Exception as exc:
        return [{"error": str(exc)}]


async def _recommendations(inputs: dict, db: AsyncSession) -> dict:
    import asyncio
    from app.core.graph_service import get_graph_service
    from app.core.fleet_state import get_fleet_state
    from app.core.scoring import score_candidates
    from app.core.llm_reason import generate_reason

    svc = get_graph_service()
    if svc is None:
        return {"error": "Graph not loaded"}

    priority = inputs["priority"]
    uwi = inputs["destination_uwi"]
    task_id = inputs["task_id"]
    duration_hours = float(inputs.get("duration_hours", 4.0))
    task_type = inputs.get("task_type")
    planned_start = datetime.now(tz=timezone.utc)

    well_node = await svc.resolve_well_node(db, uwi)
    if well_node is None:
        return {"error": f"Скважина '{uwi}' не найдена в базе"}

    coords = svc.get_cached_well_coords(uwi)
    well_lon = coords[0] if coords else 0.0
    well_lat = coords[1] if coords else 0.0

    fleet = await get_fleet_state(db)
    candidates = fleet.get_available_vehicles(task_type=task_type)
    if not candidates:
        return {"error": "Нет доступной техники"}

    distances = svc.distances_to_node([v.start_node for v in candidates], well_node)
    ranked = score_candidates(
        candidates=candidates,
        distances=distances,
        task_priority=priority,
        planned_start=planned_start,
        task_type=task_type,
    )

    top3 = ranked[:3]
    reasons = await asyncio.gather(*[
        generate_reason(
            vehicle_name=v.name,
            score=s["score"],
            distance_km=s["distance_km"],
            eta_minutes=s["eta_minutes"],
            free_at_minutes=v.free_at_minutes,
            compatible=s["compatible"],
            task_priority=priority,
            task_type=task_type,
        )
        for v, s in top3
    ])

    units = []
    for (v, s), reason in zip(top3, reasons):
        nc = svc.node_coords_by_id(v.start_node)
        units.append({
            "wialon_id": v.wialon_id,
            "name": v.name,
            "score": round(s["score"], 3),
            "distance_km": round(s["distance_km"], 2),
            "eta_minutes": round(s["eta_minutes"], 1),
            "free_at_minutes": round(v.free_at_minutes, 1),
            "compatible": s["compatible"],
            "reason": reason,
            "pos_lon": nc[0] if nc else v.pos_lon,
            "pos_lat": nc[1] if nc else v.pos_lat,
        })

    return {
        "task_id": task_id,
        "top3": [
            {"name": u["name"], "score": u["score"],
             "distance_km": u["distance_km"], "eta_minutes": u["eta_minutes"],
             "reason": u["reason"]}
            for u in units
        ],
        "map_data": {
            "type": "recommendations",
            "units": units,
            "well_lon": well_lon,
            "well_lat": well_lat,
        },
    }
