import type { LineString, Point } from 'geojson'

export type RoadType = 'local' | 'arterial' | 'highway' | 'service'

export interface Road {
  id: string
  name: string
  road_type: RoadType
  notes: string | null
  geometry: LineString
  length_m: number | null
  created_at: string
  updated_at: string
}

export interface RoadCreate {
  name: string
  road_type: RoadType
  notes?: string | null
  geometry: LineString
}

export type RoadUpdate = Partial<Omit<RoadCreate, 'geometry'>> & { geometry?: LineString }

export interface RoadDocument {
  id: string
  road_id: string
  title: string
  filename: string
  content_type: string
  size_bytes: number
  doc_type: string
  uploaded_at: string
}

export type CrossingLevel = 'at_grade' | 'elevated' | 'underground'
export type CrosswalkKind = 'regulated' | 'unregulated'
export type SafetyIslandType = 'none' | 'constructive' | 'markings'
export type T7BeaconType = 'none' | 'one_side' | 'both_sides' | 'g_support'
export type TrafficIntensity = 'low' | 'medium' | 'high'

export interface Crosswalk {
  id: string
  road_id: string | null
  geometry: Point
  crossing_level: CrossingLevel
  kind: CrosswalkKind
  is_regulated?: boolean

  has_call_button: boolean
  has_separate_pedestrian_phase: boolean
  has_countdown_timer: boolean
  has_sound_signal: boolean

  lanes_count: number | null
  width_m: number | null
  length_m: number | null

  safety_island: SafetyIslandType
  t7_beacon: T7BeaconType
  has_speed_bump: boolean
  has_guardrails: boolean

  has_lighting: boolean
  lighting_working: boolean
  has_projection_lighting: boolean
  near_school: boolean
  traffic_intensity: TrafficIntensity

  has_markings: boolean
  notes: string | null
  created_at: string
}

export interface CrosswalkCreate {
  geometry: Point
  road_id?: string | null

  crossing_level: CrossingLevel
  kind: CrosswalkKind

  has_call_button: boolean
  has_separate_pedestrian_phase: boolean
  has_countdown_timer: boolean
  has_sound_signal: boolean

  lanes_count?: number | null
  width_m?: number | null
  length_m?: number | null

  safety_island: SafetyIslandType
  t7_beacon: T7BeaconType
  has_speed_bump: boolean
  has_guardrails: boolean

  has_lighting: boolean
  lighting_working: boolean
  has_projection_lighting: boolean
  near_school: boolean
  traffic_intensity: TrafficIntensity

  has_markings: boolean
  notes?: string | null
}

export const CROSSING_LEVEL_LABELS: Record<CrossingLevel, string> = {
  at_grade: 'Наземный (в одном уровне)',
  elevated: 'Надземный',
  underground: 'Подземный',
}

export const SAFETY_ISLAND_LABELS: Record<SafetyIslandType, string> = {
  none: 'Нет',
  constructive: 'Есть (конструктивно выделенный)',
  markings: 'Есть (выделен разметкой)',
}

export const T7_BEACON_LABELS: Record<T7BeaconType, string> = {
  none: 'Не оборудован',
  one_side: 'С одной стороны',
  both_sides: 'С двух сторон',
  g_support: 'На Г-образных опорах над ПЧ',
}

export const TRAFFIC_INTENSITY_LABELS: Record<TrafficIntensity, string> = {
  low: 'Низкая',
  medium: 'Средняя',
  high: 'Высокая',
}

export type TrafficLightKind =
  | 'pedestrian'
  | 'vehicle'
  | 'combined'
  | 'transit'
  | 'reversible'
  | 'railway'

export type LocationType = 'cross_x' | 'cross_t' | 'roundabout' | 'linear' | 'crosswalk'
export type WorkMode = 'continuous' | 'night_yellow' | 'seasonal' | 'scheduled'
export type ControlType = 'local_fixed' | 'local_multi' | 'coordinated' | 'adaptive' | 'call_tvp'
export type ControllerMount = 'pole' | 'cabinet'
export type LightSource = 'led' | 'incandescent'
export type SupportType = 'g_shape' | 'p_shape' | 'straight' | 'cable' | 'lighting_pole'
export type SupportMaterial = 'galvanized' | 'painted_metal' | 'reinforced_concrete'
export type CableLaying = 'underground' | 'overhead_sip'
export type CableCondition = 'good' | 'satisfactory' | 'worn'
export type BackupPower = 'none' | 'ups' | 'solar'
export type TvpType = 'none' | 'mechanical' | 'touch'
export type TechnicalCondition = 'ok' | 'minor_repair' | 'major_reconstruction'

