from typing import Annotated, Any

from fastapi import Depends, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db import get_session
from shared.errors import BadRequest

from .chunker import split_pdf_into_chunks
from .gigachat_client import embed_texts
from .graph import clear_session_memory, run_agent_graph, stream_agent_graph
from .models import DocumentChunk
from .repository import AssistantRepository
from .schemas import (
    AgentStructuredOutput,
    ChatRequest,
    ChatResponse,
    IndexedDocumentInfo,
    IngestTextRequest,
)


class AssistantService:
    def __init__(self, repo: AssistantRepository) -> None:
        self.repo = repo

    async def ingest_pdf(
        self,
        *,
        document_id: str,
        title: str,
        source_type: str,
        road_id: str | None,
        file: UploadFile,
    ) -> dict:
        if not file.filename or not file.filename.lower().endswith(".pdf"):
            raise BadRequest("Ожидается PDF-файл")

        raw_bytes = await file.read()
        chunks = split_pdf_into_chunks(raw_bytes)
        if not chunks:
            raise BadRequest("Не удалось извлечь текст из PDF (возможно, это скан без текстового слоя)")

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

        vectors = await embed_texts([c.content for c in chunks], is_query=False)
        models = [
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
            for chunk, vec in zip(chunks, vectors, strict=True)
        ]

        await self.repo.replace_document_chunks(document_id=clean_doc_id, chunks=models)
        return {
            "status": "indexed",
            "document_id": clean_doc_id,
            "title": clean_title,
            "chunks_count": len(models),
        }

    async def ingest_text(self, payload: IngestTextRequest) -> dict:
        vectors = await embed_texts([payload.text], is_query=False)
        chunk = DocumentChunk(
            source_type=payload.source_type,
            document_id=payload.document_id,
            road_id=payload.road_id,
            title=payload.title,
            page_num=1,
            chunk_index=0,
            content=payload.text,
            embedding=vectors[0],
        )
        await self.repo.replace_document_chunks(document_id=payload.document_id, chunks=[chunk])
        return {"status": "indexed", "document_id": payload.document_id, "chunks_count": 1}

    async def list_documents(self) -> list[IndexedDocumentInfo]:
        return await self.repo.list_documents()

    async def delete_document(self, document_id: str) -> dict:
        deleted = await self.repo.delete_document(document_id)
        return {"status": "deleted", "document_id": document_id, "deleted_chunks": deleted}

    async def chat(self, payload: ChatRequest, auth_header: str | None) -> ChatResponse:
        answer: str
        structured: AgentStructuredOutput | None
        sources: list[Any]

        answer, structured, sources = await run_agent_graph(
           session_id=payload.session_id,
           user_query=payload.query,
           road_id=payload.road_id,
           repo=self.repo,
           auth_header=auth_header,
        )
        return ChatResponse(answer=answer, structured=structured, sources=sources)

    def reset_session(self, session_id: str) -> dict:
        clear_session_memory(session_id)
        return {"status": "cleared", "session_id": session_id}

    def chat_stream(self, payload: ChatRequest, auth_header: str | None):
        return stream_agent_graph(
            session_id=payload.session_id,
            user_query=payload.query,
            road_id=payload.road_id,
            repo=self.repo,
            auth_header=auth_header,
        )

def get_assistant_service(
    db: Annotated[AsyncSession, Depends(get_session)],
) -> AssistantService:
    return AssistantService(AssistantRepository(db))

