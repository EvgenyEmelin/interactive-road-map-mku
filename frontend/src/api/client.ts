import type {
  Crosswalk,
  CrosswalkCreate,
  Road,
  RoadCreate,
  RoadDocument,
  RoadUpdate,
  TrafficLight,
  TrafficLightCreate,
} from './types'

const BASE = import.meta.env.VITE_API_BASE ?? '/api'

async function http<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (!(init.body instanceof FormData) && init.body) {
    headers.set('Content-Type', 'application/json')
  }
  // сюда позже добавится Authorization: Bearer <token>
  const res = await fetch(BASE + path, { ...init, headers })
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new Error(`${res.status} ${res.statusText}${text ? ` — ${text.slice(0, 300)}` : ''}`)
  }
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

export const api = {
  roads: {
    list: () => http<Road[]>('/roads'),
    get: (id: string) => http<Road>(`/roads/${id}`),
    create: (body: RoadCreate) => http<Road>('/roads', { method: 'POST', body: JSON.stringify(body) }),
    update: (id: string, body: RoadUpdate) =>
      http<Road>(`/roads/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
    remove: (id: string) => http<void>(`/roads/${id}`, { method: 'DELETE' }),
  },

  documents: {
    listByRoad: (roadId: string) => http<RoadDocument[]>(`/roads/${roadId}/documents`),
    upload: (roadId: string, file: File, meta: { title: string; docType: string }) => {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('title', meta.title || file.name)
      fd.append('doc_type', meta.docType)
      return http<RoadDocument>(`/roads/${roadId}/documents`, { method: 'POST', body: fd })
    },
    downloadUrl: (docId: string) => `${BASE}/documents/${docId}/download`,
    remove: (docId: string) => http<void>(`/documents/${docId}`, { method: 'DELETE' }),
  },

  crosswalks: {
    list: () => http<Crosswalk[]>('/crosswalks'),
    create: (body: CrosswalkCreate) =>
      http<Crosswalk>('/crosswalks', { method: 'POST', body: JSON.stringify(body) }),
    update: (id: string, body: Partial<CrosswalkCreate>) =>
      http<Crosswalk>(`/crosswalks/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
    remove: (id: string) => http<void>(`/crosswalks/${id}`, { method: 'DELETE' }),
  },

  trafficLights: {
    list: () => http<TrafficLight[]>('/traffic-lights'),
    create: (body: TrafficLightCreate) =>
      http<TrafficLight>('/traffic-lights', { method: 'POST', body: JSON.stringify(body) }),
    update: (id: string, body: Partial<TrafficLightCreate>) =>
      http<TrafficLight>(`/traffic-lights/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
    remove: (id: string) => http<void>(`/traffic-lights/${id}`, { method: 'DELETE' }),
  },
}