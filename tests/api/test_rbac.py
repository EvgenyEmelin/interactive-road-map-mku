"""API-уровневые тесты RBAC (доступ по ролям viewer / editor / admin).

Для каждого микросервиса собирается отдельное FastAPI-приложение (без lifespan,
чтобы не соединяться с реальной БД), в него подключается роутер, а зависимости
``get_session`` и ``get_current_token_user`` переопределяются через
``app.dependency_overrides``. Сервисные зависимости заменяются на моки, поэтому
внешние вызовы (MinIO, roads-service, assistant-service) не выполняются.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from services.assistant.app.api import router as assistant_router
from services.assistant.app.schemas import ChatResponse, IndexedDocumentInfo
from services.assistant.app.service import (
    AssistantService,
    get_assistant_service,
)
from services.documents.app.api import router as documents_router
from services.documents.app.schemas import DocumentRead
from services.documents.app.service import DocumentService, get_document_service
from services.infrastructure.app.api import router as infrastructure_router
from services.infrastructure.app.schemas import CrosswalkRead, TrafficLightRead
from services.infrastructure.app.service import (
    CrosswalkService,
    TrafficLightService,
    get_crosswalk_service,
    get_tl_service,
)
from services.roads.app.api import router as roads_router
from services.roads.app.schemas import RoadRead
from services.roads.app.service import RoadService, get_road_service
from shared.auth import TokenUser, get_current_token_user
from shared.db import get_session

VIEWER = TokenUser(id=uuid4(), email="viewer@example.com", role="viewer")
EDITOR = TokenUser(id=uuid4(), email="editor@example.com", role="editor")
ADMIN = TokenUser(id=uuid4(), email="admin@example.com", role="admin")

NOW = datetime.now()


SAMPLE_ROAD_READ = RoadRead(
    id=uuid4(),
    name="Тестовая дорога",
    road_type="arterial",
    notes="Заметка",
    geometry={"type": "LineString", "coordinates": [[37.0, 55.0], [37.1, 55.1]]},
    length_m=100.5,
    created_at=NOW,
    updated_at=NOW,
)


SAMPLE_CROSSWALK_READ = CrosswalkRead(
    id=uuid4(),
    road_id=None,
    geometry={"type": "Point", "coordinates": [37.0, 55.0]},
    crossing_level="at_grade",
    kind="unregulated",
    has_call_button=False,
    has_separate_pedestrian_phase=False,
    has_countdown_timer=False,
    has_sound_signal=False,
    lanes_count=None,
    width_m=None,
    length_m=None,
    safety_island="none",
    t7_beacon="none",
    has_speed_bump=False,
    has_guardrails=False,
    has_lighting=False,
    lighting_working=True,
    has_projection_lighting=False,
    near_school=False,
    traffic_intensity="medium",
    has_markings=True,
    notes=None,
    created_at=NOW,
)


SAMPLE_TRAFFIC_LIGHT_READ = TrafficLightRead(
    id=uuid4(),
    road_id=None,
    geometry={"type": "Point", "coordinates": [37.0, 55.0]},
    secondary_road_id=None,
    intersection_name="Перекрёсток",
    location_type="cross_x",
    balance_holder=None,
    maintenance_org=None,
    kind="combined",
    installed_types=None,
    work_mode="continuous",
    night_yellow_hours=None,
    control_type="local_fixed",
    has_separate_pedestrian_phase=False,
    controller_brand_model=None,
    controller_year=None,
    controller_serial=None,
    controller_mount="cabinet",
    light_source="led",
    aperture_mm=200,
    support_type="straight",
    support_material="galvanized",
    has_countdown_timer=False,
    has_yield_pedestrian_sign=False,
    has_led_contours=False,
    cable_laying="underground",
    cable_condition="good",
    power_connection_point=None,
    meter_number=None,
    backup_power="none",
    near_school=False,
    has_sound_signal=False,
    has_vibro_module=False,
    has_night_quiet_mode=False,
    tvp_count=0,
    tvp_type="none",
    tvp_accessible_height=True,
    tvp_indicator_working=True,
    asudd_connected=False,
    asudd_channel=None,
    detectors_info=None,
    has_overview_cameras=False,
    has_traffic_enforcement_cameras=False,
    built_year=None,
    modernized_year=None,
    technical_condition="ok",
    odd_scheme_url=None,
    notes=None,
    created_at=NOW,
)


SAMPLE_DOCUMENT_READ = DocumentRead(
    id=uuid4(),
    road_id=uuid4(),
    title="Паспорт дороги",
    filename="passport.pdf",
    content_type="application/pdf",
    size_bytes=1024,
    doc_type="passport",
    uploaded_at=NOW,
)


SAMPLE_CHAT_RESPONSE = ChatResponse(answer="Ответ ассистента", sources=[])

SAMPLE_INDEXED_DOC = IndexedDocumentInfo(
    document_id="ГОСТ Р 52289-2019",
    title="ГОСТ Р 52289-2019",
    source_type="gost",
    road_id=None,
    chunks_count=3,
)


# ---------------------------------------------------------------------------
# Roads — RBAC
# ---------------------------------------------------------------------------


class TestRoadsRBAC:
    def _app(self, token_user):
        mock_service = MagicMock(spec=RoadService)
        mock_service.create_road = AsyncMock(return_value=SAMPLE_ROAD_READ)
        mock_service.get_road = AsyncMock(return_value=SAMPLE_ROAD_READ)
        mock_service.update_road = AsyncMock(return_value=SAMPLE_ROAD_READ)
        mock_service.delete_road = AsyncMock(return_value=None)
        return make_app(
            roads_router,
            token_user=token_user,
            service_overrides={get_road_service: lambda: mock_service},
        )

    async def test_create_road_editor_201(self):
        app = self._app(EDITOR)
        async with _test_client(app) as client:
            r = await client.post(
                "/roads",
                json={
                    "name": "Магистраль",
                    "road_type": "arterial",
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [[37.0, 55.0], [37.1, 55.1]],
                    },
                },
            )
        assert r.status_code == 201
        assert r.json()["name"] == "Тестовая дорога"

    async def test_create_road_viewer_403(self):
        app = self._app(VIEWER)
        async with _test_client(app) as client:
            r = await client.post(
                "/roads",
                json={
                    "name": "Магистраль",
                    "road_type": "arterial",
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [[37.0, 55.0], [37.1, 55.1]],
                    },
                },
            )
        assert r.status_code == 403

    async def test_create_road_no_auth_401(self):
        app = make_app(roads_router)  # без переопределения get_current_token_user
        async with _test_client(app) as client:
            r = await client.post(
                "/roads",
                json={
                    "name": "Магистраль",
                    "road_type": "arterial",
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [[37.0, 55.0], [37.1, 55.1]],
                    },
                },
            )
        assert r.status_code == 401

    async def test_get_road_viewer_200(self):
        app = self._app(VIEWER)
        async with _test_client(app) as client:
            r = await client.get(f"/roads/{uuid4()}")
        assert r.status_code == 200

    async def test_delete_road_admin_204(self):
        app = self._app(ADMIN)
        async with _test_client(app) as client:
            r = await client.delete(f"/roads/{uuid4()}")
        assert r.status_code == 204

    async def test_delete_road_editor_403(self):
        app = self._app(EDITOR)
        async with _test_client(app) as client:
            r = await client.delete(f"/roads/{uuid4()}")
        assert r.status_code == 403

    async def test_delete_road_viewer_403(self):
        app = self._app(VIEWER)
        async with _test_client(app) as client:
            r = await client.delete(f"/roads/{uuid4()}")
        assert r.status_code == 403


# ---------------------------------------------------------------------------
# Infrastructure — RBAC
# ---------------------------------------------------------------------------


class TestInfrastructureRBAC:
    def _cw_app(self, token_user):
        mock_service = MagicMock(spec=CrosswalkService)
        mock_service.create_crosswalk = AsyncMock(return_value=SAMPLE_CROSSWALK_READ)
        mock_service.get_crosswalk = AsyncMock(return_value=SAMPLE_CROSSWALK_READ)
        mock_service.update_crosswalk = AsyncMock(return_value=SAMPLE_CROSSWALK_READ)
        mock_service.delete_crosswalk = AsyncMock(return_value=None)
        return make_app(
            infrastructure_router,
            token_user=token_user,
            service_overrides={get_crosswalk_service: lambda: mock_service},
        )

    def _tl_app(self, token_user):
        mock_service = MagicMock(spec=TrafficLightService)
        mock_service.create_traffic_light = AsyncMock(
            return_value=SAMPLE_TRAFFIC_LIGHT_READ
        )
        mock_service.get_traffic_light = AsyncMock(
            return_value=SAMPLE_TRAFFIC_LIGHT_READ
        )
        mock_service.update_traffic_light = AsyncMock(
            return_value=SAMPLE_TRAFFIC_LIGHT_READ
        )
        mock_service.delete_traffic_light = AsyncMock(return_value=None)
        return make_app(
            infrastructure_router,
            token_user=token_user,
            service_overrides={get_tl_service: lambda: mock_service},
        )

    async def test_create_crosswalk_editor_201(self):
        app = self._cw_app(EDITOR)
        async with _test_client(app) as client:
            r = await client.post(
                "/crosswalks",
                json={
                    "geometry": {"type": "Point", "coordinates": [37.0, 55.0]},
                    "kind": "regulated",
                },
            )
        assert r.status_code == 201

    async def test_create_crosswalk_viewer_403(self):
        app = self._cw_app(VIEWER)
        async with _test_client(app) as client:
            r = await client.post(
                "/crosswalks",
                json={
                    "geometry": {"type": "Point", "coordinates": [37.0, 55.0]},
                    "kind": "regulated",
                },
            )
        assert r.status_code == 403

    async def test_create_crosswalk_no_auth_401(self):
        app = make_app(infrastructure_router)
        async with _test_client(app) as client:
            r = await client.post(
                "/crosswalks",
                json={
                    "geometry": {"type": "Point", "coordinates": [37.0, 55.0]},
                    "kind": "regulated",
                },
            )
        assert r.status_code == 401

    async def test_delete_crosswalk_admin_204(self):
        app = self._cw_app(ADMIN)
        async with _test_client(app) as client:
            r = await client.delete(f"/crosswalks/{uuid4()}")
        assert r.status_code == 204

    async def test_delete_crosswalk_editor_403(self):
        app = self._cw_app(EDITOR)
        async with _test_client(app) as client:
            r = await client.delete(f"/crosswalks/{uuid4()}")
        assert r.status_code == 403

    async def test_create_traffic_light_editor_201(self):
        app = self._tl_app(EDITOR)
        async with _test_client(app) as client:
            r = await client.post(
                "/traffic-lights",
                json={
                    "geometry": {"type": "Point", "coordinates": [37.0, 55.0]},
                    "kind": "pedestrian",
                },
            )
        assert r.status_code == 201

    async def test_delete_traffic_light_admin_204(self):
        app = self._tl_app(ADMIN)
        async with _test_client(app) as client:
            r = await client.delete(f"/traffic-lights/{uuid4()}")
        assert r.status_code == 204

    async def test_export_crosswalks_viewer_200(self):
        app = self._cw_app(VIEWER)
        async with _test_client(app) as client:
            r = await client.get("/export/crosswalks.xlsx")
        assert r.status_code == 200
        assert "spreadsheetml.sheet" in r.headers.get("content-type", "")

    async def test_export_traffic_lights_viewer_200(self):
        app = self._tl_app(VIEWER)
        async with _test_client(app) as client:
            r = await client.get("/export/traffic-lights.xlsx")
        assert r.status_code == 200


# ---------------------------------------------------------------------------
# Documents — RBAC
# ---------------------------------------------------------------------------


class TestDocumentsRBAC:
    def _app(self, token_user):
        from fastapi.responses import StreamingResponse

        mock_service = MagicMock(spec=DocumentService)
        mock_service.upload_document = AsyncMock(return_value=SAMPLE_DOCUMENT_READ)
        mock_service.build_download_response = AsyncMock(
            return_value=StreamingResponse(
                iter([b"%PDF-1.4"]), media_type="application/pdf"
            )
        )
        mock_service.delete_document = AsyncMock(return_value=None)
        return make_app(
            documents_router,
            token_user=token_user,
            service_overrides={get_document_service: lambda: mock_service},
        )

    async def test_upload_document_editor_201(self):
        app = self._app(EDITOR)
        async with _test_client(app) as client:
            files = {"file": ("passport.pdf", b"%PDF-1.4 fake", "application/pdf")}
            data = {"title": "Паспорт", "doc_type": "passport"}
            r = await client.post(
                "/roads/00000000-0000-0000-0000-000000000001/documents",
                files=files,
                data=data,
            )
        assert r.status_code == 201
        assert r.json()["title"] == "Паспорт дороги"

    async def test_upload_document_viewer_403(self):
        app = self._app(VIEWER)
        async with _test_client(app) as client:
            files = {"file": ("passport.pdf", b"%PDF-1.4 fake", "application/pdf")}
            r = await client.post(
                "/roads/00000000-0000-0000-0000-000000000001/documents", files=files
            )
        assert r.status_code == 403

    async def test_upload_document_no_auth_401(self):
        app = make_app(documents_router)
        async with _test_client(app) as client:
            files = {"file": ("passport.pdf", b"%PDF-1.4 fake", "application/pdf")}
            r = await client.post(
                "/roads/00000000-0000-0000-0000-000000000001/documents", files=files
            )
        assert r.status_code == 401

    async def test_download_document_viewer_200(self):
        app = self._app(VIEWER)
        async with _test_client(app) as client:
            r = await client.get("/documents/00000000-0000-0000-0000-000000000001/download")
        assert r.status_code == 200
        assert r.headers.get("content-type") == "application/pdf"

    async def test_delete_document_admin_204(self):
        app = self._app(ADMIN)
        async with _test_client(app) as client:
            r = await client.delete("/documents/00000000-0000-0000-0000-000000000001")
        assert r.status_code == 204

    async def test_delete_document_editor_403(self):
        app = self._app(EDITOR)
        async with _test_client(app) as client:
            r = await client.delete("/documents/00000000-0000-0000-0000-000000000001")
        assert r.status_code == 403


# ---------------------------------------------------------------------------
# Assistant — RBAC
# ---------------------------------------------------------------------------


class TestAssistantRBAC:
    def _app(self, token_user):
        mock_service = MagicMock(spec=AssistantService)
        mock_service.ingest_pdf = AsyncMock(
            return_value={
                "status": "indexed",
                "document_id": "ГОСТ Р 52289-2019",
                "title": "ГОСТ Р 52289-2019",
                "chunks_count": 3,
            }
        )
        mock_service.ingest_text = AsyncMock(
            return_value={
                "status": "indexed",
                "document_id": "ГОСТ Р 52289-2019",
                "chunks_count": 1,
            }
        )
        mock_service.list_documents = AsyncMock(return_value=[SAMPLE_INDEXED_DOC])
        mock_service.delete_document = AsyncMock(
            return_value={"status": "deleted", "document_id": "doc-1", "deleted_chunks": 3}
        )
        mock_service.chat = AsyncMock(return_value=SAMPLE_CHAT_RESPONSE)
        mock_service.reset_session = MagicMock(
            return_value={"status": "cleared", "session_id": "sess-1"}
        )
        return make_app(
            assistant_router,
            token_user=token_user,
            service_overrides={get_assistant_service: lambda: mock_service},
        )

    async def test_ingest_pdf_editor_200(self):
        app = self._app(EDITOR)
        async with _test_client(app) as client:
            files = {"file": ("gost.pdf", b"%PDF-1.4 fake", "application/pdf")}
            data = {
                "document_id": "ГОСТ Р 52289-2019",
                "title": "ГОСТ Р 52289-2019",
                "source_type": "gost",
            }
            r = await client.post("/assistant/ingest/pdf", files=files, data=data)
        assert r.status_code == 200
        assert r.json()["status"] == "indexed"

    async def test_ingest_pdf_viewer_403(self):
        app = self._app(VIEWER)
        async with _test_client(app) as client:
            files = {"file": ("gost.pdf", b"%PDF-1.4 fake", "application/pdf")}
            r = await client.post("/assistant/ingest/pdf", files=files)
        assert r.status_code == 403

    async def test_ingest_pdf_no_auth_401(self):
        app = make_app(assistant_router)
        async with _test_client(app) as client:
            files = {"file": ("gost.pdf", b"%PDF-1.4 fake", "application/pdf")}
            r = await client.post("/assistant/ingest/pdf", files=files)
        assert r.status_code == 401

    async def test_list_documents_viewer_200(self):
        app = self._app(VIEWER)
        async with _test_client(app) as client:
            r = await client.get("/assistant/documents")
        assert r.status_code == 200
        assert r.json()[0]["document_id"] == "ГОСТ Р 52289-2019"

    async def test_delete_indexed_document_admin_200(self):
        app = self._app(ADMIN)
        async with _test_client(app) as client:
            r = await client.delete("/assistant/documents/doc-1")
        assert r.status_code == 200

    async def test_delete_indexed_document_editor_403(self):
        app = self._app(EDITOR)
        async with _test_client(app) as client:
            r = await client.delete("/assistant/documents/doc-1")
        assert r.status_code == 403

    async def test_chat_viewer_200(self):
        app = self._app(VIEWER)
        async with _test_client(app) as client:
            r = await client.post("/assistant/chat", json={"query": "Где переход у школы?"})
        assert r.status_code == 200
        assert r.json()["answer"] == "Ответ ассистента"







@asynccontextmanager
async def _override_session() -> AsyncIterator[AsyncSession]:
    """Мок асинхронной сессии SQLAlchemy для зависимости get_session."""
    session = MagicMock(spec=AsyncSession)
    session.get = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.add = MagicMock()
    session.delete = AsyncMock()
    yield session


def make_app(router, token_user: TokenUser | None = None, service_overrides=None):
    """Собрать FastAPI-приложение с роутером и переопределёнными зависимостями."""
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_session] = _override_session
    if token_user is not None:
        app.dependency_overrides[get_current_token_user] = lambda: token_user
    if service_overrides:
        for dep, factory in service_overrides.items():
            app.dependency_overrides[dep] = factory
    return app


@asynccontextmanager
async def _test_client(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        yield client
