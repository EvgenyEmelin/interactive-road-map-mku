import json
import uuid

from geoalchemy2 import Geography
from geoalchemy2.shape import from_shape
from shapely.geometry import shape
from sqlalchemy import func, select, update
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
            crossing_level=cw.crossing_level,
            kind=cw.kind,
            has_call_button=cw.has_call_button,
            has_separate_pedestrian_phase=cw.has_separate_pedestrian_phase,
            has_countdown_timer=cw.has_countdown_timer,
            has_sound_signal=cw.has_sound_signal,
            lanes_count=cw.lanes_count,
            width_m=cw.width_m,
            length_m=cw.length_m,
            safety_island=cw.safety_island,
            t7_beacon=cw.t7_beacon,
            has_speed_bump=cw.has_speed_bump,
            has_guardrails=cw.has_guardrails,
            has_lighting=cw.has_lighting,
            lighting_working=cw.lighting_working,
            has_projection_lighting=cw.has_projection_lighting,
            near_school=cw.near_school,
            traffic_intensity=cw.traffic_intensity,
            has_markings=cw.has_markings,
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
        is_regulated = body.kind == "regulated"
        cw = Crosswalk(
            road_id=resolved_road_id,
            crossing_level=body.crossing_level,
            kind=body.kind,
            has_call_button=body.has_call_button if is_regulated else False,
            has_separate_pedestrian_phase=(
                body.has_separate_pedestrian_phase if is_regulated else False
            ),
            has_countdown_timer=body.has_countdown_timer if is_regulated else False,
            has_sound_signal=body.has_sound_signal if is_regulated else False,
            lanes_count=body.lanes_count,
            width_m=body.width_m,
            length_m=body.length_m,
            safety_island=body.safety_island,
            t7_beacon=body.t7_beacon,
            has_speed_bump=body.has_speed_bump,
            has_guardrails=body.has_guardrails,
            has_lighting=body.has_lighting,
            lighting_working=body.lighting_working if body.has_lighting else False,
            has_projection_lighting=body.has_projection_lighting,
            near_school=body.near_school,
            traffic_intensity=body.traffic_intensity,
            has_markings=body.has_markings,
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
        if cw.kind != "regulated":
            cw.has_call_button = False
            cw.has_separate_pedestrian_phase = False
            cw.has_countdown_timer = False
            cw.has_sound_signal = False
        if not cw.has_lighting:
            cw.lighting_working = False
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
            intersection_name=tl.intersection_name,
            location_type=tl.location_type,
            balance_holder=tl.balance_holder,
            maintenance_org=tl.maintenance_org,
            kind=tl.kind,
            installed_types=tl.installed_types,
            work_mode=tl.work_mode,
            night_yellow_hours=tl.night_yellow_hours,
            control_type=tl.control_type,
            has_separate_pedestrian_phase=tl.has_separate_pedestrian_phase,
            controller_brand_model=tl.controller_brand_model,
            controller_year=tl.controller_year,
            controller_serial=tl.controller_serial,
            controller_mount=tl.controller_mount,
            light_source=tl.light_source,
            aperture_mm=tl.aperture_mm,
            support_type=tl.support_type,
            support_material=tl.support_material,
            has_countdown_timer=tl.has_countdown_timer,
            has_yield_pedestrian_sign=tl.has_yield_pedestrian_sign,
            has_led_contours=tl.has_led_contours,
            cable_laying=tl.cable_laying,
            cable_condition=tl.cable_condition,
            power_connection_point=tl.power_connection_point,
            meter_number=tl.meter_number,
            backup_power=tl.backup_power,
            near_school=tl.near_school,
            has_sound_signal=tl.has_sound_signal,
            has_vibro_module=tl.has_vibro_module,
            has_night_quiet_mode=tl.has_night_quiet_mode,
            tvp_count=tl.tvp_count,
            tvp_type=tl.tvp_type,
            tvp_accessible_height=tl.tvp_accessible_height,
            tvp_indicator_working=tl.tvp_indicator_working,
            asudd_connected=tl.asudd_connected,
            asudd_channel=tl.asudd_channel,
            detectors_info=tl.detectors_info,
            has_overview_cameras=tl.has_overview_cameras,
            has_traffic_enforcement_cameras=tl.has_traffic_enforcement_cameras,
            built_year=tl.built_year,
            modernized_year=tl.modernized_year,
            technical_condition=tl.technical_condition,
            odd_scheme_url=tl.odd_scheme_url,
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
        self,
        body: TrafficLightCreate,
        resolved_road_id: uuid.UUID | None,
        secondary_road_id: uuid.UUID | None = None,
    ) -> TrafficLightRead:
        geom = shape(body.geometry.model_dump())
        data = body.model_dump(exclude={"geometry", "road_id", "secondary_road_id"})
        tl = TrafficLight(
            road_id=resolved_road_id,
            secondary_road_id=secondary_road_id,
            geom=from_shape(geom, srid=4326),
            **data,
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

    async def rebind_near_road(
        self,
        new_road_id: uuid.UUID,
        new_road_name: str,
        geom_json: str,
    ) -> int:
        """Find traffic lights (within 30 m) and unbound crosswalks (within 40 m)
        near the new road geometry and rebind them.

        Returns the total number of updated objects.
        """
        road_geog = func.cast(
            func.ST_SetSRID(func.ST_GeomFromGeoJSON(geom_json), 4326),
            Geography,
        )

        # 1. Привязываем светофоры в радиусе 30 метров
        stmt = select(TrafficLight).where(
            func.ST_DWithin(
                func.cast(TrafficLight.geom, Geography),
                road_geog,
                30,
            )
        )
        result = await self.db.execute(stmt)
        tls = result.scalars().all()

        updated = 0
        for tl in tls:
            changed = False
            if tl.road_id is None:
                tl.road_id = new_road_id
                changed = True
                if not tl.intersection_name:
                    tl.intersection_name = new_road_name
                    changed = True
            elif tl.road_id != new_road_id and tl.secondary_road_id is None:
                tl.secondary_road_id = new_road_id
                changed = True
                if tl.intersection_name and "—" not in tl.intersection_name:
                    tl.intersection_name = f"{tl.intersection_name} — {new_road_name}"
                    changed = True
                elif not tl.intersection_name:
                    tl.intersection_name = new_road_name
                    changed = True
            if changed:
                updated += 1

        # 2. Привязываем непривязанные пешеходные переходы в радиусе 40 метров
        cw_stmt = (
            update(Crosswalk)
            .where(
                Crosswalk.road_id.is_(None),
                func.ST_DWithin(
                    func.cast(Crosswalk.geom, Geography),
                    road_geog,
                    40,
                ),
            )
            .values(road_id=new_road_id)
        )
        cw_res = await self.db.execute(cw_stmt)
        updated += cw_res.rowcount or 0

        if updated:
            await self.db.commit()
        return updated


