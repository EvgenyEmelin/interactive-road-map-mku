"""Юнит-тесты микросервиса infrastructure (сервисный уровень)."""

from datetime import datetime, UTC
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from geojson_pydantic import Point
from pydantic import ValidationError

from services.infrastructure.app.models import Crosswalk, TrafficLight
from services.infrastructure.app.repository import (
    CrosswalkRepository,
    TrafficLightRepository,
)
from services.infrastructure.app.schemas import (
    CrosswalkCreate,
    CrosswalkRead,
    CrosswalkUpdate,
    TrafficLightCreate,
    TrafficLightRead,
    TrafficLightUpdate,
)
from services.infrastructure.app.service import (
    CrosswalkService,
    TrafficLightService,
    get_crosswalk_service,
    get_tl_service,
    parse_bbox,
    resolve_road_id,
)


# ---------------------------------------------------------------------------
# Фикстуры
# ---------------------------------------------------------------------------


@pytest.fixture
def crosswalk_repo():
    """Мок CrosswalkRepository."""
    r = MagicMock(spec=CrosswalkRepository)
    r.list_items = AsyncMock(return_value=[])
    r.get_read_by_id = AsyncMock(return_value=None)
    r.get_model_by_id = AsyncMock(return_value=None)
    r.create = AsyncMock()
    r.update = AsyncMock()
    r.delete = AsyncMock()
    return r


@pytest.fixture
def traffic_light_repo():
    """Мок TrafficLightRepository."""
    r = MagicMock(spec=TrafficLightRepository)
    r.list_items = AsyncMock(return_value=[])
    r.get_read_by_id = AsyncMock(return_value=None)
    r.get_model_by_id = AsyncMock(return_value=None)
    r.create = AsyncMock()
    r.update = AsyncMock()
    r.delete = AsyncMock()
    return r


@pytest.fixture
def crosswalk_service(crosswalk_repo):
    """CrosswalkService с замоканным репозиторием."""
    return CrosswalkService(crosswalk_repo)


@pytest.fixture
def traffic_light_service(traffic_light_repo):
    """TrafficLightService с замоканным репозиторием."""
    return TrafficLightService(traffic_light_repo)


@pytest.fixture
def sample_crosswalk():
    """Пример перехода."""
    return Crosswalk(
        id=uuid4(),
        road_id=None,
        geom=None,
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
        created_at=datetime.now(UTC),
    )


@pytest.fixture
def sample_traffic_light():
    """Пример светофора."""
    return TrafficLight(
        id=uuid4(),
        road_id=None,
        geom=None,
        intersection_name=None,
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
        created_at=datetime.now(UTC),
    )


# ---------------------------------------------------------------------------
# Тесты parse_bbox
# ---------------------------------------------------------------------------


class TestInfraParseBbox:
    def test_parse_bbox_valid(self):
        result = parse_bbox("37.0,55.0,38.0,56.0")
        assert result == (37.0, 55.0, 38.0, 56.0)

    def test_parse_bbox_none(self):
        assert parse_bbox(None) is None

    def test_parse_bbox_invalid(self):
        from shared.errors import BadRequest

        with pytest.raises(BadRequest, match="bbox должен быть"):
            parse_bbox("bad")


# ---------------------------------------------------------------------------
# Тесты схем Crosswalk
# ---------------------------------------------------------------------------


class TestCrosswalkSchemas:
    def test_crosswalk_create_valid(self):
        obj = CrosswalkCreate(
            geometry={"type": "Point", "coordinates": [37.0, 55.0]},
            kind="regulated",
            has_markings=True,
        )
        assert obj.kind == "regulated"
        assert obj.has_markings is True

    def test_crosswalk_create_defaults(self):
        obj = CrosswalkCreate(
            geometry={"type": "Point", "coordinates": [37.0, 55.0]}
        )
        assert obj.crossing_level == "at_grade"
        assert obj.kind == "unregulated"
        assert obj.traffic_intensity == "medium"

    def test_crosswalk_update_partial(self):
        obj = CrosswalkUpdate(has_lighting=True)
        assert obj.has_lighting is True
        assert obj.kind is None


# ---------------------------------------------------------------------------
# Тесты схем TrafficLight
# ---------------------------------------------------------------------------


