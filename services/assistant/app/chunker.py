import io
import re
from dataclasses import dataclass

from pypdf import PdfReader


@dataclass
class TextChunk:
    page_num: int
    chunk_index: int
    content: str


def _clean_text(raw: str) -> str:
    text = re.sub(r"-\s*\n\s*", "", raw)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def split_pdf_into_chunks(
    pdf_bytes: bytes,
    chunk_size: int = 900,
    overlap: int = 150,
) -> list[TextChunk]:
    """Извлекает текст из PDF постранично и режет на чанки с перекрытием."""
    reader = PdfReader(io.BytesIO(pdf_bytes))
    chunks: list[TextChunk] = []
    idx = 0

    for page_idx, page in enumerate(reader.pages, start=1):
        raw_text = page.extract_text() or ""
        text = _clean_text(raw_text)
        if not text:
            continue

        start = 0
        text_len = len(text)
        while start < text_len:
            end = min(start + chunk_size, text_len)
            if end < text_len:
                last_dot = text.rfind(". ", start + chunk_size // 2, end)
                if last_dot != -1:
                    end = last_dot + 1

            piece = text[start:end].strip()
            if len(piece) >= 30:
                chunks.append(TextChunk(page_num=page_idx, chunk_index=idx, content=piece))
                idx += 1

            if end >= text_len:
                break
            start = max(end - overlap, start + 1)

    return chunks
