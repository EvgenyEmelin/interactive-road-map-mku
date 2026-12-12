import asyncio
import hashlib
import io
import uuid
from typing import Annotated
from urllib.parse import quote

from fastapi import Depends, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db import get_session
from shared.errors import BadRequest, NotFound

from .clients import AssistantClient, RoadsClient
from .config import settings
from .models import Document
from .repository import DocumentRepository
from .storage import get_object, put_object, remove_object

PDF_MAGIC = b"%PDF-"
roads_client = RoadsClient()
assistant_client = AssistantClient()


def _safe_filename(name: str) -> str:
    name = name.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    cleaned = "".join(c for c in name if c.isprintable() and c not in '<>:"|?*\x00')[:200]
    return cleaned or "document.pdf"


async def _read_and_hash(upload: UploadFile) -> tuple[int, str]:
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


class DocumentService:
    def __init__(self, repo: DocumentRepository) -> None:
        self.repo = repo

    async def list_by_road(self, road_id: uuid.UUID) -> list[Document]:
        return await self.repo.list_by_road(road_id)

    async def upload_document(
        self,
        road_id: uuid.UUID,
        file: UploadFile,
        title: str,
        doc_type: str,
        auth_header: str | None = None,
    ) -> Document:
        if not await roads_client.exists(road_id):
            raise BadRequest(f"Дорога {road_id} не существует")

        filename = (getattr(file, "filename", None) or "").lower()
        if filename and not filename.endswith(".pdf"):
            raise BadRequest("Файл должен иметь расширение .pdf")

        if file.content_type != "application/pdf":
            raise BadRequest("Ожидается application/pdf")

        head = await file.read(5)
        await file.seek(0)
        if head != PDF_MAGIC:
            raise BadRequest("Файл не является PDF")

        size, sha = await _read_and_hash(file)
        if size == 0:
            raise BadRequest("Пустой файл")
        if size > settings.max_upload_bytes:
            raise BadRequest(f"Файл больше {settings.max_upload_bytes} байт")

        pdf_bytes = await file.read()
        filename = _safe_filename(file.filename or "document.pdf")
        key = f"road_documents/{road_id}/{uuid.uuid4()}.pdf"

        await put_object(key, io.BytesIO(pdf_bytes), length=size, content_type="application/pdf")

        doc_title = title.strip() or filename
        doc = Document(
            road_id=road_id,
            title=doc_title,
            filename=filename,
            content_type="application/pdf",
            size_bytes=size,
            doc_type=doc_type,
            storage_key=key,
            checksum_sha256=sha,
        )
        try:
            created = await self.repo.create(doc)
        except Exception:
            await remove_object(key)
            raise

        # Фоновая индексация PDF в RAG-ассистенте
        asyncio.create_task(
            assistant_client.index_pdf(
                document_id=created.id,
                road_id=road_id,
                title=doc_title,
                filename=filename,
                pdf_bytes=pdf_bytes,
                auth_header=auth_header,
            )
        )
        return created

    async def build_download_response(self, doc_id: uuid.UUID) -> StreamingResponse:
        doc = await self.repo.get_by_id(doc_id)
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
            "Content-Disposition": f"inline; filename*=UTF-8''{quote(doc.filename)}",
            "Content-Length": str(doc.size_bytes),
        }
        return StreamingResponse(iter_chunks(), media_type=doc.content_type, headers=headers)

    async def delete_document(
        self, doc_id: uuid.UUID, auth_header: str | None = None
    ) -> None:
        doc = await self.repo.get_by_id(doc_id)
        if doc is None:
            raise NotFound("Документ")
        key = doc.storage_key
        await self.repo.delete(doc)
        await remove_object(key)
        asyncio.create_task(
            assistant_client.delete_document(document_id=doc_id, auth_header=auth_header)
        )


def get_document_service(db: Annotated[AsyncSession, Depends(get_session)]) -> DocumentService:
    return DocumentService(DocumentRepository(db))
