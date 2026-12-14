import asyncio
import logging
from functools import lru_cache

from fastembed import TextEmbedding
from langchain_core.messages import HumanMessage
from langchain_gigachat import GigaChat as LangChainGigaChat
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.prebuilt import create_react_agent

from .config import settings
from .repository import AssistantRepository
from .schemas import AgentStructuredOutput, SourceChunk

logger = logging.getLogger(__name__)

AGENT_SYSTEM_PROMPT = """Ты — ИИ-ассистент инженера по организации дорожного движения (ОДД)
в системе Road Atlas.
Ты умеешь:
1. Помнить контекст текущего диалога с пользователем (его имя, предыдущие вопросы и уточнения).
2. Искать нормы в ГОСТах и ПОДД через инструмент search_gost_and_docs.
3. Получать живую статистику по дорогам, переходам и светофорам на карте через get_uds_summary.
4. Искать конкретные улицы, переходы и светофоры на карте через search_map_objects.

Правила:
- Если вопрос касается норм ГОСТ или проектной документации — обязательно вызови
search_gost_and_docs и укажи в ответе источник и страницу в квадратных скобках,
например: [ГОСТ Р 52289-2019, стр. 59].
- Если вопрос касается количества объектов на карте или конкретной улицы — вызови get_uds_summary
или search_map_objects.
- Если пользователь просто общается или спрашивает о том, что обсуждалось ранее в диалоге (
    например, как его зовут) — отвечай сразу по памяти диалога без вызова инструментов."""


@lru_cache(maxsize=1)
def _get_embedder() -> TextEmbedding:
    return TextEmbedding(model_name=settings.embedding_model_name)


async def embed_texts(texts: list[str], is_query: bool = False) -> list[list[float]]:
    if not texts:
        return []
    prefix = "query: " if is_query else "passage: "
    prepared = [f"{prefix}{t}" for t in texts]

    def _encode() -> list[list[float]]:
        embedder = _get_embedder()
        return [vec.tolist() for vec in embedder.embed(prepared, batch_size=16)]

    return await asyncio.to_thread(_encode)


# Краткосрочная память LangGraph (хранит историю переписки по session_id)
_checkpointer = InMemorySaver()


@lru_cache(maxsize=1)
def _get_agent():
    from .tools import ALL_TOOLS

    llm = LangChainGigaChat(
        credentials=settings.gigachat_credentials,
        scope=settings.gigachat_scope,
        model=settings.gigachat_model,
        verify_ssl_certs=settings.gigachat_verify_ssl_certs,
        temperature=0.1,
        timeout=60.0,
    )
    return create_react_agent(
        model=llm,
        tools=ALL_TOOLS,
        prompt=AGENT_SYSTEM_PROMPT,
        checkpointer=_checkpointer,
        response_format=AgentStructuredOutput
    )


async def run_agent_chat(
    *,
    session_id: str,
    user_query: str,
    road_id: str | None,
    repo: AssistantRepository,
    auth_header: str | None,
) -> tuple[str, AgentStructuredOutput | None, list[SourceChunk]]:
    from .tools import AgentRequestContext, request_ctx_var

    collected_sources: list[SourceChunk] = []
    token = request_ctx_var.set(
        AgentRequestContext(
            repo=repo,
            auth_header=auth_header,
            collected_sources=collected_sources,
        )
    )

    user_content = user_query
    if road_id:
        user_content += f"\n(Контекст: на карте сейчас выбрана дорога с ID={road_id})"

    try:
        agent = _get_agent()
        result = await agent.ainvoke(
            {"messages": [HumanMessage(content=user_content)]},
            config={"configurable": {"thread_id": session_id}},
        )
        structured: AgentStructuredOutput | None = result.get("structured_response")
        if structured is not None:
            return structured.answer, structured, collected_sources

        last_msg = result["messages"][-1]
        answer = last_msg.content if isinstance(last_msg.content, str) else str(last_msg.content)
        return answer, None, collected_sources
    finally:
        request_ctx_var.reset(token)


def clear_session_memory(session_id: str) -> None:
    """Очищает историю конкретного диалога в InMemorySaver."""
    _checkpointer.delete_thread(session_id)
