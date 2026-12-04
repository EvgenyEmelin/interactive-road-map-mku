import uuid
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db import get_session
from shared.errors import BadRequest, NotFound

from .clients import RoadsClient
from .repository import CrosswalkRepository, TrafficLightRepository
from .schemas import (
    CrosswalkCreate,
    CrosswalkRead,
    CrosswalkUpdate,
    TrafficLightCreate,
    TrafficLightRead,
    TrafficLightUpdate,
)

roads_client = RoadsClient()


def parse_bbox(bbox: str | None) -> tuple[float, float, float, float] | None:
    if not bbox:
        return None
    try:
        minx, miny, maxx, maxy = map(float, bbox.split(","))
        return minx, miny, maxx, maxy
    except ValueError as err:
        raise BadRequest("bbox должен быть minx,miny,maxx,maxy") from err


async def resolve_road_id(
    road_id: uuid.UUID | None, coordinates: list[float] | tuple[float, ...]
) -> uuid.UUID | None:
    if road_id is not None:
        if not await roads_client.exists(road_id):
            raise BadRequest(f"Дорога {road_id} не существует")
        return road_id

    lon, lat = coordinates[0], coordinates[1]
    return await roads_client.find_nearest(lon, lat)


async def resolve_secondary_road_id(
    road_id: uuid.UUID | None, coordinates: list[float] | tuple[float, ...]
) -> uuid.UUID | None:
    """Find a second road if on a crossroad, different from the first road."""
    if road_id is None:
        return None
    lon, lat = coordinates[0], coordinates[1]
    nearest_roads = await roads_client.find_nearest_roads(lon, lat)
    if nearest_roads is None:
        return None
    # Return the first road that is different from road_id
    for rid in nearest_roads:
        if rid != road_id:
            return rid
    return None


class CrosswalkService:
    def __init__(self, repo: CrosswalkRepository) -> None:
        self.repo = repo

    async def list_crosswalks(
        self, bbox: str | None = None, limit: int = 1000, offset: int = 0
    ) -> list[CrosswalkRead]:
        return await self.repo.list_items(bbox=parse_bbox(bbox), limit=limit, offset=offset)

    async def get_crosswalk(self, cw_id: uuid.UUID) -> CrosswalkRead:
        cw = await self.repo.get_read_by_id(cw_id)
        if cw is None:
            raise NotFound("Переход")
        return cw

    async def create_crosswalk(self, body: CrosswalkCreate) -> CrosswalkRead:
        resolved_road_id = await resolve_road_id(body.road_id, body.geometry.coordinates)
        return await self.repo.create(body, resolved_road_id)

    async def update_crosswalk(self, cw_id: uuid.UUID, body: CrosswalkUpdate) -> CrosswalkRead:
        cw = await self.repo.get_model_by_id(cw_id)
        if cw is None:
            raise NotFound("Переход")
        data = body.model_dump(exclude_unset=True)
        if data.get("road_id") is not None and not await roads_client.exists(data["road_id"]):
            raise BadRequest(f"Дорога {data['road_id']} не существует")
        return await self.repo.update(cw, data)

    async def delete_crosswalk(self, cw_id: uuid.UUID) -> None:
        cw = await self.repo.get_model_by_id(cw_id)
        if cw is None:
            raise NotFound("Переход")
        await self.repo.delete(cw)


class TrafficLightService:
    def __init__(self, repo: TrafficLightRepository) -> None:
        self.repo = repo

    async def list_traffic_lights(
        self, bbox: str | None = None, limit: int = 1000, offset: int = 0
    ) -> list[TrafficLightRead]:
        return await self.repo.list_items(bbox=parse_bbox(bbox), limit=limit, offset=offset)

    async def get_traffic_light(self, tl_id: uuid.UUID) -> TrafficLightRead:
        tl = await self.repo.get_read_by_id(tl_id)
        if tl is None:
            raise NotFound("Светофор")
        return tl

    async def create_traffic_light(self, body: TrafficLightCreate) -> TrafficLightRead:
        resolved_road_id = await resolve_road_id(body.road_id, body.geometry.coordinates)
        coords = body.geometry.coordinates
        secondary_road_id = await resolve_secondary_road_id(resolved_road_id, coords)

        intersection_name = body.intersection_name
        if not intersection_name and secondary_road_id is not None:
            # Get road names to construct intersection_name
            road_names = []
            for rid in [resolved_road_id, secondary_road_id]:
                if rid is not None:
                    try:
                        r = await roads_client.get_road(rid)
                        road_names.append(r.get("name", "") if r else "")
                    except Exception:
                        road_names.append("")
            if len(road_names) == 2:
                intersection_name = f"{road_names[0]} — {road_names[1]}"
            elif len(road_names) == 1:
                intersection_name = road_names[0]
            if not intersection_name:
                intersection_name = "Перекрёсток"

        return await self.repo.create(body, resolved_road_id, secondary_road_id)

    async def update_traffic_light(
        self, tl_id: uuid.UUID, body: TrafficLightUpdate
    ) -> TrafficLightRead:
        tl = await self.repo.get_model_by_id(tl_id)
        if tl is None:
            raise NotFound("Светофор")
        data = body.model_dump(exclude_unset=True)
        if data.get("road_id") is not None and not await roads_client.exists(data["road_id"]):
            raise BadRequest(f"Дорога {data['road_id']} не существует")
        return await self.repo.update(tl, data)

    async def delete_traffic_light(self, tl_id: uuid.UUID) -> None:
        tl = await self.repo.get_model_by_id(tl_id)
        if tl is None:
            raise NotFound("Светофор")
        await self.repo.delete(tl)

    async def rebind_near_road(
        self,
        new_road_id: uuid.UUID,
        new_road_name: str,
        geom_json: str,
    ) -> int:
        """Rebind traffic lights near a new road. Returns count of updated TLs."""
        return await self.repo.rebind_near_road(
            new_road_id, new_road_name, geom_json
        )


def get_crosswalk_service(db: Annotated[AsyncSession, Depends(get_session)]) -> CrosswalkService:
    return CrosswalkService(CrosswalkRepository(db))


def get_tl_service(db: Annotated[AsyncSession, Depends(get_session)]) -> TrafficLightService:
    return TrafficLightService(TrafficLightRepository(db))