class TestTrafficLightSchemas:
    def test_traffic_light_create_valid(self):
        obj = TrafficLightCreate(
            geometry={"type": "Point", "coordinates": [37.0, 55.0]},
            kind="pedestrian",
        )
        assert obj.kind == "pedestrian"
        assert obj.work_mode == "continuous"

    def test_traffic_light_update_partial(self):
        obj = TrafficLightUpdate(work_mode="night_yellow")
        assert obj.work_mode == "night_yellow"
        assert obj.kind is None


# ---------------------------------------------------------------------------
# Тесты CrosswalkService
# ---------------------------------------------------------------------------


class TestCrosswalkService:
    async def test_list_crosswalks(self, crosswalk_service, crosswalk_repo, sample_crosswalk):
        crosswalk_repo.list_items.return_value = [sample_crosswalk]
        result = await crosswalk_service.list_crosswalks()
        assert len(result) == 1
        crosswalk_repo.list_items.assert_awaited_once_with(bbox=None, limit=1000, offset=0)

    async def test_list_crosswalks_with_bbox(self, crosswalk_service, crosswalk_repo):
        crosswalk_repo.list_items.return_value = []
        await crosswalk_service.list_crosswalks(bbox="37.0,55.0,38.0,56.0")
        crosswalk_repo.list_items.assert_awaited_once_with(
            bbox=(37.0, 55.0, 38.0, 56.0), limit=1000, offset=0
        )

    async def test_get_crosswalk_found(self, crosswalk_service, crosswalk_repo, sample_crosswalk):
        crosswalk_repo.get_read_by_id.return_value = sample_crosswalk
        result = await crosswalk_service.get_crosswalk(sample_crosswalk.id)
        assert result == sample_crosswalk

    async def test_get_crosswalk_not_found(self, crosswalk_service, crosswalk_repo):
        crosswalk_repo.get_read_by_id.return_value = None
        from shared.errors import NotFound

        with pytest.raises(NotFound, match="Переход"):
            await crosswalk_service.get_crosswalk(uuid4())

    async def test_create_crosswalk_success(self, crosswalk_service, crosswalk_repo, sample_crosswalk):
        crosswalk_repo.create.return_value = sample_crosswalk
        body = CrosswalkCreate(
            geometry={"type": "Point", "coordinates": [37.0, 55.0]},
        )
        with patch(
            "services.infrastructure.app.service.resolve_road_id", return_value=None
        ):
            result = await crosswalk_service.create_crosswalk(body)
        assert result == sample_crosswalk
        crosswalk_repo.create.assert_awaited_once()

    async def test_update_crosswalk_success(self, crosswalk_service, crosswalk_repo, sample_crosswalk):
        crosswalk_repo.get_model_by_id.return_value = sample_crosswalk
        crosswalk_repo.update.return_value = sample_crosswalk

        body = CrosswalkUpdate(has_lighting=True)
        result = await crosswalk_service.update_crosswalk(sample_crosswalk.id, body)
        assert result == sample_crosswalk
        crosswalk_repo.update.assert_awaited_once()

    async def test_update_crosswalk_not_found(self, crosswalk_service, crosswalk_repo):
        crosswalk_repo.get_model_by_id.return_value = None
        from shared.errors import NotFound

        with pytest.raises(NotFound, match="Переход"):
            await crosswalk_service.update_crosswalk(uuid4(), CrosswalkUpdate())

    async def test_delete_crosswalk_success(self, crosswalk_service, crosswalk_repo):
        cw = MagicMock(spec=Crosswalk)
        cw.id = uuid4()
        crosswalk_repo.get_model_by_id.return_value = cw

        await crosswalk_service.delete_crosswalk(cw.id)
        crosswalk_repo.delete.assert_awaited_once_with(cw)

    async def test_delete_crosswalk_not_found(self, crosswalk_service, crosswalk_repo):
        crosswalk_repo.get_model_by_id.return_value = None
        from shared.errors import NotFound

        with pytest.raises(NotFound, match="Переход"):
            await crosswalk_service.delete_crosswalk(uuid4())


# ---------------------------------------------------------------------------
# Тесты TrafficLightService
# ---------------------------------------------------------------------------


