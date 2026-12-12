import asyncio
import logging
from functools import lru_cache

from fastembed import TextEmbedding
from gigachat import GigaChat
from gigachat.exceptions import GigaChatException
from gigachat.models import ChatCompletionRequest, ChatMessage

from .config import settings

logger = logging.getLogger(__name__)

@lru_cache(maxsize=1)
def _get_embedder() -> TextEmbedding:
    return TextEmbedding(model_name=settings.embedding_model_name)

def _make_client() -> GigaChat:
    return GigaChat(
        credentials=settings.gigachat_credentials,
        scope=settings.gigachat_scope,
        model=settings.gigachat_model,
        verify_ssl_certs=settings.gigachat_verify_ssl_certs,
        timeout=60.0,
        max_retries=3,
        retry_backoff_factor=0.5,
    )

async def embed_texts(texts: list[str], is_query: bool = False) -> list[list[float]]:
    """Локальная векторизация текста через fastembed (multilingual-e5-small, dim=384)."""
    if not texts:
        return []
    # Для моделей семейства E5 рекомендуется префикс "query: " для запросов и "passage: " для документов
    prefix = "query: " if is_query else "passage: "
    prepared = [f"{prefix}{t}" for t in texts]

    def _encode() -> list[list[float]]:
        embedder = _get_embedder()
        return [vec.tolist() for vec in embedder.embed(prepared, batch_size=16)]

    return await asyncio.to_thread(_encode)

async def generate_answer(system_prompt: str, user_prompt: str) -> str:
    """Генерирует ответ строго по переданному контексту ГОСТ/ПОДД через GigaChat-2."""
    request = ChatCompletionRequest(
        model=settings.gigachat_model,
        messages=[
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=user_prompt),
        ],
        temperature=0.1,
    )
    try:
        async with _make_client() as client:
            response = await client.achat.create(request)
            msg = response.messages[0]
            if isinstance(msg.content, list):
                return "".join(part.text for part in msg.content if getattr(part, "text", None))
            return str(msg.content or "")
    except GigaChatException as e:
        logger.exception("Ошибка вызова GigaChat API: %s", e)
        raise
