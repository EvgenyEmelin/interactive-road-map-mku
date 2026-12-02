import uuid
from datetime import datetime
from typing import Literal

from geojson_pydantic import LineString
from pydantic import BaseModel, ConfigDict, Field

RoadType = Literal["local", "arterial", "highway", "service"]


class RoadCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    road_type: RoadType = "local"
    notes: str | None = None
    geometry: LineString


class RoadUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    road_type: RoadType | None = None
    notes: str | None = None


class RoadRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    road_type: RoadType
    notes: str | None
    geometry: dict
    length_m: float | None
    created_at: datetime
    updated_at: datetime
