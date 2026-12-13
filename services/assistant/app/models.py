from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from shared.db import Base

from .config import settings


class DocumentChunk(Base):
    __tablename__ = "assistant_document_chunks"
    __table_args__ = (
    Index(
        "idx_chunks",
        "embedding",
        postgresql_using = "hnsw",
        postgresql_ops = {"embedding": "vector_cosine_ops"}
    ),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    # "gost" — нормативный документ, "road_doc" — документ дороги (ПОДД, паспорт и т.д.)
    source_type: Mapped[str] = mapped_column(String(32), default="road_doc", index=True)
    document_id: Mapped[str] = mapped_column(String(128), index=True)
    road_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(255), default="Документ")
    page_num: Mapped[int] = mapped_column(Integer, default=1)
    chunk_index: Mapped[int] = mapped_column(Integer, default=0)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(settings.embedding_dim), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
