import asyncio
import hashlib
import uuid
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db import get_session
from shared.errors import BadRequest, NotFound

from .clients import RoadsClient
from .config import settings
from .models import Document
from .schemas import DocumentRead
from .storage import get_object, put_object, remove_object

router = APIRouter(tags=["documents"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]
roads_client = RoadsClient()

PDF_MAGIC = b"%PDF-"


def _safe_filename(name: str) -> str:
    # отбрасываем путь и опасные символы
    name = name.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    return (
        "".join(c for c in name if c.isprintable() and c not in '<>:"|?*\x00')[:200]
        or "document.pdf"
    )


async def _read_and_hash(upload: UploadFile) -> tuple[int, str]:
    """Считает sha256 и размер; после — перематывает файл в начало."""
    hasher = hashlib.sha256()
    size = 0
    while True:
        chunk = await upload.read(1024 * 1024)
        if not chunk:
            break
        size += len(chunk)
        hasher.update(chunk)
    await upload.seek(0)
    return size, hasher.hexdigest()


@router.get("/roads/{road_id}/documents", response_model=list[DocumentRead])
async def list_documents(road_id: uuid.UUID, db: SessionDep) -> list[Document]:
    stmt = select(Document).where(Document.road_id == road_id).order_by(Document.uploaded_at.desc())
    return list((await db.execute(stmt)).scalars().all())


@router.post(
    "/roads/{road_id}/documents",
    response_model=DocumentRead,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    road_id: uuid.UUID,
    db: SessionDep,
    file: UploadFile,
    title: str = Form(""),
    doc_type: str = Form("other"),
) -> Document:
    if not await roads_client.exists(road_id):
        raise BadRequest(f"Дорога {road_id} не существует")

    if file.content_type != "application/pdf":
        raise BadRequest("Ожидается application/pdf")

    # проверка сигнатуры
    head = await file.read(5)
    await file.seek(0)
    if head != PDF_MAGIC:
        raise BadRequest("Файл не является PDF")

    size, sha = await _read_and_hash(file)
    if size == 0:
        raise BadRequest("Пустой файл")
    if size > settings.max_upload_bytes:
        raise BadRequest(f"Файл больше {settings.max_upload_bytes} байт")

    filename = _safe_filename(file.filename or "document.pdf")
    key = f"road_documents/{road_id}/{uuid.uuid4()}.pdf"

    await put_object(key, file.file, length=size, content_type="application/pdf")

    doc = Document(
        road_id=road_id,
        title=title.strip() or filename,
        filename=filename,
        content_type="application/pdf",
        size_bytes=size,
        doc_type=doc_type,
        storage_key=key,
        checksum_sha256=sha,
    )
    db.add(doc)
    try:
        await db.commit()
    except Exception:
        # не оставлять «сиротский» файл в MinIO
        await remove_object(key)
        raise
    await db.refresh(doc)
    return doc


@router.get("/documents/{doc_id}/download")
async def download_document(doc_id: uuid.UUID, db: SessionDep):
    doc = await db.get(Document, doc_id)
    if doc is None:
        raise NotFound("Документ")

    response = await get_object(doc.storage_key)

    async def iter_chunks():
        try:
            while True:
                data = await asyncio.to_thread(response.read, 1024 * 1024)
                if not data:
                    break
                yield data
        finally:
            response.close()
            response.release_conn()

    headers = {
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(doc.filename)}",
        "Content-Length": str(doc.size_bytes),
    }
    return StreamingResponse(iter_chunks(), media_type=doc.content_type, headers=headers)


@router.delete("/documents/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(doc_id: uuid.UUID, db: SessionDep) -> None:
    doc = await db.get(Document, doc_id)
    if doc is None:
        raise NotFound("Документ")
    key = doc.storage_key
    await db.delete(doc)
    await db.commit()
    await remove_object(key)
