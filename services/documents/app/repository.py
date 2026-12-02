import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Document


class DocumentRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_by_road(self, road_id: uuid.UUID) -> list[Document]:
        stmt = (
            select(Document)
            .where(Document.road_id == road_id)
            .order_by(Document.uploaded_at.desc())
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def get_by_id(self, doc_id: uuid.UUID) -> Document | None:
        return await self.db.get(Document, doc_id)

    async def create(self, doc: Document) -> Document:
        self.db.add(doc)
        await self.db.commit()
        await self.db.refresh(doc)
        return doc

    async def delete(self, doc: Document) -> None:
        await self.db.delete(doc)
        await self.db.commit()
