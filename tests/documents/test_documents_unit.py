"""Юнит-тесты микросервиса documents (сервисный уровень)."""

from datetime import datetime, UTC
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import UploadFile
from pydantic import ValidationError

from services.documents.app.models import Document
from services.documents.app.repository import DocumentRepository
from services.documents.app.schemas import DocumentRead
from services.documents.app.service import (
    DocumentService,
    get_document_service,
    _safe_filename,
    _read_and_hash,
)
from services.documents.app.storage import put_object, get_object, remove_object


# ---------------------------------------------------------------------------
# Фикстуры
# ---------------------------------------------------------------------------


@pytest.fixture
def repo():
    """Мок DocumentRepository."""
    r = MagicMock(spec=DocumentRepository)
    r.list_by_road = AsyncMock(return_value=[])
    r.get_by_id = AsyncMock(return_value=None)
    r.create = AsyncMock()
    r.delete = AsyncMock()
    return r


@pytest.fixture
def service(repo):
    """DocumentService с замоканным репозиторием."""
    return DocumentService(repo)


@pytest.fixture
def sample_document():
    """Пример документа."""
    return Document(
        id=uuid4(),
        road_id=uuid4(),
        title="Паспорт",
        filename="passport.pdf",
        content_type="application/pdf",
        size_bytes=1024,
        doc_type="passport",
        storage_key="road_documents/uuid.pdf",
        checksum_sha256="abc123",
        uploaded_at=datetime.now(UTC),
    )


@pytest.fixture
def sample_document_read():
    """Пример DocumentRead."""
    return DocumentRead(
        id=uuid4(),
        road_id=uuid4(),
        title="Паспорт",
        filename="passport.pdf",
        content_type="application/pdf",
        size_bytes=1024,
        doc_type="passport",
        uploaded_at=datetime.now(UTC),
    )


# ---------------------------------------------------------------------------
# Тесты вспомогательных функций
# ---------------------------------------------------------------------------


class TestHelpers:
    def test_safe_filename_normal(self):
        assert _safe_filename("document.pdf") == "document.pdf"

    def test_safe_filename_with_path(self):
        assert _safe_filename("/some/path/document.pdf") == "document.pdf"

    def test_safe_filename_dangerous_chars(self):
        result = _safe_filename('bad<>:"|?*.pdf')
        assert "<" not in result
        assert ">" not in result
        assert ":" not in result

    def test_safe_filename_empty(self):
        assert _safe_filename("") == "document.pdf"



# ---------------------------------------------------------------------------
# Тесты DocumentService (list_by_road)
# ---------------------------------------------------------------------------


class TestDocumentServiceList:
    async def test_list_by_road(self, service, repo, sample_document):
        repo.list_by_road.return_value = [sample_document]
        result = await service.list_by_road(sample_document.road_id)
        assert len(result) == 1
        repo.list_by_road.assert_awaited_once_with(sample_document.road_id)


# ---------------------------------------------------------------------------
# Тесты схем
# ---------------------------------------------------------------------------


class TestDocumentSchemas:
    def test_document_read_valid(self, sample_document_read):
        assert sample_document_read.id is not None
        assert sample_document_read.content_type == "application/pdf"
        assert sample_document_read.size_bytes == 1024

    def test_document_read_from_attributes(self, sample_document):
        obj = DocumentRead.model_validate(sample_document)
        assert obj.title == "Паспорт"
        assert obj.filename == "passport.pdf"


# ---------------------------------------------------------------------------
# Тесты DocumentService (upload_document)
# ---------------------------------------------------------------------------