class TestTrafficLightService:
    async def test_list_traffic_lights(self, traffic_light_service, traffic_light_repo, sample_traffic_light):
        traffic_light_repo.list_items.return_value = [sample_traffic_light]
        result = await traffic_light_service.list_traffic_lights()
        assert len(result) == 1
        traffic_light_repo.list_items.assert_awaited_once_with(bbox=None, limit=1000, offset=0)

    async def test_get_traffic_light_found(self, traffic_light_service, traffic_light_repo, sample_traffic_light):
        traffic_light_repo.get_read_by_id.return_value = sample_traffic_light
        result = await traffic_light_service.get_traffic_light(sample_traffic_light.id)
        assert result == sample_traffic_light

    async def test_get_traffic_light_not_found(self, traffic_light_service, traffic_light_repo):
        traffic_light_repo.get_read_by_id.return_value = None
        from shared.errors import NotFound

        with pytest.raises(NotFound, match="Светофор"):
            await traffic_light_service.get_traffic_light(uuid4())

    async def test_create_traffic_light_success(self, traffic_light_service, traffic_light_repo, sample_traffic_light):
        traffic_light_repo.create.return_value = sample_traffic_light
        body = TrafficLightCreate(
            geometry={"type": "Point", "coordinates": [37.0, 55.0]},
        )
        with patch(
            "services.infrastructure.app.service.resolve_road_id", return_value=None
        ):
            result = await traffic_light_service.create_traffic_light(body)
        assert result == sample_traffic_light
        traffic_light_repo.create.assert_awaited_once()

    async def test_update_traffic_light_success(self, traffic_light_service, traffic_light_repo, sample_traffic_light):
        traffic_light_repo.get_model_by_id.return_value = sample_traffic_light
        traffic_light_repo.update.return_value = sample_traffic_light

        body = TrafficLightUpdate(work_mode="night_yellow")
        result = await traffic_light_service.update_traffic_light(sample_traffic_light.id, body)
        assert result == sample_traffic_light
        traffic_light_repo.update.assert_awaited_once()

    async def test_update_traffic_light_not_found(self, traffic_light_service, traffic_light_repo):
        traffic_light_repo.get_model_by_id.return_value = None
        from shared.errors import NotFound

        with pytest.raises(NotFound, match="Светофор"):
            await traffic_light_service.update_traffic_light(uuid4(), TrafficLightUpdate())

    async def test_delete_traffic_light_success(self, traffic_light_service, traffic_light_repo):
        tl = MagicMock(spec=TrafficLight)
        tl.id = uuid4()
        traffic_light_repo.get_model_by_id.return_value = tl

        await traffic_light_service.delete_traffic_light(tl.id)
        traffic_light_repo.delete.assert_awaited_once_with(tl)

    async def test_delete_traffic_light_not_found(self, traffic_light_service, traffic_light_repo):
        traffic_light_repo.get_model_by_id.return_value = None
        from shared.errors import NotFound

        with pytest.raises(NotFound, match="Светофор"):
            await traffic_light_service.delete_traffic_light(uuid4())


# ---------------------------------------------------------------------------
# Тесты resolve_road_id и зависимостей
# ---------------------------------------------------------------------------


class TestResolveRoadId:
    async def test_resolve_road_id_existing(self):
        with patch(
            "services.infrastructure.app.service.roads_client.exists",
            new=AsyncMock(return_value=True),
        ):
            result = await resolve_road_id(uuid4(), [37.0, 55.0])
        assert result is not None

    async def test_resolve_road_id_not_exists(self):
        from shared.errors import BadRequest

        with patch(
            "services.infrastructure.app.service.roads_client.exists",
            new=AsyncMock(return_value=False),
        ):
            with pytest.raises(BadRequest, match="не существует"):
                await resolve_road_id(uuid4(), [37.0, 55.0])


class TestInfrastructureDependencies:
    def test_get_crosswalk_service_callable(self):
        assert callable(get_crosswalk_service)
        import inspect
        sig = inspect.signature(get_crosswalk_service)
        assert "db" in sig.parameters

    def test_get_tl_service_callable(self):
        assert callable(get_tl_service)
        import inspect
        sig = inspect.signature(get_tl_service)
        assert "db" in sig.parameters