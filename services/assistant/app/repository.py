from typing import Any, cast

from sqlalchemy import CursorResult, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import DocumentChunk
from .schemas import IndexedDocumentInfo


class AssistantRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def replace_document_chunks(
        self,
        *,
        document_id: str,
        chunks: list[DocumentChunk],
    ) -> None:
        await self.db.execute(
            delete(DocumentChunk).where(DocumentChunk.document_id == document_id)
        )
        self.db.add_all(chunks)
        await self.db.commit()

    async def search_similar_chunks(
        self,
        *,
        query_vec: list[float],
        road_id: str | None = None,
        limit: int = 5,
    ) -> list[tuple[DocumentChunk, float]]:
        distance_col = DocumentChunk.embedding.cosine_distance(query_vec).label("distance")
        stmt = select(DocumentChunk, distance_col)
        if road_id:
            stmt = stmt.where(
                (DocumentChunk.source_type == "gost") | (DocumentChunk.road_id == road_id)
            )
        stmt = stmt.order_by(distance_col.asc()).limit(limit)
        rows = (await self.db.execute(stmt)).all()
        return [(chunk, float(dist)) for chunk, dist in rows]

    async def list_documents(self) -> list[IndexedDocumentInfo]:
        stmt = (
            select(
                DocumentChunk.document_id,
                DocumentChunk.title,
                DocumentChunk.source_type,
                DocumentChunk.road_id,
                func.count(DocumentChunk.id).label("chunks_count"),
            )
            .group_by(
                DocumentChunk.document_id,
                DocumentChunk.title,
                DocumentChunk.source_type,
                DocumentChunk.road_id,
            )
            .order_by(DocumentChunk.title)
        )
        rows = (await self.db.execute(stmt)).all()
        return [
            IndexedDocumentInfo(
                document_id=r.document_id,
                title=r.title,
                source_type=r.source_type,
                road_id=r.road_id,
                chunks_count=r.chunks_count,
            )
            for r in rows
        ]

    async def delete_document(self, document_id: str) -> int:
        stmt = delete(DocumentChunk).where(DocumentChunk.document_id == document_id)
        res = cast(CursorResult[Any], await self.db.execute(stmt))
        await self.db.commit()
        return res.rowcount or 0
