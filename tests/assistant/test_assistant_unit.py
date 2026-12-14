"""Юнит-тесты сервиса и репозитория assistant (services/assistant/app).

Внешние зависимости (FastEmbed, GigaChat, LangGraph, LangChain-агент) мокируются,
чтобы тесты были автономными и не требули API-ключей или загрузки моделей.
"""

from datetime import UTC, datetime
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from services.assistant.app.models import DocumentChunk
from services.assistant.app.repository import AssistantRepository
from services.assistant.app.schemas import (
    ChatRequest,
    ChatResponse,
    IndexedDocumentInfo,
    IngestTextRequest,
    SourceChunk,
)
from services.assistant.app.service import (
    AssistantService,
    get_assistant_service,
)

# ---------------------------------------------------------------------------
# Фикстуры
# ---------------------------------------------------------------------------


@pytest.fixture
def repo():
    """Мок AssistantRepository."""
    r = MagicMock(spec=AssistantRepository)
    r.replace_document_chunks = AsyncMock()
    r.search_similar_chunks = AsyncMock(return_value=[])
    r.list_documents = AsyncMock(return_value=[])
    r.delete_document = AsyncMock(return_value=0)
    return r


@pytest.fixture
def service(repo):
    """AssistantService с замоканным репозиторием."""
    return AssistantService(repo)


@pytest.fixture
def sample_chunk():
    return DocumentChunk(
        id=1,
        source_type="gost",
        document_id="ГОСТ Р 52289-2019",
        road_id=None,
        title="ГОСТ Р 52289-2019",
        page_num=5,
        chunk_index=0,
        content="Текст фрагмента нормы о пешеходных переходах.",
        embedding=[0.1, 0.2, 0.3],
        created_at=datetime.now(UTC),
    )


# ---------------------------------------------------------------------------
# Тесты AssistantService (ingest_pdf)
# ---------------------------------------------------------------------------


class TestAssistantServiceIngestPdf:
    async def test_ingest_pdf_success(self, service, repo, sample_chunk):
        from services.assistant.app.chunker import TextChunk

        chunks = [TextChunk(page_num=1, chunk_index=0, content="фрагмент текста документа.")]
        vectors = [[0.1, 0.2, 0.3]]

        file = MagicMock()
        file.filename = "gost.pdf"
        file.read = AsyncMock(return_value=b"%PDF-1.4 fake")

        with (
            patch(
                "services.assistant.app.service.split_pdf_into_chunks",
                return_value=chunks,
            ),
            patch(
                "services.assistant.app.service.embed_texts",
                new=AsyncMock(return_value=vectors),
            ),
        ):
            result = await service.ingest_pdf(
                document_id="ГОСТ Р 52289-2019",
                title="ГОСТ Р 52289-2019",
                source_type="gost",
                road_id=None,
                file=file,
            )

        assert result["status"] == "indexed"
        assert result["document_id"] == "ГОСТ Р 52289-2019"
        assert result["chunks_count"] == 1
        repo.replace_document_chunks.assert_awaited_once()
        call_kwargs = repo.replace_document_chunks.await_args.kwargs
        assert call_kwargs["document_id"] == "ГОСТ Р 52289-2019"
        assert len(call_kwargs["chunks"]) == 1
        assert call_kwargs["chunks"][0].content == chunks[0].content
        assert call_kwargs["chunks"][0].embedding == vectors[0]

    async def test_ingest_pdf_not_pdf_filename(self, service, repo):
        file = MagicMock()
        file.filename = "note.txt"

        from shared.errors import BadRequest

        with pytest.raises(BadRequest, match="PDF-файл"):
            await service.ingest_pdf(
                document_id="doc-1",
                title="Док",
                source_type="road_doc",
                road_id=None,
                file=file,
            )

        repo.replace_document_chunks.assert_not_awaited()

    async def test_ingest_pdf_no_text_extracted(self, service, repo):
        file = MagicMock()
        file.filename = "scan.pdf"
        file.read = AsyncMock(return_value=b"%PDF-1.4 fake")

        with patch(
            "services.assistant.app.service.split_pdf_into_chunks",
            return_value=[],
        ):
            from shared.errors import BadRequest

            with pytest.raises(BadRequest) as exc_info:
                await service.ingest_pdf(
                    document_id="doc-1",
                    title="Док",
                    source_type="road_doc",
                    road_id=None,
                    file=file,
                )
                detail = exc_info.value.detail
                assert isinstance(detail, dict)
            detail = cast(dict[str, Any], exc_info.value.detail)
            assert "извлечь текст" in detail["message"]

        repo.replace_document_chunks.assert_not_awaited()

    async def test_ingest_pdf_uses_fallback_document_id(self, service, repo):
        from services.assistant.app.chunker import TextChunk

        chunks = [TextChunk(page_num=1, chunk_index=0, content="текст фрагмента.")]
        vectors = [[0.1, 0.2, 0.3]]

        file = MagicMock()
        file.filename = "guide.pdf"
        file.read = AsyncMock(return_value=b"%PDF-1.4 fake")

        # document_id == "string" (дефолтовое значение Swagger) — должен быть заменён
        with (
            patch(
                "services.assistant.app.service.split_pdf_into_chunks",
                return_value=chunks,
            ),
            patch(
                "services.assistant.app.service.embed_texts",
                new=AsyncMock(return_value=vectors),
            ),
        ):
            result = await service.ingest_pdf(
                document_id="string",
                title="string",
                source_type="gost",
                road_id=None,
                file=file,
            )

        assert result["document_id"] == f"gost-{file.filename}"
        call_kwargs = repo.replace_document_chunks.await_args.kwargs
        assert call_kwargs["document_id"] == f"gost-{file.filename}"