export interface TrafficLight {
  id: string
  road_id: string | null
  secondary_road_id: string | null
  geometry: Point

  intersection_name: string | null
  location_type: LocationType
  balance_holder: string | null
  maintenance_org: string | null
  kind: TrafficLightKind
  installed_types: string | null

  work_mode: WorkMode
  night_yellow_hours: string | null
  control_type: ControlType
  has_separate_pedestrian_phase: boolean

  controller_brand_model: string | null
  controller_year: number | null
  controller_serial: string | null
  controller_mount: ControllerMount

  light_source: LightSource
  aperture_mm: number
  support_type: SupportType
  support_material: SupportMaterial

  has_countdown_timer: boolean
  has_yield_pedestrian_sign: boolean
  has_led_contours: boolean

  cable_laying: CableLaying
  cable_condition: CableCondition
  power_connection_point: string | null
  meter_number: string | null
  backup_power: BackupPower

  near_school: boolean
  has_sound_signal: boolean
  has_vibro_module: boolean
  has_night_quiet_mode: boolean

  tvp_count: number
  tvp_type: TvpType
  tvp_accessible_height: boolean
  tvp_indicator_working: boolean

  asudd_connected: boolean
  asudd_channel: string | null

  detectors_info: string | null
  has_overview_cameras: boolean
  has_traffic_enforcement_cameras: boolean

  built_year: number | null
  modernized_year: number | null
  technical_condition: TechnicalCondition
  odd_scheme_url: string | null

  notes: string | null
  created_at: string
}

export type TrafficLightCreate = Omit<TrafficLight, 'id' | 'created_at'>

export type TrafficLightFormValues = Omit<TrafficLightCreate, 'geometry'> & {
  secondary_road_id: string | null
}

export const TL_KIND_LABELS: Record<TrafficLightKind, string> = {
  combined: 'Транспортно-пешеходный',
  pedestrian: 'Чисто пешеходный',
  vehicle: 'Транспортный',
  transit: 'Для маршрутного транспорта',
  reversible: 'Реверсивный',
  railway: 'Для ж/д переезда',
}

export const LOCATION_TYPE_LABELS: Record<LocationType, string> = {
  cross_x: 'Перекрёсток Х-образный',
  cross_t: 'Перекрёсток Т-образный',
  roundabout: 'Кольцевое пересечение',
  linear: 'Линейный участок (перегон)',
  crosswalk: 'Пешеходный переход',
}

export const WORK_MODE_LABELS: Record<WorkMode, string> = {
  continuous: 'Круглосуточный (регулирование)',
  night_yellow: 'С переходом в ночной ЖМ',
  seasonal: 'Сезонный',
  scheduled: 'По расписанию',
}

export const CONTROL_TYPE_LABELS: Record<ControlType, string> = {
  local_fixed: 'Локальный (жёсткий цикл)',
  local_multi: 'Локальный (многопрограммный)',
  coordinated: 'Координированный («зелёная волна»)',
  adaptive: 'Адаптивный (от детекторов)',
  call_tvp: 'Вызывной (с кнопкой ТВП)',
}

export const SUPPORT_TYPE_LABELS: Record<SupportType, string> = {
  g_shape: 'Г-образная (консольная)',
  p_shape: 'П-образная (рамная)',
  straight: 'Прямая колонка',
  cable: 'На тросовых растяжках',
  lighting_pole: 'На опоре освещения',
}

export const SUPPORT_MATERIAL_LABELS: Record<SupportMaterial, string> = {
  galvanized: 'Оцинкованная сталь',
  painted_metal: 'Окрашенный металл',
  reinforced_concrete: 'Железобетон',
}

export const TECHNICAL_CONDITION_LABELS: Record<TechnicalCondition, string> = {
  ok: 'Исправен и соответствует ГОСТ',
  minor_repair: 'Требует текущего ремонта',
  major_reconstruction: 'Требует капитальной реконструкции',
}
