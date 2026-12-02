import json
import uuid

from geoalchemy2.shape import from_shape
from shapely.geometry import shape
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Crosswalk, TrafficLight
from .schemas import CrosswalkCreate, CrosswalkRead, TrafficLightCreate, TrafficLightRead


class CrosswalkRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    @staticmethod
    def _to_read(row) -> CrosswalkRead:
        cw, geojson = row
        return CrosswalkRead(
            id=cw.id,
            road_id=cw.road_id,
            geometry=json.loads(geojson),
            kind=cw.kind,
            has_markings=cw.has_markings,
            has_lighting=cw.has_lighting,
            notes=cw.notes,
            created_at=cw.created_at,
        )

    async def list_items(
        self,
        bbox: tuple[float, float, float, float] | None = None,
        limit: int = 1000,
        offset: int = 0,
    ) -> list[CrosswalkRead]:
        stmt = select(Crosswalk, func.ST_AsGeoJSON(Crosswalk.geom))
        if bbox is not None:
            minx, miny, maxx, maxy = bbox
            stmt = stmt.where(
                func.ST_Intersects(
                    Crosswalk.geom,
                    func.ST_MakeEnvelope(minx, miny, maxx, maxy, 4326),
                )
            )
        stmt = stmt.order_by(Crosswalk.created_at.desc()).limit(limit).offset(offset)
        rows = (await self.db.execute(stmt)).all()
        return [self._to_read(r) for r in rows]

    async def get_read_by_id(self, cw_id: uuid.UUID) -> CrosswalkRead | None:
        stmt = select(Crosswalk, func.ST_AsGeoJSON(Crosswalk.geom)).where(Crosswalk.id == cw_id)
        row = (await self.db.execute(stmt)).first()
        return self._to_read(row) if row is not None else None

    async def get_model_by_id(self, cw_id: uuid.UUID) -> Crosswalk | None:
        return await self.db.get(Crosswalk, cw_id)

    async def create(
        self, body: CrosswalkCreate, resolved_road_id: uuid.UUID | None
    ) -> CrosswalkRead:
        geom = shape(body.geometry.model_dump())
        cw = Crosswalk(
            road_id=resolved_road_id,
            kind=body.kind,
            has_markings=body.has_markings,
            has_lighting=body.has_lighting,
            notes=body.notes,
            geom=from_shape(geom, srid=4326),
        )
        self.db.add(cw)
        await self.db.commit()
        created = await self.get_read_by_id(cw.id)
        assert created is not None
        return created

    async def update(self, cw: Crosswalk, data: dict) -> CrosswalkRead:
        for k, v in data.items():
            setattr(cw, k, v)
        await self.db.commit()
        updated = await self.get_read_by_id(cw.id)
        assert updated is not None
        return updated

    async def delete(self, cw: Crosswalk) -> None:
        await self.db.delete(cw)
        await self.db.commit()


class TrafficLightRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    @staticmethod
    def _to_read(row) -> TrafficLightRead:
        tl, geojson = row
        return TrafficLightRead(
            id=tl.id,
            road_id=tl.road_id,
            geometry=json.loads(geojson),
            kind=tl.kind,
            has_sound_signal=tl.has_sound_signal,
            notes=tl.notes,
            created_at=tl.created_at,
        )

    async def list_items(
        self,
        bbox: tuple[float, float, float, float] | None = None,
        limit: int = 1000,
        offset: int = 0,
    ) -> list[TrafficLightRead]:
        stmt = select(TrafficLight, func.ST_AsGeoJSON(TrafficLight.geom))
        if bbox is not None:
            minx, miny, maxx, maxy = bbox
            stmt = stmt.where(
                func.ST_Intersects(
                    TrafficLight.geom,
                    func.ST_MakeEnvelope(minx, miny, maxx, maxy, 4326),
                )
            )
        stmt = stmt.order_by(TrafficLight.created_at.desc()).limit(limit).offset(offset)
        rows = (await self.db.execute(stmt)).all()
        return [self._to_read(r) for r in rows]

    async def get_read_by_id(self, tl_id: uuid.UUID) -> TrafficLightRead | None:
        stmt = select(TrafficLight, func.ST_AsGeoJSON(TrafficLight.geom)).where(
            TrafficLight.id == tl_id
        )
        row = (await self.db.execute(stmt)).first()
        return self._to_read(row) if row is not None else None

    async def get_model_by_id(self, tl_id: uuid.UUID) -> TrafficLight | None:
        return await self.db.get(TrafficLight, tl_id)

    async def create(
        self, body: TrafficLightCreate, resolved_road_id: uuid.UUID | None
    ) -> TrafficLightRead:
        geom = shape(body.geometry.model_dump())
        tl = TrafficLight(
            road_id=resolved_road_id,
            kind=body.kind,
            has_sound_signal=body.has_sound_signal,
            notes=body.notes,
            geom=from_shape(geom, srid=4326),
        )
        self.db.add(tl)
        await self.db.commit()
        created = await self.get_read_by_id(tl.id)
        assert created is not None
        return created

    async def update(self, tl: TrafficLight, data: dict) -> TrafficLightRead:
        for k, v in data.items():
            setattr(tl, k, v)
        await self.db.commit()
        updated = await self.get_read_by_id(tl.id)
        assert updated is not None
        return updated

    async def delete(self, tl: TrafficLight) -> None:
        await self.db.delete(tl)
        await self.db.commit()
