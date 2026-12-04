import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from shared.auth import RequireAdmin, RequireEditor

from .schemas import RoadCreate, RoadRead, RoadUpdate
from .service import RoadService, get_road_service

router = APIRouter(prefix="/roads", tags=["roads"])
ServiceDep = Annotated[RoadService, Depends(get_road_service)]


@router.get("", response_model=list[RoadRead])
async def list_roads(
    service: ServiceDep,
    bbox: str | None = Query(None, description="minx,miny,maxx,maxy (WGS84)"),
    limit: int = Query(500, ge=1, le=5000),
    offset: int = Query(0, ge=0),
) -> list[RoadRead]:
    return await service.list_roads(bbox=bbox, limit=limit, offset=offset)


@router.get("/nearest")
async def find_nearest_road(
    service: ServiceDep,
    lon: float = Query(..., ge=-180, le=180),
    lat: float = Query(..., ge=-90, le=90),
    max_distance_m: float = Query(50.0, gt=0, le=500),
    limit: int = Query(2, ge=1, le=10),
) -> list[dict]:
    return await service.find_nearest_roads(
        lon=lon, lat=lat, max_distance_m=max_distance_m, limit=limit
    )


@router.get("/{road_id}", response_model=RoadRead)
async def get_road(road_id: uuid.UUID, service: ServiceDep) -> RoadRead:
    return await service.get_road(road_id)


@router.post(
    "",
    response_model=RoadRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[RequireEditor],
)
async def create_road(body: RoadCreate, service: ServiceDep) -> RoadRead:
    return await service.create_road(body)


@router.patch("/{road_id}", response_model=RoadRead, dependencies=[RequireEditor])
async def update_road(road_id: uuid.UUID, body: RoadUpdate, service: ServiceDep) -> RoadRead:
    return await service.update_road(road_id, body)


@router.delete("/{road_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[RequireAdmin])
async def delete_road(road_id: uuid.UUID, service: ServiceDep) -> None:
    await service.delete_road(road_id)