class TestDocumentServiceUpload:
    async def test_upload_document_success(self, service, repo, sample_document):
        repo.create.return_value = sample_document
        road_id = sample_document.road_id

        upload = MagicMock(spec=UploadFile)
        upload.content_type = "application/pdf"
        upload.filename = "passport.pdf"
        upload.file = BytesIO(b"%PDF-1.4 fake pdf")
        upload.read = AsyncMock(side_effect=[b"%PDF-", b"1.4 fake pdf", b""])
        upload.seek = AsyncMock()

        with patch(
            "services.documents.app.service.roads_client.exists",
            new=AsyncMock(return_value=True),
        ), patch(
            "services.documents.app.service.put_object", new=AsyncMock()
        ), patch(
            "services.documents.app.service._read_and_hash",
            new=AsyncMock(return_value=(100, "sha256hash")),
        ):
            result = await service.upload_document(
                road_id=road_id, file=upload, title="Паспорт", doc_type="passport"
            )

        assert result == sample_document
        repo.create.assert_awaited_once()

    async def test_upload_document_road_not_exists(self, service, repo):
        road_id = uuid4()
        upload = MagicMock(spec=UploadFile)
        upload.content_type = "application/pdf"

        with patch(
            "services.documents.app.service.roads_client.exists",
            new=AsyncMock(return_value=False),
        ):
            from shared.errors import BadRequest

            with pytest.raises(BadRequest, match="не существует"):
                await service.upload_document(
                    road_id=road_id, file=upload, title="X", doc_type="other"
                )

    async def test_upload_document_wrong_content_type(self, service, repo):
        road_id = uuid4()
        upload = MagicMock(spec=UploadFile)
        upload.content_type = "image/png"

        with patch(
            "services.documents.app.service.roads_client.exists",
            new=AsyncMock(return_value=True),
        ):
            from shared.errors import BadRequest

            with pytest.raises(BadRequest, match="application/pdf"):
                await service.upload_document(
                    road_id=road_id, file=upload, title="X", doc_type="other"
                )

    async def test_upload_document_not_pdf_magic(self, service, repo):
        road_id = uuid4()
        upload = MagicMock(spec=UploadFile)
        upload.content_type = "application/pdf"
        upload.filename = "fake.pdf"
        upload.read = AsyncMock(side_effect=[b"Not a PDF", b""])
        upload.seek = AsyncMock()

        with patch(
            "services.documents.app.service.roads_client.exists",
            new=AsyncMock(return_value=True),
        ):
            from shared.errors import BadRequest

            with pytest.raises(BadRequest, match="не является PDF"):
                await service.upload_document(
                    road_id=road_id, file=upload, title="X", doc_type="other"
                )

    async def test_upload_document_empty_file(self, service, repo):
        road_id = uuid4()
        upload = MagicMock(spec=UploadFile)
        upload.content_type = "application/pdf"
        upload.filename = "empty.pdf"
        upload.read = AsyncMock(return_value=b"%PDF-")
        upload.seek = AsyncMock()

        with patch(
            "services.documents.app.service.roads_client.exists",
            new=AsyncMock(return_value=True),
        ), patch(
            "services.documents.app.service._read_and_hash",
            new=AsyncMock(return_value=(0, "sha")),
        ):
            from shared.errors import BadRequest

            with pytest.raises(BadRequest, match="Пустой файл"):
                await service.upload_document(
                    road_id=road_id, file=upload, title="X", doc_type="other"
                )


# ---------------------------------------------------------------------------
# Тесты DocumentService (build_download_response)
# ---------------------------------------------------------------------------


class TestDocumentServiceDownload:
    async def test_build_download_response_found(self, service, repo, sample_document):
        repo.get_by_id.return_value = sample_document

        mock_response = MagicMock()
        mock_response.read = MagicMock(return_value=b"%PDF-1.4 data")

        with patch(
            "services.documents.app.service.get_object",
            new=AsyncMock(return_value=mock_response),
        ):
            result = await service.build_download_response(sample_document.id)

        assert result.media_type == "application/pdf"
        assert "Content-Disposition" in result.headers

    async def test_build_download_response_not_found(self, service, repo):
        repo.get_by_id.return_value = None
        from shared.errors import NotFound

        with pytest.raises(NotFound, match="Документ"):
            await service.build_download_response(uuid4())


# ---------------------------------------------------------------------------
# Тесты DocumentService (delete_document)
# ---------------------------------------------------------------------------


class TestDocumentServiceDelete:
    async def test_delete_document_success(self, service, repo, sample_document):
        repo.get_by_id.return_value = sample_document

        with patch(
            "services.documents.app.service.remove_object", new=AsyncMock()
        ):
            await service.delete_document(sample_document.id)

        repo.delete.assert_awaited_once_with(sample_document)

    async def test_delete_document_not_found(self, service, repo):
        repo.get_by_id.return_value = None
        from shared.errors import NotFound

        with pytest.raises(NotFound, match="Документ"):
            await service.delete_document(uuid4())


# ---------------------------------------------------------------------------
# Тест зависимости get_document_service
# ---------------------------------------------------------------------------


class TestGetDocumentService:
    def test_get_document_service_callable(self):
        assert callable(get_document_service)
        import inspect
        sig = inspect.signature(get_document_service)
        assert "db" in sig.parameters