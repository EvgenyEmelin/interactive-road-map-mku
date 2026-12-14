import json
import logging
import operator
import os
from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Annotated, Literal

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langchain_gigachat import GigaChat as LangChainGigaChat
from langfuse import get_client
from langfuse.langchain import CallbackHandler
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from typing_extensions import TypedDict

from .config import settings
from .repository import AssistantRepository
from .schemas import AgentStructuredOutput, SourceChunk
from .tools import ALL_TOOLS, AgentContext

logger = logging.getLogger(__name__)

AGENT_SYSTEM_PROMPT = """Ты — ИИ-ассистент инженера по организации дорожного движения (ОДД) в системе Road Atlas.
Ты умеешь:
1. Помнить контекст текущего диалога с пользователем (его имя, предыдущие вопросы и уточнения).
2. Искать нормы в ГОСТах и ПОДД через инструмент search_gost_and_docs.
3. Получать живую статистику по дорогам, переходам и светофорам на карте через get_uds_summary.
4. Искать конкретные улицы, переходы и светофоры на карте через search_map_objects.

Правила:
- Если вопрос касается норм ГОСТ или проектной документации — обязательно вызови search_gost_and_docs и укажи в ответе источник и страницу в квадратных скобках, например: [ГОСТ Р 52289-2019, стр. 59].
- Если вопрос касается количества объектов на карте или конкретной улицы — вызови get_uds_summary или search_map_objects.
- Если пользователь просто общается или спрашивает о том, что обсуждалось ранее в диалоге (например, как его зовут) — отвечай сразу по памяти диалога без вызова инструментов."""

TOOL_STATUS_LABELS = {
    "search_gost_and_docs": "Ищу нормы в ГОСТах и ПОДД…",
    "get_uds_summary": "Собираю статистику по дорогам, переходам и светофорам…",
    "search_map_objects": "Ищу объекты на карте…",
}


def _merge_sources(left: list[SourceChunk], right: list[SourceChunk]) -> list[SourceChunk]:
    """Сбрасывает источники при пустом right (новый ход) и объединяет без дубликатов."""
    if not right:
        return []
    seen = {(s.document_id, s.chunk_index) for s in (left or [])}
    merged = list(left or [])
    for item in right:
        key = (item.document_id, item.chunk_index)
        if key not in seen:
            seen.add(key)
            merged.append(item)
    return merged


class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    sources: Annotated[list[SourceChunk], _merge_sources]
    structured_response: AgentStructuredOutput | None


def _build_llm() -> LangChainGigaChat:
    return LangChainGigaChat(
        credentials=settings.gigachat_credentials,
        scope=settings.gigachat_scope,
        model=settings.gigachat_model,
        verify_ssl_certs=settings.gigachat_verify_ssl_certs,
        temperature=0.1,
        timeout=60.0,
    )


async def agent_node(state: AgentState) -> dict:
    """Основной узел рассуждения: решает, вызвать ли инструмент или сформировать ответ."""
    llm_with_tools = _build_llm().bind_tools(ALL_TOOLS)
    messages = [SystemMessage(content=AGENT_SYSTEM_PROMPT), *state["messages"]]
    response = await llm_with_tools.ainvoke(messages)
    return {"messages": [response]}


def should_continue(state: AgentState) -> Literal["tools", "format_response"]:
    """Условное ребро (Conditional Edge): проверяем наличие tool_calls в последнем сообщении."""
    last_msg = state["messages"][-1]
    if isinstance(last_msg, AIMessage) and getattr(last_msg, "tool_calls", None):
        return "tools"
    return "format_response"


async def format_response_node(state: AgentState) -> dict:
    """Финальный узел: приводит ответ ассистента к Pydantic-схеме AgentStructuredOutput."""
    last_msg = state["messages"][-1]
    raw_text = last_msg.content if isinstance(last_msg.content, str) else str(last_msg.content)

    # Если инструментов не вызывалось (обычный разговор / приветствие / память имени),
    # не тратим лишний запрос к LLM на структурирование
    if not state.get("sources") and not any(
        isinstance(m, AIMessage) and getattr(m, "tool_calls", None)
        for m in state["messages"][-4:]
    ):
        return {
            "structured_response": AgentStructuredOutput(
                answer=raw_text,
                norm_references=[],
                findings=[],
                recommendations=[],
            )
        }

    try:
        structured_llm = _build_llm().with_structured_output(AgentStructuredOutput)
        prompt = (
            "Преобразуй следующий ответ ИИ-ассистента ОДД в структурированный формат JSON "
            "строго по схеме (сохрани все цифры, ссылки на ГОСТы, страницы и рекомендации):\n\n"
            f"{raw_text}"
        )
        structured = await structured_llm.ainvoke([HumanMessage(content=prompt)])
        if isinstance(structured, AgentStructuredOutput):
            return {"structured_response": structured}
    except Exception as e:
        logger.warning("Не удалось привести ответ к AgentStructuredOutput, возвращаем текст: %s", e)

    return {
        "structured_response": AgentStructuredOutput(
            answer=raw_text,
            norm_references=[],
            findings=[],
            recommendations=[],
        )
    }


