import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request, UploadFile, status

from shared.auth import RequireAdmin, RequireEditor

from .models import Document
from .schemas import DocumentRead
from .service import DocumentService, get_document_service

router = APIRouter(tags=["documents"])
ServiceDep = Annotated[DocumentService, Depends(get_document_service)]


@router.get("/roads/{road_id}/documents", response_model=list[DocumentRead])
async def list_documents(road_id: uuid.UUID, service: ServiceDep) -> list[Document]:
    return await service.list_by_road(road_id)


@router.post(
    "/roads/{road_id}/documents",
    response_model=DocumentRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[RequireEditor],
)
async def upload_document(
    road_id: uuid.UUID,
    request: Request,
    service: ServiceDep,
    file: UploadFile,
    title: str = Form(""),
    doc_type: str = Form("other"),
) -> Document:
    return await service.upload_document(
        road_id=road_id,
        file=file,
        title=title,
        doc_type=doc_type,
        auth_header=request.headers.get("Authorization"),
    )


@router.get("/documents/{doc_id}/download")
async def download_document(doc_id: uuid.UUID, service: ServiceDep):
    return await service.build_download_response(doc_id)


@router.delete(
    "/documents/{doc_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[RequireAdmin],
)
async def delete_document(
    doc_id: uuid.UUID,
    request: Request,
    service: ServiceDep,
) -> None:
    await service.delete_document(
        doc_id=doc_id,
        auth_header=request.headers.get("Authorization"),
    )
