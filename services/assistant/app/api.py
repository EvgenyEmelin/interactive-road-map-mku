import io

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db import get_session

from .models import DocumentChunk
from .schemas import ChatRequest, ChatResponse, IngestTextRequest, SourceChunk

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/ingest/pdf")
async def ingest_pdf(
    document_id: str = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_session),
) -> dict:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Ожидается PDF-файл")

    raw_bytes = await file.read()
    reader = PdfReader(io.BytesIO(raw_bytes))
    full_text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()

    if not full_text:
        raise HTTPException(status_code=400, detail="Не удалось извлечь текст из PDF")

    # Заглушка вектора до подключения эмбеддингов GigaChat
    dummy_vector = [0.0] * 1024
    chunk = DocumentChunk(
        document_id=document_id,
        chunk_index=0,
        content=full_text[:4000],
        embedding=dummy_vector,
    )
    db.add(chunk)
    await db.commit()

    return {"status": "indexed", "document_id": document_id, "chars": len(full_text)}


@router.post("/ingest/text")
async def ingest_text(
    payload: IngestTextRequest,
    db: AsyncSession = Depends(get_session),
) -> dict:
    dummy_vector = [0.0] * 1024
    chunk = DocumentChunk(
        document_id=payload.document_id,
        chunk_index=0,
        content=payload.text,
        embedding=dummy_vector,
    )
    db.add(chunk)
    await db.commit()
    return {"status": "indexed", "document_id": payload.document_id}


@router.post("/chat", response_model=ChatResponse)
async def chat_with_assistant(
    payload: ChatRequest,
    db: AsyncSession = Depends(get_session),
) -> ChatResponse:
    stmt = select(DocumentChunk).limit(payload.top_k)
    result = await db.execute(stmt)
    chunks = result.scalars().all()

    sources = [
        SourceChunk(
            document_id=c.document_id,
            chunk_index=c.chunk_index,
            content=c.content[:300],
            score=0.0,
        )
        for c in chunks
    ]
    return ChatResponse(
        answer=f"Получен запрос: '{payload.query}'. Найдено фрагментов в базе: {len(sources)}.",
        sources=sources,
    )
