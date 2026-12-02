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

export interface Crosswalk {
  id: string
  road_id: string | null
  geometry: Point
  is_regulated: boolean
  has_markings: boolean
  has_lighting: boolean
  notes: string | null
  created_at: string
}

export interface CrosswalkCreate {
  geometry: Point
  is_regulated: boolean
  has_markings: boolean
  has_lighting: boolean
  notes?: string | null
  road_id?: string | null
}

export type TrafficLightKind = 'pedestrian' | 'vehicle' | 'combined'

export interface TrafficLight {
  id: string
  road_id: string | null
  geometry: Point
  kind: TrafficLightKind
  has_sound_signal: boolean
  notes: string | null
  created_at: string
}

export interface TrafficLightCreate {
  geometry: Point
  kind: TrafficLightKind
  has_sound_signal: boolean
  notes?: string | null
  road_id?: string | null
}