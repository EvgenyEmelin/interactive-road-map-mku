import { create } from 'zustand'
import type { LineString, Point } from 'geojson'
import { api, tokenStorage, type User } from './api/client'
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
  // Auth
  user: User | null
  authReady: boolean
  canEdit: boolean
  isAdmin: boolean

  // Data
  roads: Road[]
  crosswalks: Crosswalk[]
  trafficLights: TrafficLight[]
  loading: boolean
  error: string | null

  // UI
  selection: Selection
  drawMode: DrawMode
  pending: PendingGeometry | null

  // Actions
  initAuth: () => Promise<void>
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  reload: () => Promise<void>
  select: (s: Selection) => void
  setDrawMode: (m: DrawMode) => void
  setPending: (p: PendingGeometry | null) => void
}

const getPermissions = (user: User | null) => ({
  canEdit: user?.role === 'admin' || user?.role === 'editor',
  isAdmin: user?.role === 'admin',
})

export const useAppStore = create<AppState>((set, get) => ({
  user: null,
  authReady: false,
  canEdit: false,
  isAdmin: false,

  roads: [],
  crosswalks: [],
  trafficLights: [],
  loading: false,
  error: null,

  selection: null,
  drawMode: 'idle',
  pending: null,

  initAuth: async () => {
    const token = tokenStorage.get()
    if (!token) {
      set({ user: null, authReady: true, ...getPermissions(null) })
      return
    }
    try {
      const user = await api.auth.me()
      set({ user, authReady: true, ...getPermissions(user) })
    } catch {
      tokenStorage.clear()
      set({ user: null, authReady: true, ...getPermissions(null) })
    }
  },

  login: async (username, password) => {
    set({ loading: true, error: null })
    try {
      const { access_token, user } = await api.auth.login(username, password)
      tokenStorage.set(access_token)
      set({ user, loading: false, ...getPermissions(user) })
      await get().reload()
    } catch (e) {
      set({ loading: false, error: e instanceof Error ? e.message : String(e) })
      throw e
    }
  },

  logout: () => {
    tokenStorage.clear()
    set({
      user: null,
      drawMode: 'idle',
      pending: null,
      ...getPermissions(null),
    })
  },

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
  setDrawMode: (drawMode) => {
    if (!get().canEdit && drawMode !== 'idle') return
    set({ drawMode, pending: null })
  },
  setPending: (pending) => set({ pending }),
}))
