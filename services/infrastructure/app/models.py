import uuid
from datetime import datetime

from geoalchemy2 import Geometry, WKBElement
from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from shared.db import Base


class Crosswalk(Base):
    __tablename__ = "crosswalks"
    __table_args__ = (
        CheckConstraint(
            "crossing_level IN ('at_grade','elevated','underground')",
            name="ck_crosswalk_crossing_level",
        ),
        CheckConstraint("kind IN ('regulated','unregulated')", name="ck_crosswalk_kind"),
        CheckConstraint(
            "safety_island IN ('none','constructive','markings')",
            name="ck_crosswalk_safety_island",
        ),
        CheckConstraint(
            "t7_beacon IN ('none','one_side','both_sides','g_support')",
            name="ck_crosswalk_t7_beacon",
        ),
        CheckConstraint(
            "traffic_intensity IN ('low','medium','high')",
            name="ck_crosswalk_traffic_intensity",
        ),
        Index("idx_crosswalks_geom", "geom", postgresql_using="gist"),
        Index("idx_crosswalks_road", "road_id"),
        {"schema": "infrastructure"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    road_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    geom: Mapped[WKBElement] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False), nullable=False
    )

    # 1. Вид перехода
    crossing_level: Mapped[str] = mapped_column(String(32), nullable=False, default="at_grade")
    # 2. Тип регулирования
    kind: Mapped[str] = mapped_column(String(16), nullable=False, default="unregulated")

    # 3. Тип светофорного регулирования (для регулируемых)
    has_call_button: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_separate_pedestrian_phase: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    has_countdown_timer: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_sound_signal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # 4. Количество пересекаемых полос движения
    lanes_count: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # 5. Ширина и длина перехода (в метрах)
    width_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    length_m: Mapped[float | None] = mapped_column(Float, nullable=True)

    # 6. Наличие островка безопасности
    safety_island: Mapped[str] = mapped_column(String(32), nullable=False, default="none")

    # 7. Светофор Т.7 (желтый мигающий)
    t7_beacon: Mapped[str] = mapped_column(String(32), nullable=False, default="none")

    # 8. Искусственные неровности (ИДН)
    has_speed_bump: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # 9. Пешеходные ограждения
    has_guardrails: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # 10. Стационарное освещение и его исправность
    has_lighting: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    lighting_working: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # 11. Проекционная подсветка («проекционный переход»)
    has_projection_lighting: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # 12. Близость к образовательным организациям
    near_school: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # 13. Интенсивность движения
    traffic_intensity: Mapped[str] = mapped_column(String(32), nullable=False, default="medium")

    has_markings: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class TrafficLight(Base):
    __tablename__ = "traffic_lights"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('pedestrian','vehicle','combined','transit','reversible','railway')",
            name="ck_traffic_light_kind",
        ),
        CheckConstraint(
            "location_type IN ('cross_x','cross_t','roundabout','linear','crosswalk')",
            name="ck_traffic_light_location_type",
        ),
        CheckConstraint(
            "work_mode IN ('continuous','night_yellow','seasonal','scheduled')",
            name="ck_traffic_light_work_mode",
        ),
        CheckConstraint(
            "control_type IN ('local_fixed','local_multi','coordinated','adaptive','call_tvp')",
            name="ck_traffic_light_control_type",
        ),
        CheckConstraint(
            "light_source IN ('led','incandescent')",
            name="ck_traffic_light_source",
        ),
        CheckConstraint(
            "technical_condition IN ('ok','minor_repair','major_reconstruction')",
            name="ck_traffic_light_condition",
        ),
        Index("idx_traffic_lights_geom", "geom", postgresql_using="gist"),
        Index("idx_traffic_lights_road", "road_id"),
        Index("idx_traffic_lights_secondary_road", "secondary_road_id"),
        {"schema": "infrastructure"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    road_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    secondary_road_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, index=True
    )
    geom: Mapped[WKBElement] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False), nullable=False
    )

    intersection_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    location_type: Mapped[str] = mapped_column(String(32), nullable=False, default="cross_x")
    balance_holder: Mapped[str | None] = mapped_column(String(255), nullable=True)
    maintenance_org: Mapped[str | None] = mapped_column(String(255), nullable=True)
    kind: Mapped[str] = mapped_column(String(24), nullable=False, default="combined")
    installed_types: Mapped[str | None] = mapped_column(String(255), nullable=True)

    work_mode: Mapped[str] = mapped_column(String(32), nullable=False, default="continuous")
    night_yellow_hours: Mapped[str | None] = mapped_column(String(64), nullable=True)
    control_type: Mapped[str] = mapped_column(String(32), nullable=False, default="local_fixed")
    has_separate_pedestrian_phase: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )

    controller_brand_model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    controller_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    controller_serial: Mapped[str | None] = mapped_column(String(128), nullable=True)
    controller_mount: Mapped[str] = mapped_column(String(32), nullable=False, default="cabinet")

    light_source: Mapped[str] = mapped_column(String(24), nullable=False, default="led")
    aperture_mm: Mapped[int] = mapped_column(Integer, nullable=False, default=200)
    support_type: Mapped[str] = mapped_column(String(32), nullable=False, default="straight")
    support_material: Mapped[str] = mapped_column(String(32), nullable=False, default="galvanized")

    has_countdown_timer: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_yield_pedestrian_sign: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_led_contours: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    cable_laying: Mapped[str] = mapped_column(String(32), nullable=False, default="underground")
    cable_condition: Mapped[str] = mapped_column(String(32), nullable=False, default="good")
    power_connection_point: Mapped[str | None] = mapped_column(String(255), nullable=True)
    meter_number: Mapped[str | None] = mapped_column(String(128), nullable=True)
    backup_power: Mapped[str] = mapped_column(String(32), nullable=False, default="none")

    near_school: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_sound_signal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_vibro_module: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_night_quiet_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    tvp_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tvp_type: Mapped[str] = mapped_column(String(32), nullable=False, default="none")
    tvp_accessible_height: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    tvp_indicator_working: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    asudd_connected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    asudd_channel: Mapped[str | None] = mapped_column(String(64), nullable=True)

    detectors_info: Mapped[str | None] = mapped_column(String(255), nullable=True)
    has_overview_cameras: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_traffic_enforcement_cameras: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )

    built_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    modernized_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    technical_condition: Mapped[str] = mapped_column(String(32), nullable=False, default="ok")
    odd_scheme_url: Mapped[str | None] = mapped_column(String(512), nullable=True)

    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
