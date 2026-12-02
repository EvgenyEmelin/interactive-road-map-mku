import uuid
from datetime import datetime
from typing import Literal

from geojson_pydantic import Point
from pydantic import BaseModel, ConfigDict

CrosswalkKind = Literal["regulated", "unregulated"]
TrafficLightKind = Literal["pedestrian", "vehicle", "combined"]


class CrosswalkCreate(BaseModel):
    geometry: Point
    kind: CrosswalkKind = "unregulated"
    has_markings: bool = True
    has_lighting: bool = False
    notes: str | None = None
    road_id: uuid.UUID | None = None


class CrosswalkUpdate(BaseModel):
    kind: CrosswalkKind | None = None
    has_markings: bool | None = None
    has_lighting: bool | None = None
    notes: str | None = None
    road_id: uuid.UUID | None = None


class CrosswalkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    road_id: uuid.UUID | None
    geometry: dict
    kind: CrosswalkKind
    has_markings: bool
    has_lighting: bool
    notes: str | None
    created_at: datetime


class TrafficLightCreate(BaseModel):
    geometry: Point
    kind: TrafficLightKind = "vehicle"
    has_sound_signal: bool = False
    notes: str | None = None
    road_id: uuid.UUID | None = None


class TrafficLightUpdate(BaseModel):
    kind: TrafficLightKind | None = None
    has_sound_signal: bool | None = None
    notes: str | None = None
    road_id: uuid.UUID | None = None


class TrafficLightRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    road_id: uuid.UUID | None
    geometry: dict
    kind: TrafficLightKind
    has_sound_signal: bool
    notes: str | None
    created_at: datetime
