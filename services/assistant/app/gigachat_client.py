import asyncio
from functools import lru_cache

from fastembed import TextEmbedding

from .config import settings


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