# ---------------------------------------------------------------------------
# Тесты AssistantService (list_documents / delete_document / chat / reset_session)
# ---------------------------------------------------------------------------


class TestAssistantServiceIngestText:
    async def test_ingest_text_success(self, service, repo):
        payload = IngestTextRequest(
            document_id="ГОСТ Р 52766-2017",
            title="ГОСТ Р 52766-2017",
            source_type="gost",
            road_id=None,
            text="Требования к размещению пешеходных переходов.",
        )
        vectors = [[0.5, 0.6, 0.7]]

        with patch(
            "services.assistant.app.service.embed_texts",
            new=AsyncMock(return_value=vectors),
        ):
            result = await service.ingest_text(payload)

        assert result == {
            "status": "indexed",
            "document_id": "ГОСТ Р 52766-2017",
            "chunks_count": 1,
        }
        repo.replace_document_chunks.assert_awaited_once()
        call_kwargs = repo.replace_document_chunks.await_args.kwargs
        assert call_kwargs["document_id"] == "ГОСТ Р 52766-2017"
        assert call_kwargs["chunks"][0].content == payload.text
        assert call_kwargs["chunks"][0].embedding == vectors[0]

# ---------------------------------------------------------------------------
# Тесты AssistantService (list_documents / delete_document / chat / reset_session)
# ---------------------------------------------------------------------------


class TestAssistantServiceDocuments:
    async def test_list_documents(self, service, repo):
        expected = [
            IndexedDocumentInfo(
                document_id="ГОСТ Р 52289-2019",
                title="ГОСТ Р 52289-2019",
                source_type="gost",
                road_id=None,
                chunks_count=3,
            )
        ]
        repo.list_documents.return_value = expected

        result = await service.list_documents()

        assert result == expected
        repo.list_documents.assert_awaited_once()

    async def test_delete_document(self, service, repo):
        repo.delete_document.return_value = 3

        result = await service.delete_document("ГОСТ Р 52289-2019")

        assert result == {
            "status": "deleted",
            "document_id": "ГОСТ Р 52289-2019",
            "deleted_chunks": 3,
        }
        repo.delete_document.assert_awaited_once_with("ГОСТ Р 52289-2019")


