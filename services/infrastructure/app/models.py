import uuid
from datetime import datetime

from geoalchemy2 import Geometry, WKBElement
from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from shared.db import Base


class Crosswalk(Base):
    __tablename__ = "crosswalks"
    __table_args__ = (
        CheckConstraint("kind IN ('regulated','unregulated')", name="ck_crosswalk_kind"),
        Index("idx_crosswalks_geom", "geom", postgresql_using="gist"),
        Index("idx_crosswalks_road", "road_id"),
        {"schema": "infrastructure"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    road_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    geom: Mapped[WKBElement] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False, default="unregulated")
    has_markings: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    has_lighting: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class TrafficLight(Base):
    __tablename__ = "traffic_lights"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('pedestrian','vehicle','combined')", name="ck_traffic_light_kind"
        ),
        Index("idx_traffic_lights_geom", "geom", postgresql_using="gist"),
        Index("idx_traffic_lights_road", "road_id"),
        {"schema": "infrastructure"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    road_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    geom: Mapped[WKBElement] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False, default="vehicle")
    has_sound_signal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
