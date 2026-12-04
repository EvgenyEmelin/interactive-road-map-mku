import uuid
from datetime import datetime
from typing import Literal

from geojson_pydantic import LineString, Point
from pydantic import BaseModel, ConfigDict, Field

CrossingLevel = Literal["at_grade", "elevated", "underground"]
CrosswalkKind = Literal["regulated", "unregulated"]
SafetyIslandType = Literal["none", "constructive", "markings"]
T7BeaconType = Literal["none", "one_side", "both_sides", "g_support"]
TrafficIntensity = Literal["low", "medium", "high"]
TrafficLightKind = Literal["pedestrian", "vehicle", "combined", "transit", "reversible", "railway"]
LocationType = Literal["cross_x", "cross_t", "roundabout", "linear", "crosswalk"]
WorkMode = Literal["continuous", "night_yellow", "seasonal", "scheduled"]
ControlType = Literal["local_fixed", "local_multi", "coordinated", "adaptive", "call_tvp"]
ControllerMount = Literal["pole", "cabinet"]
LightSource = Literal["led", "incandescent"]
SupportType = Literal["g_shape", "p_shape", "straight", "cable", "lighting_pole"]
SupportMaterial = Literal["galvanized", "painted_metal", "reinforced_concrete"]
CableLaying = Literal["underground", "overhead_sip"]
CableCondition = Literal["good", "satisfactory", "worn"]
BackupPower = Literal["none", "ups", "solar"]
TvpType = Literal["none", "mechanical", "touch"]
TechnicalCondition = Literal["ok", "minor_repair", "major_reconstruction"]


class CrosswalkCreate(BaseModel):
    geometry: Point
    road_id: uuid.UUID | None = None

    crossing_level: CrossingLevel = "at_grade"
    kind: CrosswalkKind = "unregulated"

    has_call_button: bool = False
    has_separate_pedestrian_phase: bool = False
    has_countdown_timer: bool = False
    has_sound_signal: bool = False

    lanes_count: int | None = Field(default=None, ge=1, le=16)
    width_m: float | None = Field(default=None, gt=0, le=50)
    length_m: float | None = Field(default=None, gt=0, le=200)

    safety_island: SafetyIslandType = "none"
    t7_beacon: T7BeaconType = "none"
    has_speed_bump: bool = False
    has_guardrails: bool = False

    has_lighting: bool = False
    lighting_working: bool = True
    has_projection_lighting: bool = False
    near_school: bool = False
    traffic_intensity: TrafficIntensity = "medium"

    has_markings: bool = True
    notes: str | None = None


class CrosswalkUpdate(BaseModel):
    road_id: uuid.UUID | None = None
    crossing_level: CrossingLevel | None = None
    kind: CrosswalkKind | None = None

    has_call_button: bool | None = None
    has_separate_pedestrian_phase: bool | None = None
    has_countdown_timer: bool | None = None
    has_sound_signal: bool | None = None

    lanes_count: int | None = Field(default=None, ge=1, le=16)
    width_m: float | None = Field(default=None, gt=0, le=50)
    length_m: float | None = Field(default=None, gt=0, le=200)

    safety_island: SafetyIslandType | None = None
    t7_beacon: T7BeaconType | None = None
    has_speed_bump: bool | None = None
    has_guardrails: bool | None = None

    has_lighting: bool | None = None
    lighting_working: bool | None = None
    has_projection_lighting: bool | None = None
    near_school: bool | None = None
    traffic_intensity: TrafficIntensity | None = None

    has_markings: bool | None = None
    notes: str | None = None


class CrosswalkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    road_id: uuid.UUID | None
    geometry: dict

    crossing_level: CrossingLevel
    kind: CrosswalkKind

    has_call_button: bool
    has_separate_pedestrian_phase: bool
    has_countdown_timer: bool
    has_sound_signal: bool

    lanes_count: int | None
    width_m: float | None
    length_m: float | None

    safety_island: SafetyIslandType
    t7_beacon: T7BeaconType
    has_speed_bump: bool
    has_guardrails: bool

    has_lighting: bool
    lighting_working: bool
    has_projection_lighting: bool
    near_school: bool
    traffic_intensity: TrafficIntensity

    has_markings: bool
    notes: str | None
    created_at: datetime


