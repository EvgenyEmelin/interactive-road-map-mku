"""Юнит-тесты нарезки PDF-документов на чанки (services/assistant/app/chunker.py)."""

from collections.abc import Sequence
from unittest.mock import MagicMock, patch

from services.assistant.app.chunker import (
    TextChunk,
    _clean_text,
    split_pdf_into_chunks,
)


def _make_page(text: str | None) -> MagicMock:
    page = MagicMock()
    page.extract_text.return_value = text
    return page


def _make_reader(pages_texts: Sequence[str | None]) -> MagicMock:
    reader = MagicMock()
    reader.pages = [_make_page(t) for t in pages_texts]
    return reader


class TestCleanText:
    def test_collapses_whitespace(self):
        assert _clean_text("a   b\n\nc\t d") == "a b c d"

    def test_removes_soft_hyphen_linebreak(self):
        assert _clean_text("слово-\nпродолжение") == "словопродолжение"

    def test_empty_string(self):
        assert _clean_text("") == ""

    def test_strips_edges(self):
        assert _clean_text("   entouré   ") == "entouré"


class TestSplitPdfIntoChunks:
    def test_no_text_returns_empty(self):
        with patch(
            "services.assistant.app.chunker.PdfReader", return_value=_make_reader(["", "   ", None])
        ):
            assert split_pdf_into_chunks(b"%PDF-1.4 fake") == []

    def test_text_shorter_than_minimum_returns_empty(self):
        with patch(
            "services.assistant.app.chunker.PdfReader",
            return_value=_make_reader(["короткий"]),
        ):
            assert split_pdf_into_chunks(b"%PDF-1.4 fake") == []

    def test_single_page_single_chunk(self):
        text = "Это довольно длинный текст, который помещается в один чанк."
        with patch(
            "services.assistant.app.chunker.PdfReader",
            return_value=_make_reader([text]),
        ):
            chunks = split_pdf_into_chunks(b"%PDF-1.4 fake")

        assert len(chunks) == 1
        assert chunks[0].page_num == 1
        assert chunks[0].chunk_index == 0
        assert chunks[0].content == text

    def test_long_text_split_with_overlap(self):
        text = " ".join([f"слово{i}" for i in range(200)])
        with patch(
            "services.assistant.app.chunker.PdfReader",
            return_value=_make_reader([text]),
        ):
            chunks = split_pdf_into_chunks(b"%PDF-1.4 fake")

        assert len(chunks) > 1
        # chunk_index сквозная по всему документу
        assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
        # все чанки belong to page 1
        assert all(c.page_num == 1 for c in chunks)
        # содержимое первого чанка — начало текста
        assert chunks[0].content.startswith("слово0")
        # перекрытие: конец одного чанка встречается в начале следующего
        first_tail = chunks[0].content[-40:]
        assert first_tail in chunks[1].content

    def test_multiple_pages(self):
        with patch(
            "services.assistant.app.chunker.PdfReader",
            return_value=_make_reader(
                [
                    "Первая страница с достаточным количеством текста для чанка.",
                    "Вторая страница тоже содержит текст нужной длины для нарезки.",
                ]
            ),
        ):
            chunks = split_pdf_into_chunks(b"%PDF-1.4 fake")

        assert len(chunks) == 2
        assert chunks[0].page_num == 1
        assert chunks[1].page_num == 2
        assert chunks[0].chunk_index == 0
        assert chunks[1].chunk_index == 1

    def test_custom_chunk_size_and_overlap(self):
        text = "a " * 300  # ~600 символов
        with patch(
            "services.assistant.app.chunker.PdfReader",
            return_value=_make_reader([text]),
        ):
            chunks = split_pdf_into_chunks(b"%PDF-1.4 fake", chunk_size=100, overlap=20)

        assert len(chunks) > 3
        # проверяем, что смещение между chunk'ами меньше chunk_size (есть перекрытие)
        first = chunks[0].content
        second = chunks[1].content
        assert len(first) <= 100 + 1  # плюс posibles точки ". "
        assert second.startswith(first[-20:]) or first[-20:] in second


class TestTextChunk:
    def test_fields(self):
        chunk = TextChunk(page_num=3, chunk_index=2, content="some content")
        assert chunk.page_num == 3
        assert chunk.chunk_index == 2
        assert chunk.content == "some content"
