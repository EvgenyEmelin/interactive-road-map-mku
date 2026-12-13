"""API-уровневые тесты загрузки/скачивания/удаления PDF (services/documents).

Реальный ``DocumentService`` проверяется end-to-end на уровне эндпоинта,
внешние вызовы (roads-service, MinIO, assistant-service) мокируются.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from fastapi import FastAPI, UploadFile
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from services.documents.app.api import router as documents_router
from services.documents.app.models import Document
from services.documents.app.repository import DocumentRepository
from services.documents.app.service import DocumentService, get_document_service
from shared.auth import TokenUser, get_current_token_user
from shared.db import get_session

EDITOR = TokenUser(id=uuid4(), email="editor@example.com", role="editor")
ADMIN = TokenUser(id=uuid4(), email="admin@example.com", role="admin")
VIEWER = TokenUser(id=uuid4(), email="viewer@example.com", role="viewer")

NOW = datetime.now()
ROAD_ID = uuid4()


@asynccontextmanager  # noqa: F821 (импортировано ниже)
async def _override_session() -> AsyncIterator[AsyncSession]:
    session = MagicMock(spec=AsyncSession)
    session.get = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.add = MagicMock()
    session.delete = AsyncMock()
    yield session


def make_app(token_user: TokenUser | None = None):
    app = FastAPI()
    app.include_router(documents_router)
    app.dependency_overrides[get_session] = _override_session
    if token_user is not None:
        app.dependency_overrides[get_current_token_user] = lambda: token_user
    return app


@asynccontextmanager
async def _test_client(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        yield client


def _service():
    repo = MagicMock(spec=DocumentRepository)
    created = Document(
        id=uuid4(),
        road_id=ROAD_ID,
        title="Паспорт",
        filename="passport.pdf",
        content_type="application/pdf",
        size_bytes=100,
        doc_type="passport",
        storage_key="road_documents/x.pdf",
        checksum_sha256="sha",
        uploaded_at=NOW,
    )
    repo.create = AsyncMock(return_value=created)
    repo.get_by_id = AsyncMock(return_value=created)
    repo.delete = AsyncMock()
    return DocumentService(repo)


def _upload_file(content_type="application/pdf", filename="passport.pdf"):
    upload = MagicMock(spec=UploadFile)
    upload.content_type = content_type
    upload.filename = filename
    upload.read = AsyncMock(side_effect=[b"%PDF-", b"pdf bytes"])
    upload.seek = AsyncMock()
    return upload


# ---------------------------------------------------------------------------
# upload_document
# ---------------------------------------------------------------------------


class TestUploadDocumentApi:
    async def test_upload_success(self):
        app = make_app(token_user=EDITOR)
        service = _service()
        app.dependency_overrides[get_document_service] = lambda: service

        with (
            patch(
                "services.documents.app.service.roads_client.exists",
                new=AsyncMock(return_value=True),
            ),
            patch(
                "services.documents.app.service.put_object", new=AsyncMock()
            ),
            patch(
                "services.documents.app.service._read_and_hash",
                new=AsyncMock(return_value=(100, "sha256hash")),
            ),
            patch(
                "services.documents.app.service.assistant_client.index_pdf",
                new=AsyncMock(),
            ),
        ):
            async with _test_client(app) as client:
                files = {"file": ("passport.pdf", b"%PDF-1.4 fake", "application/pdf")}
                data = {"title": "Паспорт", "doc_type": "passport"}
                r = await client.post(
                    f"/roads/{ROAD_ID}/documents", files=files, data=data
                )

        assert r.status_code == 201, r.text
        body = r.json()
        assert body["title"] == "Паспорт"
        assert body["content_type"] == "application/pdf"

    async def test_upload_wrong_content_type(self):
        app = make_app(token_user=EDITOR)
        service = _service()
        app.dependency_overrides[get_document_service] = lambda: service

        with patch(
            "services.documents.app.service.roads_client.exists",
            new=AsyncMock(return_value=True),
        ):
            async with _test_client(app) as client:
                files = {"file": ("file.pdf", b"not pdf", "image/png")}
                r = await client.post(
                    f"/roads/{ROAD_ID}/documents", files=files
                )

        assert r.status_code == 400
        assert "application/pdf" in r.text

    async def test_upload_not_pdf_magic(self):
        app = make_app(token_user=EDITOR)
        service = _service()
        app.dependency_overrides[get_document_service] = lambda: service

        with patch(
            "services.documents.app.service.roads_client.exists",
            new=AsyncMock(return_value=True),
        ):
            async with _test_client(app) as client:
                files = {"file": ("fake.pdf", b"Not a PDF", "application/pdf")}
                r = await client.post(
                    f"/roads/{ROAD_ID}/documents", files=files
                )

        assert r.status_code == 400
        assert "не является PDF" in r.text

    async def test_upload_road_not_exists(self):
        app = make_app(token_user=EDITOR)
        service = _service()
        app.dependency_overrides[get_document_service] = lambda: service

        with patch(
            "services.documents.app.service.roads_client.exists",
            new=AsyncMock(return_value=False),
        ):
            async with _test_client(app) as client:
                files = {"file": ("passport.pdf", b"%PDF-1.4 fake", "application/pdf")}
                r = await client.post(
                    f"/roads/{ROAD_ID}/documents", files=files
                )

        assert r.status_code == 400
        assert "не существует" in r.text

    async def test_upload_viewer_forbidden(self):
        app = make_app(token_user=VIEWER)
        async with _test_client(app) as client:
            files = {"file": ("passport.pdf", b"%PDF-1.4 fake", "application/pdf")}
            r = await client.post(
                f"/roads/{ROAD_ID}/documents", files=files
            )
        assert r.status_code == 403


# ---------------------------------------------------------------------------
# download_document
# ---------------------------------------------------------------------------


class TestDownloadDocumentApi:
    async def test_download_success(self):
        app = make_app(token_user=VIEWER)
        service = _service()
        app.dependency_overrides[get_document_service] = lambda: service
        doc_id = service.repo.get_by_id.return_value.id

        mock_response = MagicMock()
        mock_response.read = MagicMock(side_effect=[b"%PDF-1.4 data", b""])

        with patch(
            "services.documents.app.service.get_object",
            new=AsyncMock(return_value=mock_response),
        ):
            async with _test_client(app) as client:
                r = await client.get(f"/documents/{doc_id}/download")

        assert r.status_code == 200
        assert r.headers.get("content-type") == "application/pdf"

    async def test_download_not_found(self):
        app = make_app(token_user=VIEWER)
        service = _service()
        service.repo.get_by_id = AsyncMock(return_value=None)
        app.dependency_overrides[get_document_service] = lambda: service

        async with _test_client(app) as client:
            r = await client.get(f"/documents/{uuid4()}/download")

        assert r.status_code == 404


# ---------------------------------------------------------------------------
# delete_document
# ---------------------------------------------------------------------------


class TestDeleteDocumentApi:
    async def test_delete_success_admin(self):
        app = make_app(token_user=ADMIN)
        service = _service()
        app.dependency_overrides[get_document_service] = lambda: service
        doc_id = service.repo.get_by_id.return_value.id

        with patch(
            "services.documents.app.service.remove_object", new=AsyncMock()
        ), patch(
            "services.documents.app.service.assistant_client.delete_document",
            new=AsyncMock(),
        ):
            async with _test_client(app) as client:
                r = await client.delete(f"/documents/{doc_id}")

        assert r.status_code == 204

    async def test_delete_not_found(self):
        app = make_app(token_user=ADMIN)
        service = _service()
        service.repo.get_by_id = AsyncMock(return_value=None)
        app.dependency_overrides[get_document_service] = lambda: service

        async with _test_client(app) as client:
            r = await client.delete(f"/documents/{uuid4()}")

        assert r.status_code == 404

    async def test_delete_editor_forbidden(self):
        app = make_app(token_user=EDITOR)
        async with _test_client(app) as client:
            r = await client.delete(f"/documents/{uuid4()}")
        assert r.status_code == 403