class TrafficLightCreate(BaseModel):
    geometry: Point
    road_id: uuid.UUID | None = None

    secondary_road_id: uuid.UUID | None = None


    intersection_name: str | None = None
    location_type: LocationType = "cross_x"
    balance_holder: str | None = None
    maintenance_org: str | None = None
    kind: TrafficLightKind = "combined"
    installed_types: str | None = None

    work_mode: WorkMode = "continuous"
    night_yellow_hours: str | None = None
    control_type: ControlType = "local_fixed"
    has_separate_pedestrian_phase: bool = False

    controller_brand_model: str | None = None
    controller_year: int | None = Field(default=None, ge=1980, le=2100)
    controller_serial: str | None = None
    controller_mount: ControllerMount = "cabinet"

    light_source: LightSource = "led"
    aperture_mm: int = 200
    support_type: SupportType = "straight"
    support_material: SupportMaterial = "galvanized"

    has_countdown_timer: bool = False
    has_yield_pedestrian_sign: bool = False
    has_led_contours: bool = False

    cable_laying: CableLaying = "underground"
    cable_condition: CableCondition = "good"
    power_connection_point: str | None = None
    meter_number: str | None = None
    backup_power: BackupPower = "none"

    near_school: bool = False
    has_sound_signal: bool = False
    has_vibro_module: bool = False
    has_night_quiet_mode: bool = False

    tvp_count: int = Field(default=0, ge=0, le=32)
    tvp_type: TvpType = "none"
    tvp_accessible_height: bool = True
    tvp_indicator_working: bool = True

    asudd_connected: bool = False
    asudd_channel: str | None = None

    detectors_info: str | None = None
    has_overview_cameras: bool = False
    has_traffic_enforcement_cameras: bool = False

    built_year: int | None = Field(default=None, ge=1960, le=2100)
    modernized_year: int | None = Field(default=None, ge=1960, le=2100)
    technical_condition: TechnicalCondition = "ok"
    odd_scheme_url: str | None = None

    notes: str | None = None


class TrafficLightUpdate(BaseModel):
    road_id: uuid.UUID | None = None
    intersection_name: str | None = None
    secondary_road_id: uuid.UUID | None = None

    location_type: LocationType | None = None
    balance_holder: str | None = None
    maintenance_org: str | None = None
    kind: TrafficLightKind | None = None
    installed_types: str | None = None

    work_mode: WorkMode | None = None
    night_yellow_hours: str | None = None
    control_type: ControlType | None = None
    has_separate_pedestrian_phase: bool | None = None

    controller_brand_model: str | None = None
    controller_year: int | None = Field(default=None, ge=1980, le=2100)
    controller_serial: str | None = None
    controller_mount: ControllerMount | None = None

    light_source: LightSource | None = None
    aperture_mm: int | None = None
    support_type: SupportType | None = None
    support_material: SupportMaterial | None = None

    has_countdown_timer: bool | None = None
    has_yield_pedestrian_sign: bool | None = None
    has_led_contours: bool | None = None

    cable_laying: CableLaying | None = None
    cable_condition: CableCondition | None = None
    power_connection_point: str | None = None
    meter_number: str | None = None
    backup_power: BackupPower | None = None

    near_school: bool | None = None
    has_sound_signal: bool | None = None
    has_vibro_module: bool | None = None
    has_night_quiet_mode: bool | None = None

    tvp_count: int | None = Field(default=None, ge=0, le=32)
    tvp_type: TvpType | None = None
    tvp_accessible_height: bool | None = None
    tvp_indicator_working: bool | None = None

    asudd_connected: bool | None = None
    asudd_channel: str | None = None

    detectors_info: str | None = None
    has_overview_cameras: bool | None = None
    has_traffic_enforcement_cameras: bool | None = None

    built_year: int | None = Field(default=None, ge=1960, le=2100)
    modernized_year: int | None = Field(default=None, ge=1960, le=2100)
    technical_condition: TechnicalCondition | None = None
    odd_scheme_url: str | None = None

    notes: str | None = None


class TrafficLightRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    road_id: uuid.UUID | None
    geometry: dict
    secondary_road_id: uuid.UUID | None = None


    intersection_name: str | None
    location_type: LocationType
    balance_holder: str | None
    maintenance_org: str | None
    kind: TrafficLightKind
    installed_types: str | None

    work_mode: WorkMode
    night_yellow_hours: str | None
    control_type: ControlType
    has_separate_pedestrian_phase: bool

    controller_brand_model: str | None
    controller_year: int | None
    controller_serial: str | None
    controller_mount: ControllerMount

    light_source: LightSource
    aperture_mm: int
    support_type: SupportType
    support_material: SupportMaterial

    has_countdown_timer: bool
    has_yield_pedestrian_sign: bool
    has_led_contours: bool

    cable_laying: CableLaying
    cable_condition: CableCondition
    power_connection_point: str | None
    meter_number: str | None
    backup_power: BackupPower

    near_school: bool
    has_sound_signal: bool
    has_vibro_module: bool
    has_night_quiet_mode: bool

    tvp_count: int
    tvp_type: TvpType
    tvp_accessible_height: bool
    tvp_indicator_working: bool

    asudd_connected: bool
    asudd_channel: str | None

    detectors_info: str | None
    has_overview_cameras: bool
    has_traffic_enforcement_cameras: bool

    built_year: int | None
    modernized_year: int | None
    technical_condition: TechnicalCondition
    odd_scheme_url: str | None

    notes: str | None
    created_at: datetime
    notes: str | None
    created_at: datetime


class RebindRoadRequest(BaseModel):
    road_id: uuid.UUID
    road_name: str
    geometry: LineString
