import json
import uuid

from geoalchemy2 import Geography
from geoalchemy2.shape import from_shape
from shapely.geometry import shape
from sqlalchemy import cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Road
from .schemas import RoadCreate, RoadRead

_READ_COLS = (
    Road,
    func.ST_AsGeoJSON(Road.geom).label("geojson"),
    func.ST_Length(cast(Road.geom, Geography)).label("length_m"),
)


class RoadRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    @staticmethod
    def _to_read(row) -> RoadRead:
        road, geojson, length_m = row
        return RoadRead(
            id=road.id,
            name=road.name,
            road_type=road.road_type,
            notes=road.notes,
            geometry=json.loads(geojson),
            length_m=float(length_m) if length_m is not None else None,
            created_at=road.created_at,
            updated_at=road.updated_at,
        )

    async def list_roads(
        self,
        bbox: tuple[float, float, float, float] | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> list[RoadRead]:
        stmt = select(*_READ_COLS).order_by(Road.created_at.desc()).limit(limit).offset(offset)
        if bbox is not None:
            minx, miny, maxx, maxy = bbox
            stmt = stmt.where(
                func.ST_Intersects(
                    Road.geom,
                    func.ST_MakeEnvelope(minx, miny, maxx, maxy, 4326),
                )
            )
        rows = (await self.db.execute(stmt)).all()
        return [self._to_read(r) for r in rows]

    async def find_nearest_ids(
        self, lon: float, lat: float, max_distance_m: float = 50.0, limit: int = 2
    ) -> list[uuid.UUID]:
        point = func.ST_SetSRID(func.ST_MakePoint(lon, lat), 4326)
        stmt = (
            select(Road.id)
            .where(
                func.ST_DWithin(
                    cast(Road.geom, Geography),
                    cast(point, Geography),
                    max_distance_m,
                )
            )
            .order_by(Road.geom.op("<->")(point))
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_read_by_id(self, road_id: uuid.UUID) -> RoadRead | None:
        stmt = select(*_READ_COLS).where(Road.id == road_id)
        row = (await self.db.execute(stmt)).first()
        return self._to_read(row) if row is not None else None

    async def get_model_by_id(self, road_id: uuid.UUID) -> Road | None:
        return await self.db.get(Road, road_id)

    async def create(self, body: RoadCreate) -> RoadRead:
        geom = shape(body.geometry.model_dump())
        road = Road(
            name=body.name,
            road_type=body.road_type,
            notes=body.notes,
            geom=from_shape(geom, srid=4326),
        )
        self.db.add(road)
        await self.db.commit()
        created = await self.get_read_by_id(road.id)
        assert created is not None
        return created

    async def update(self, road: Road, data: dict) -> RoadRead:
        for k, v in data.items():
            setattr(road, k, v)
        await self.db.commit()
        updated = await self.get_read_by_id(road.id)
        assert updated is not None
        return updated

    async def delete(self, road: Road) -> None:
        await self.db.delete(road)
        await self.db.commit()
