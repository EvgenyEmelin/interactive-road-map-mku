"""Юнит-тесты микросервиса roads (сервисный уровень + API)."""

from datetime import datetime, UTC
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest
from geojson_pydantic import LineString
from pydantic import ValidationError

from services.roads.app.models import Road
from services.roads.app.repository import RoadRepository
from services.roads.app.schemas import RoadCreate, RoadRead, RoadUpdate
from services.roads.app.service import RoadService, get_road_service, parse_bbox


# ---------------------------------------------------------------------------
# Фикстуры
# ---------------------------------------------------------------------------


@pytest.fixture
def repo():
    """Мок RoadRepository."""
    r = MagicMock(spec=RoadRepository)
    r.list_roads = AsyncMock(return_value=[])
    r.find_nearest_id = AsyncMock(return_value=None)
    r.get_read_by_id = AsyncMock(return_value=None)
    r.get_model_by_id = AsyncMock(return_value=None)
    r.create = AsyncMock()
    r.update = AsyncMock()
    r.delete = AsyncMock()
    return r


@pytest.fixture
def service(repo):
    """RoadService с замоканным репозиторием."""
    return RoadService(repo)


@pytest.fixture
def sample_road():
    """Пример дороги."""
    return Road(
        id=uuid4(),
        name="Тестовая дорога",
        road_type="arterial",
        notes="Заметка",
        geom=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.fixture
def sample_road_read():
    """Пример RoadRead."""
    return RoadRead(
        id=uuid4(),
        name="Тестовая дорога",
        road_type="arterial",
        notes="Заметка",
        geometry={"type": "LineString", "coordinates": [[37.0, 55.0], [37.1, 55.1]]},
        length_m=100.5,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


# ---------------------------------------------------------------------------
# Тесты parse_bbox
# ---------------------------------------------------------------------------


class TestParseBbox:
    def test_parse_bbox_valid(self):
        result = parse_bbox("37.0,55.0,38.0,56.0")
        assert result == (37.0, 55.0, 38.0, 56.0)

    def test_parse_bbox_none(self):
        assert parse_bbox(None) is None

    def test_parse_bbox_empty(self):
        assert parse_bbox("") is None

    def test_parse_bbox_invalid(self):
        from shared.errors import BadRequest

        with pytest.raises(BadRequest, match="bbox должен быть"):
            parse_bbox("not,a,valid,bbox")


# ---------------------------------------------------------------------------
# Тесты схем
# ---------------------------------------------------------------------------




# ---------------------------------------------------------------------------
# Тесты RoadService (list_roads)
# ---------------------------------------------------------------------------


class TestRoadServiceList:
    async def test_list_roads_without_bbox(self, service, repo, sample_road_read):
        repo.list_roads.return_value = [sample_road_read]
        result = await service.list_roads()
        assert len(result) == 1
        repo.list_roads.assert_awaited_once_with(bbox=None, limit=500, offset=0)

    async def test_list_roads_with_bbox(self, service, repo, sample_road_read):
        repo.list_roads.return_value = [sample_road_read]
        result = await service.list_roads(
            bbox="37.0,55.0,38.0,56.0", limit=100, offset=10
        )
        assert len(result) == 1
        repo.list_roads.assert_awaited_once_with(
            bbox=(37.0, 55.0, 38.0, 56.0), limit=100, offset=10
        )

    async def test_list_roads_invalid_bbox(self, service, repo):
        from shared.errors import BadRequest

        with pytest.raises(BadRequest, match="bbox должен быть"):
            await service.list_roads(bbox="bad")


# ---------------------------------------------------------------------------
# Тесты RoadService (find_nearest_road)
# ---------------------------------------------------------------------------


class TestRoadServiceNearest:
    async def test_find_nearest_road_found(self, service, repo):
        road_id = uuid4()
        repo.find_nearest_id.return_value = road_id
        result = await service.find_nearest_road(lon=37.0, lat=55.0)
        assert result == {"road_id": str(road_id)}

    async def test_find_nearest_road_not_found(self, service, repo):
        repo.find_nearest_id.return_value = None
        result = await service.find_nearest_road(lon=37.0, lat=55.0)
        assert result is None


# ---------------------------------------------------------------------------
# Тесты RoadService (get_road)
# ---------------------------------------------------------------------------


class TestRoadServiceGet:
    async def test_get_road_found(self, service, repo, sample_road_read):
        repo.get_read_by_id.return_value = sample_road_read
        result = await service.get_road(sample_road_read.id)
        assert result == sample_road_read

    async def test_get_road_not_found(self, service, repo):
        repo.get_read_by_id.return_value = None
        from shared.errors import NotFound

        with pytest.raises(NotFound, match="Дорога"):
            await service.get_road(uuid4())


# ---------------------------------------------------------------------------
# Тесты RoadService (create_road)
# ---------------------------------------------------------------------------


class TestRoadServiceCreate:
    async def test_create_road_success(self, service, repo, sample_road_read):
        repo.create.return_value = sample_road_read
        body = RoadCreate(
            name="Новая дорога",
            road_type="local",
            geometry={
                "type": "LineString",
                "coordinates": [[37.0, 55.0], [37.1, 55.1]],
            },
        )
        result = await service.create_road(body)
        assert result == sample_road_read
        repo.create.assert_awaited_once_with(body)


# ---------------------------------------------------------------------------
# Тесты RoadService (update_road)
# ---------------------------------------------------------------------------


class TestRoadServiceUpdate:
    async def test_update_road_success(self, service, repo, sample_road, sample_road_read):
        repo.get_model_by_id.return_value = sample_road
        repo.update.return_value = sample_road_read

        body = RoadUpdate(name="Обновлённое имя")
        result = await service.update_road(sample_road.id, body)

        assert result == sample_road_read
        repo.update.assert_awaited_once()
        args, kwargs = repo.update.await_args
        assert args[0] == sample_road
        assert "name" in args[1]

    async def test_update_road_not_found(self, service, repo):
        repo.get_model_by_id.return_value = None
        from shared.errors import NotFound

        with pytest.raises(NotFound, match="Дорога"):
            await service.update_road(uuid4(), RoadUpdate(name="X"))


# ---------------------------------------------------------------------------
# Тесты RoadService (delete_road)
# ---------------------------------------------------------------------------


class TestRoadServiceDelete:
    async def test_delete_road_success(self, service, repo):
        road_id = uuid4()
        road = MagicMock(spec=Road)
        road.id = road_id
        repo.get_model_by_id.return_value = road

        await service.delete_road(road_id)

        repo.delete.assert_awaited_once_with(road)

    async def test_delete_road_not_found(self, service, repo):
        repo.get_model_by_id.return_value = None
        from shared.errors import NotFound

        with pytest.raises(NotFound, match="Дорога"):
            await service.delete_road(uuid4())


# ---------------------------------------------------------------------------
# Тест зависимости get_road_service
# ---------------------------------------------------------------------------


class TestGetRoadService:
    def test_get_road_service_callable(self):
        assert callable(get_road_service)
        import inspect

        sig = inspect.signature(get_road_service)
        assert "db" in sig.parameters
class TestRoadSchemas:
    def test_road_create_valid(self):
        obj = RoadCreate(
            name="Дорога",
            road_type="local",
            geometry={
                "type": "LineString",
                "coordinates": [[37.0, 55.0], [37.1, 55.1]],
            },
        )
        assert obj.name == "Дорога"
        assert obj.road_type == "local"

    def test_road_create_invalid_type(self):
        with pytest.raises(ValidationError):
            RoadCreate(
                name="Дорога",
                road_type="invalid_type",
                geometry={
                    "type": "LineString",
                    "coordinates": [[37.0, 55.0]],
                },
            )

    def test_road_read_from_attributes(self, sample_road_read):
        assert sample_road_read.id is not None
        assert sample_road_read.length_m == 100.5

    def test_road_update_partial(self):
        obj = RoadUpdate(name="Новое имя")
        assert obj.name == "Новое имя"
        assert obj.road_type is None
        assert obj.notes is None