_checkpointer = InMemorySaver()


@lru_cache(maxsize=1)
def get_compiled_graph():
    builder = StateGraph(AgentState, context_schema=AgentContext)

    builder.add_node("agent", agent_node)
    builder.add_node("tools", ToolNode(ALL_TOOLS))
    builder.add_node("format_response", format_response_node)

    builder.add_edge(START, "agent")
    builder.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "format_response": "format_response",
        },
    )
    builder.add_edge("tools", "agent")
    builder.add_edge("format_response", END)

    return builder.compile(checkpointer=_checkpointer)


async def run_agent_graph(
    *,
    session_id: str,
    user_query: str,
    road_id: str | None,
    repo: AssistantRepository,
    auth_header: str | None,
) -> tuple[str, AgentStructuredOutput | None, list[SourceChunk]]:
    user_content = user_query
    if road_id:
        user_content += f"\n(Контекст: на карте сейчас выбрана дорога с ID={road_id})"

    graph = get_compiled_graph()
    ctx = AgentContext(repo=repo, auth_header=auth_header)

    callbacks = []
    langfuse_enabled = bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))
    if langfuse_enabled:
        callbacks.append(CallbackHandler())

    try:
        result = await graph.ainvoke(
            {
                "messages": [HumanMessage(content=user_content)],
                "sources": [],
                "structured_response": None,
            },
            config={
                "configurable": {"thread_id": session_id},
                "callbacks": callbacks,
                "metadata": {
                    "langfuse_session_id": session_id,
                    "langfuse_tags": ["road-atlas", "odd-assistant"],
                    **({"road_id": road_id} if road_id else {}),
                },
            },
            context=ctx,
        )
    finally:
        if langfuse_enabled:
            get_client().flush()

    structured: AgentStructuredOutput | None = result.get("structured_response")
    sources: list[SourceChunk] = result.get("sources") or []

    if structured is not None:
        return structured.answer, structured, sources

    last_msg = result["messages"][-1]
    answer = last_msg.content if isinstance(last_msg.content, str) else str(last_msg.content)
    return answer, None, sources


def clear_session_memory(session_id: str) -> None:
    _checkpointer.delete_thread(session_id)


def _sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

async def stream_agent_graph(
    *,
    session_id: str,
    user_query: str,
    road_id: str | None,
    repo: AssistantRepository,
    auth_header: str | None,
) -> AsyncIterator[str]:
    user_content = user_query
    if road_id:
        user_content += f"\n(Контекст: на карте сейчас выбрана дорога с ID={road_id})"

    graph = get_compiled_graph()
    ctx = AgentContext(repo=repo, auth_header=auth_header)

    yield _sse_event("status", {"text": "Анализирую запрос…"})

    final_answer = ""
    final_structured: AgentStructuredOutput | None = None
    final_sources: list[SourceChunk] = []

    try:
        async for ev in graph.astream_events(
            {
                "messages": [HumanMessage(content=user_content)],
                "sources": [],
                "structured_response": None,
            },
            config={"configurable": {"thread_id": session_id}},
            context=ctx,
            version="v2",
        ):
            kind = ev.get("event")
            name = ev.get("name", "")
            meta = ev.get("metadata") or {}
            node = meta.get("langgraph_node", "")

            if kind == "on_tool_start" and name in TOOL_STATUS_LABELS:
                yield _sse_event("status", {"text": TOOL_STATUS_LABELS[name]})

            elif kind == "on_chat_model_stream" and node == "agent":
                chunk = ev["data"].get("chunk")
                # Стримим текст только если это не вызов инструмента
                if chunk and not getattr(chunk, "tool_call_chunks", None):
                    token = chunk.content if isinstance(chunk.content, str) else ""
                    if token:
                        final_answer += token
                        yield _sse_event("token", {"text": token})

            elif kind == "on_chain_start" and name == "format_response":
                yield _sse_event("status", {"text": "Структурирую ответ…"})

            elif kind == "on_chain_end" and name == "LangGraph":
                output = ev["data"].get("output") or {}
                final_structured = output.get("structured_response")
                final_sources = output.get("sources") or []
                if final_structured is not None:
                    final_answer = final_structured.answer

        yield _sse_event(
            "done",
            {
                "answer": final_answer,
                "structured": final_structured.model_dump() if final_structured else None,
                "sources": [s.model_dump() for s in final_sources],
            },
        )
    except Exception as e:
        logger.exception("Ошибка стриминга агента")
        yield _sse_event("error", {"message": str(e)})