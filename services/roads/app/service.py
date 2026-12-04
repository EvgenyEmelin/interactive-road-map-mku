import uuid
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db import get_session
from shared.errors import BadRequest, NotFound

from .clients import infrastructure_client
from .repository import RoadRepository
from .schemas import RoadCreate, RoadRead, RoadUpdate


def parse_bbox(bbox: str | None) -> tuple[float, float, float, float] | None:
    if not bbox:
        return None
    try:
        minx, miny, maxx, maxy = map(float, bbox.split(","))
        return minx, miny, maxx, maxy
    except ValueError as err:
        raise BadRequest("bbox должен быть minx,miny,maxx,maxy") from err


class RoadService:
    def __init__(self, repo: RoadRepository) -> None:
        self.repo = repo

    async def list_roads(
        self, bbox: str | None = None, limit: int = 500, offset: int = 0
    ) -> list[RoadRead]:
        parsed_bbox = parse_bbox(bbox)
        return await self.repo.list_roads(bbox=parsed_bbox, limit=limit, offset=offset)

    async def find_nearest_roads(
        self, lon: float, lat: float, max_distance_m: float = 50.0, limit: int = 2
    ) -> list[dict]:
        road_ids = await self.repo.find_nearest_ids(lon, lat, max_distance_m, limit)
        return [{"road_id": str(rid)} for rid in road_ids]

    async def get_road(self, road_id: uuid.UUID) -> RoadRead:
        road = await self.repo.get_read_by_id(road_id)
        if road is None:
            raise NotFound("Дорога")
        return road

    async def create_road(self, body: RoadCreate) -> RoadRead:
        road = await self.repo.create(body)
        await infrastructure_client.rebind_near_road(
            road_id=road.id,
            road_name=road.name,
            geometry=road.geometry,
        )
        return road

    async def update_road(self, road_id: uuid.UUID, body: RoadUpdate) -> RoadRead:
        road = await self.repo.get_model_by_id(road_id)
        if road is None:
            raise NotFound("Дорога")
        data = body.model_dump(exclude_unset=True)
        if "geometry" in data:
            await infrastructure_client.rebind_near_road(
                road_id=road.id,
                road_name=road.name,
                geometry=data["geometry"],
            )
        return await self.repo.update(road, data)

    async def delete_road(self, road_id: uuid.UUID) -> None:
        road = await self.repo.get_model_by_id(road_id)
        if road is None:
            raise NotFound("Дорога")
        await self.repo.delete(road)


def get_road_service(db: Annotated[AsyncSession, Depends(get_session)]) -> RoadService:
    return RoadService(RoadRepository(db))
