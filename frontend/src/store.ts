import { create } from 'zustand'
import type { LineString, Point } from 'geojson'
import { api } from './api/client'
import type { Crosswalk, Road, TrafficLight } from './api/types'

export type DrawMode = 'idle' | 'road' | 'crosswalk' | 'traffic_light'

export type Selection =
  | { kind: 'road'; id: string }
  | { kind: 'crosswalk'; id: string }
  | { kind: 'traffic_light'; id: string }
  | null

export type PendingGeometry =
  | { kind: 'road'; geometry: LineString }
  | { kind: 'crosswalk'; geometry: Point }
  | { kind: 'traffic_light'; geometry: Point }

interface AppState {
  roads: Road[]
  crosswalks: Crosswalk[]
  trafficLights: TrafficLight[]
  loading: boolean
  error: string | null

  selection: Selection
  drawMode: DrawMode
  pending: PendingGeometry | null

  reload: () => Promise<void>
  select: (s: Selection) => void
  setDrawMode: (m: DrawMode) => void
  setPending: (p: PendingGeometry | null) => void
}

export const useAppStore = create<AppState>((set) => ({
  roads: [],
  crosswalks: [],
  trafficLights: [],
  loading: false,
  error: null,

  selection: null,
  drawMode: 'idle',
  pending: null,

  reload: async () => {
    set({ loading: true, error: null })
    try {
      const [roads, crosswalks, trafficLights] = await Promise.all([
        api.roads.list(),
        api.crosswalks.list(),
        api.trafficLights.list(),
      ])
      set({ roads, crosswalks, trafficLights, loading: false })
    } catch (e) {
      set({ loading: false, error: e instanceof Error ? e.message : String(e) })
    }
  },

  select: (selection) => set({ selection }),
  setDrawMode: (drawMode) => set({ drawMode, pending: null }),
  setPending: (pending) => set({ pending }),
}))