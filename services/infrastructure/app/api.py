import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse

from shared.auth import RequireAdmin, RequireEditor

from .export import generate_crosswalks_xlsx, generate_traffic_lights_xlsx
from .schemas import (
    CrosswalkCreate,
    CrosswalkRead,
    CrosswalkUpdate,
    RebindRoadRequest,
    TrafficLightCreate,
    TrafficLightRead,
    TrafficLightUpdate,
)
from .service import (
    CrosswalkService,
    TrafficLightService,
    get_crosswalk_service,
    get_tl_service,
)

router = APIRouter(tags=["infrastructure"])
CwServiceDep = Annotated[CrosswalkService, Depends(get_crosswalk_service)]
TlServiceDep = Annotated[TrafficLightService, Depends(get_tl_service)]

# ----------------------------- Crosswalks -----------------------------

crosswalks_router = APIRouter(prefix="/crosswalks", tags=["crosswalks"])


@crosswalks_router.get("", response_model=list[CrosswalkRead])
async def list_crosswalks(
    service: CwServiceDep,
    bbox: str | None = Query(None),
    limit: int = Query(1000, ge=1, le=10000),
    offset: int = Query(0, ge=0),
) -> list[CrosswalkRead]:
    return await service.list_crosswalks(bbox=bbox, limit=limit, offset=offset)


@crosswalks_router.post(
    "",
    response_model=CrosswalkRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[RequireEditor],
)
async def create_crosswalk(body: CrosswalkCreate, service: CwServiceDep) -> CrosswalkRead:
    return await service.create_crosswalk(body)


@crosswalks_router.get("/{cw_id}", response_model=CrosswalkRead)
async def get_crosswalk(cw_id: uuid.UUID, service: CwServiceDep) -> CrosswalkRead:
    return await service.get_crosswalk(cw_id)


@crosswalks_router.patch("/{cw_id}", response_model=CrosswalkRead, dependencies=[RequireEditor])
async def update_crosswalk(
    cw_id: uuid.UUID, body: CrosswalkUpdate, service: CwServiceDep
) -> CrosswalkRead:
    return await service.update_crosswalk(cw_id, body)


@crosswalks_router.delete(
    "/{cw_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[RequireAdmin]
)
async def delete_crosswalk(cw_id: uuid.UUID, service: CwServiceDep) -> None:
    await service.delete_crosswalk(cw_id)


# --------------------------- Traffic lights ---------------------------

tl_router = APIRouter(prefix="/traffic-lights", tags=["traffic-lights"])


@tl_router.get("", response_model=list[TrafficLightRead])
async def list_traffic_lights(
    service: TlServiceDep,
    bbox: str | None = Query(None),
    limit: int = Query(1000, ge=1, le=10000),
    offset: int = Query(0, ge=0),
) -> list[TrafficLightRead]:
    return await service.list_traffic_lights(bbox=bbox, limit=limit, offset=offset)


@tl_router.post(
    "",
    response_model=TrafficLightRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[RequireEditor],
)
async def create_traffic_light(body: TrafficLightCreate, service: TlServiceDep) -> TrafficLightRead:
    return await service.create_traffic_light(body)


@tl_router.get("/{tl_id}", response_model=TrafficLightRead)
async def get_traffic_light(tl_id: uuid.UUID, service: TlServiceDep) -> TrafficLightRead:
    return await service.get_traffic_light(tl_id)


@tl_router.patch("/{tl_id}", response_model=TrafficLightRead, dependencies=[RequireEditor])
async def update_traffic_light(
    tl_id: uuid.UUID, body: TrafficLightUpdate, service: TlServiceDep
) -> TrafficLightRead:
    return await service.update_traffic_light(tl_id, body)


@tl_router.delete("/{tl_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[RequireAdmin])
async def delete_traffic_light(tl_id: uuid.UUID, service: TlServiceDep) -> None:
    await service.delete_traffic_light(tl_id)


@tl_router.post("/rebind-near-road", status_code=status.HTTP_200_OK)
async def rebind_near_road(
    body: RebindRoadRequest,
    service: TlServiceDep,
) -> dict:
    """Rebind nearby traffic lights to a newly created road (internal service call)."""
    updated = await service.rebind_near_road(
        new_road_id=body.road_id,
        new_road_name=body.road_name,
        geom_json=body.geometry.model_dump_json(),
    )
    return {"updated": updated}


# ----------------------------- Export -----------------------------


@router.get("/export/crosswalks.xlsx")
async def export_crosswalks_xlsx(
    cw_service: CwServiceDep,
) -> StreamingResponse:
    from .export import _fetch_road_names

    crosswalks = await cw_service.list_crosswalks(limit=10000)
    road_ids = [cw.road_id for cw in crosswalks if cw.road_id is not None]
    road_names = await _fetch_road_names(road_ids)
    content = await generate_crosswalks_xlsx(crosswalks, road_names)
    return StreamingResponse(
        iter([content]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="crosswalks.xlsx"'},
    )


@router.get("/export/traffic-lights.xlsx")
async def export_traffic_lights_xlsx(
    tl_service: TlServiceDep,
) -> StreamingResponse:
    from .export import _fetch_road_names

    traffic_lights = await tl_service.list_traffic_lights(limit=10000)
    road_ids = {
        rid
        for tl in traffic_lights
        for rid in (tl.road_id, tl.secondary_road_id)
        if rid is not None
    }
    road_names = await _fetch_road_names(list(road_ids))
    content = await generate_traffic_lights_xlsx(traffic_lights, road_names)
    return StreamingResponse(
        iter([content]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="traffic-lights.xlsx"'},
    )


router.include_router(crosswalks_router)
router.include_router(tl_router)
