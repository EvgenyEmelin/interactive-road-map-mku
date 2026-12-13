import os
import uuid

import httpx

from .config import settings


class RoadsClient:
    async def exists(self, road_id: uuid.UUID) -> bool:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                r = await client.get(f"{settings.roads_url}/roads/{road_id}")
                return r.status_code == 200
        except httpx.HTTPError:
            return False

class AssistantClient:
    """Клиент для фоновой индексации PDF в assistant-service."""

    def __init__(self) -> None:
        self.base_url = (
            os.getenv("ASSISTANT_SERVICE_URL")
            or os.getenv("ASSISTANT_URL")
            or "http://assistant:8000"
        ).rstrip("/")

    async def index_pdf(
        self,
        document_id: uuid.UUID,
        road_id: uuid.UUID,
        title: str,
        filename: str,
        pdf_bytes: bytes,
        auth_header: str | None = None,
    ) -> None:
        headers = {"Authorization": auth_header} if auth_header else {}
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                await client.post(
                    f"{self.base_url}/assistant/ingest/pdf",
                    headers=headers,
                    data={
                        "document_id": str(document_id),
                        "title": title,
                        "source_type": "road_doc",
                        "road_id": str(road_id),
                    },
                    files={"file": (filename, pdf_bytes, "application/pdf")},
                )
        except Exception as e:
            print(f"[AssistantClient.index_pdf warning] {e}", flush=True)

    async def delete_document(
        self,
        document_id: uuid.UUID,
        auth_header: str | None = None,
    ) -> None:
        headers = {"Authorization": auth_header} if auth_header else {}
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                await client.delete(
                    f"{self.base_url}/assistant/documents/{document_id}",
                    headers=headers,
                )
        except Exception as e:
            print(f"[AssistantClient.delete_document warning] {e}", flush=True)