class TestAssistantServiceChat:
    async def test_chat_delegates_to_agent(self, service, repo):
        payload = ChatRequest(
            query="Какие требования к освещению перехода у школы?",
            road_id=str(uuid4()),
            session_id="sess-1",
        )
        expected_answer = "Согласно ГОСТ Р 52289-2019 ..."
        expected_sources = [
            SourceChunk(
                document_id="ГОСТ Р 52289-2019",
                title="ГОСТ Р 52289-2019",
                source_type="gost",
                road_id=None,
                page_num=12,
                chunk_index=0,
                content="освещение перехода у школы ...",
                score=0.91,
            )
        ]

        with patch(
            "services.assistant.app.service.run_agent_chat",
            new=AsyncMock(return_value=(expected_answer,None, expected_sources)),
        ) as mocked_agent:
            result = await service.chat(payload, auth_header="Bearer token")

        assert isinstance(result, ChatResponse)
        assert result.answer == expected_answer
        assert result.sources == expected_sources
        mocked_agent.assert_awaited_once_with(
            session_id="sess-1",
            user_query=payload.query,
            road_id=payload.road_id,
            repo=repo,
            auth_header="Bearer token",
        )

    async def test_reset_session(self, service, repo):
        with patch(
            "services.assistant.app.service.clear_session_memory"
        ) as mocked_clear:
            result = service.reset_session("sess-1")

        assert result == {"status": "cleared", "session_id": "sess-1"}
        mocked_clear.assert_called_once_with("sess-1")


# ---------------------------------------------------------------------------
# Тесты get_assistant_service
# ---------------------------------------------------------------------------


class TestGetAssistantService:
    def test_get_assistant_service_callable(self):
        assert callable(get_assistant_service)
        import inspect

        sig = inspect.signature(get_assistant_service)
        assert "db" in sig.parameters


# ---------------------------------------------------------------------------
# Тесты AssistantRepository (интеграция с замоканной сессией SQLAlchemy)
# ---------------------------------------------------------------------------


class TestAssistantRepository:
    async def test_replace_document_chunks(self):
        session = MagicMock()
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.add_all = MagicMock()
        repo = AssistantRepository(session)

        chunks = [DocumentChunk(document_id="doc-1", content="abc", embedding=[0.1])]

        await repo.replace_document_chunks(document_id="doc-1", chunks=chunks)

        session.execute.assert_awaited_once()
        session.add_all.assert_called_once_with(chunks)
        session.commit.assert_awaited_once()

    async def test_search_similar_chunks(self):
        session = MagicMock()
        chunk_mock = MagicMock()
        row = MagicMock()
        row.__iter__ = MagicMock(return_value=iter([chunk_mock, 0.25]))
        session.execute = AsyncMock(return_value=MagicMock(all=MagicMock(return_value=[row])))
        repo = AssistantRepository(session)

        result = await repo.search_similar_chunks(
            query_vec=[0.1, 0.2], road_id="road-1", limit=5
        )

        session.execute.assert_awaited_once()
        assert len(result) == 1
        assert isinstance(result[0], tuple)
        assert result[0][0] is chunk_mock
        assert result[0][1] == 0.25

    async def test_list_documents(self):
        session = MagicMock()
        row = MagicMock()
        row.document_id = "doc-1"
        row.title = "Заголовок"
        row.source_type = "gost"
        row.road_id = None
        row.chunks_count = 2
        session.execute = AsyncMock(return_value=MagicMock(all=MagicMock(return_value=[row])))
        repo = AssistantRepository(session)

        result = await repo.list_documents()

        assert len(result) == 1
        assert result[0].document_id == "doc-1"
        assert result[0].title == "Заголовок"
        assert result[0].chunks_count == 2

    async def test_delete_document(self):
        session = MagicMock()
        result_proxy = MagicMock()
        result_proxy.rowcount = 2
        session.execute = AsyncMock(return_value=result_proxy)
        session.commit = AsyncMock()
        repo = AssistantRepository(session)

        deleted = await repo.delete_document("doc-1")

        assert deleted == 2
        session.execute.assert_awaited_once()
        session.commit.assert_awaited_once()
