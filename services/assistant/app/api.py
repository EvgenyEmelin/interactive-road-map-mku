from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import StreamingResponse

from shared.auth import RequireAdmin, RequireEditor

from .schemas import ChatRequest, ChatResponse, IndexedDocumentInfo, IngestTextRequest
from .service import AssistantService, get_assistant_service

router = APIRouter(prefix="/assistant", tags=["assistant"])
ServiceDep = Annotated[AssistantService, Depends(get_assistant_service)]


@router.post("/ingest/pdf", dependencies=[RequireEditor])
async def ingest_pdf(
    service: ServiceDep,
    document_id: str = Form(...),
    title: str = Form("Документ"),
    source_type: str = Form("gost"),
    road_id: str | None = Form(None),
    file: UploadFile = File(...),
) -> dict:
    return await service.ingest_pdf(
        document_id=document_id,
        title=title,
        source_type=source_type,
        road_id=road_id,
        file=file,
    )


@router.post("/ingest/text", dependencies=[RequireEditor])
async def ingest_text(payload: IngestTextRequest, service: ServiceDep) -> dict:
    return await service.ingest_text(payload)


@router.get("/documents", response_model=list[IndexedDocumentInfo])
async def list_indexed_documents(service: ServiceDep) -> list[IndexedDocumentInfo]:
    return await service.list_documents()


@router.delete("/documents/{document_id}", dependencies=[RequireAdmin])
async def delete_indexed_document(document_id: str, service: ServiceDep) -> dict:
    return await service.delete_document(document_id)


@router.post("/chat", response_model=ChatResponse)
async def chat_with_assistant(
    payload: ChatRequest,
    request: Request,
    service: ServiceDep,
) -> ChatResponse:
    return await service.chat(payload, auth_header=request.headers.get("Authorization"))


@router.delete("/chat/{session_id}")
async def reset_chat_session(session_id: str, service: ServiceDep) -> dict:
    return service.reset_session(session_id)

@router.post("/chat/stream")
async def chat_with_assistant_stream(
    payload: ChatRequest,
    request: Request,
    service: ServiceDep,
) -> StreamingResponse:
    return StreamingResponse(
        service.chat_stream(payload, auth_header=request.headers.get("Authorization")),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
