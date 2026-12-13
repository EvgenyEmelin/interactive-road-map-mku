from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.auth import RequireAdmin, RequireEditor
from shared.db import get_session

from .chunker import split_pdf_into_chunks
from .gigachat_client import embed_texts, generate_answer
from .models import DocumentChunk
from .schemas import (
    ChatRequest,
    ChatResponse,
    IndexedDocumentInfo,
    IngestTextRequest,
    SourceChunk,
)

router = APIRouter(prefix="/assistant", tags=["assistant"])

SYSTEM_PROMPT = """Ты — ИИ-ассистент инженера по организации дорожного движения (ОДД) в системе Road Atlas.
Отвечай на вопросы строго на основании приведённых ниже фрагментов нормативных документов (ГОСТ) и проектной документации (ПОДД).
Правила:
1. Обязательно указывай источник и номер страницы в квадратных скобках, например: [ГОСТ Р 52289-2019, стр. 14].
2. Если в приведённых фрагментах нет точного ответа на вопрос, честно скажи об этом и не выдумывай нормативы.
3. Отвечай чётко, структурированно, профессиональным инженерным языком."""


@router.post("/ingest/pdf", dependencies=[RequireEditor])
async def ingest_pdf(
    document_id: str = Form(...),
    title: str = Form("Документ"),
    source_type: str = Form("gost"),
    road_id: str | None = Form(None),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_session),
) -> dict:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Ожидается PDF-файл")

    raw_bytes = await file.read()
    chunks = split_pdf_into_chunks(raw_bytes)
    if not chunks:
        raise HTTPException(
            status_code=400,
            detail="Не удалось извлечь текст из PDF (возможно, это скан без текстового слоя)",
        )

    clean_doc_id = (
        document_id.strip()
        if document_id and document_id.strip() and document_id.strip() != "string"
        else f"{source_type}-{file.filename}"
    )
    clean_title = (
        title.strip()
        if title and title.strip() and title.strip() not in ("string", "Документ")
        else file.filename
    )
    clean_road_id = (
        road_id.strip()
        if source_type != "gost"
        and road_id
        and road_id.strip()
        and road_id.strip() != "string"
        else None
    )

    await db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == clean_doc_id))

    vectors = await embed_texts([c.content for c in chunks], is_query=False)

    for chunk, vec in zip(chunks, vectors, strict=True):
        db.add(
            DocumentChunk(
                source_type=source_type,
                document_id=clean_doc_id,
                road_id=clean_road_id,
                title=clean_title,
                page_num=chunk.page_num,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                embedding=vec,
            )
        )

    await db.commit()
    return {
        "status": "indexed",
        "document_id": clean_doc_id,
        "title": clean_title,
        "chunks_count": len(chunks),
    }


@router.post("/ingest/text", dependencies=[RequireEditor])
async def ingest_text(
    payload: IngestTextRequest,
    db: AsyncSession = Depends(get_session),
) -> dict:
    await db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == payload.document_id))
    vectors = await embed_texts([payload.text], is_query=False)

    db.add(
        DocumentChunk(
            source_type=payload.source_type,
            document_id=payload.document_id,
            road_id=payload.road_id,
            title=payload.title,
            page_num=1,
            chunk_index=0,
            content=payload.text,
            embedding=vectors[0],
        )
    )
    await db.commit()
    return {"status": "indexed", "document_id": payload.document_id, "chunks_count": 1}


@router.get("/documents", response_model=list[IndexedDocumentInfo])
async def list_indexed_documents(
    db: AsyncSession = Depends(get_session),
) -> list[IndexedDocumentInfo]:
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
    rows = (await db.execute(stmt)).all()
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


@router.delete("/documents/{document_id}", dependencies=[RequireAdmin])
async def delete_indexed_document(
    document_id: str,
    db: AsyncSession = Depends(get_session),
) -> dict:
    res = await db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document_id))
    await db.commit()
    return {"status": "deleted", "document_id": document_id, "deleted_chunks": res.rowcount or 0}


@router.post("/chat", response_model=ChatResponse)
async def chat_with_assistant(
    payload: ChatRequest,
    db: AsyncSession = Depends(get_session),
) -> ChatResponse:
    query_vec = (await embed_texts([payload.query], is_query=True))[0]
    distance_col = DocumentChunk.embedding.cosine_distance(query_vec).label("distance")

    stmt = select(DocumentChunk, distance_col)
    if payload.road_id:
        stmt = stmt.where(
            (DocumentChunk.source_type == "gost") | (DocumentChunk.road_id == payload.road_id)
        )
    stmt = stmt.order_by(distance_col.asc()).limit(payload.top_k)

    rows = (await db.execute(stmt)).all()

    if not rows:
        return ChatResponse(
            answer="В базе знаний пока нет загруженных ГОСТов или проектной документации. Загрузите PDF-документы, чтобы я мог отвечать по ним.",
            sources=[],
        )

    sources: list[SourceChunk] = []
    context_blocks: list[str] = []

    for chunk, dist in rows:
        similarity = round(max(0.0, 1.0 - float(dist)), 4)
        sources.append(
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
        context_blocks.append(
            f"--- Источник: {chunk.title} (стр. {chunk.page_num}) ---\n{chunk.content}"
        )

    user_prompt = (
        f"Контекст из базы документов:\n\n"
        f"{chr(10).join(context_blocks)}\n\n"
        f"Вопрос инженера: {payload.query}"
    )

    answer = await generate_answer(SYSTEM_PROMPT, user_prompt)
    return ChatResponse(answer=answer, sources=sources)
