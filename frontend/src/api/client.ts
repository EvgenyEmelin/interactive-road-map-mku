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
const TOKEN_KEY = 'auth_token'

export type UserRole = 'admin' | 'editor' | 'viewer'

export interface User {
  id: string
  username: string
  role: UserRole
}

export interface AuthResponse {
  access_token: string
  token_type?: string
  user: User
}

export interface AssistantSource {
  document_id: string
  title: string
  source_type: 'gost' | 'road_doc' | string
  road_id: string | null
  page_num: number
  chunk_index: number
  content: string
  score: number
}

export interface AgentStructuredOutput {
  answer: string
  norm_references: string[]
  findings: string[]
  recommendations: string[]
}

export interface AssistantChatResponse {
  answer: string
  structured?: AgentStructuredOutput | null
  sources: AssistantSource[]
}

export interface IndexedDocumentInfo {
  document_id: string
  title: string
  source_type: string
  road_id: string | null
  chunks_count: number
}

export const tokenStorage = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

async function http<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (!(init.body instanceof FormData) && init.body) {
    headers.set('Content-Type', 'application/json')
  }

  const token = tokenStorage.get()
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const res = await fetch(BASE + path, { ...init, headers })

  if (res.status === 401) {
    tokenStorage.clear()
    window.dispatchEvent(new Event('auth:unauthorized'))
  }

  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new Error(`${res.status} ${res.statusText}${text ? ` — ${text.slice(0, 300)}` : ''}`)
  }
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

export const api = {
  auth: {
    login: (username: string, password: string) =>
      http<AuthResponse>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      }),
    me: () => http<User>('/auth/me'),
  },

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
    create: (body: CrosswalkCreate) => http<Crosswalk>('/crosswalks', { method: 'POST', body: JSON.stringify(body) }),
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

  export: {
    crosswalksXlsx: async () => {
      const token = tokenStorage.get()
      const res = await fetch(`${BASE}/export/crosswalks.xlsx`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      if (!res.ok) {
        const text = await res.text().catch(() => '')
        throw new Error(`${res.status} ${res.statusText}${text ? ` — ${text.slice(0, 300)}` : ''}`)
      }
      return res.blob()
    },
    trafficLightsXlsx: async () => {
      const token = tokenStorage.get()
      const res = await fetch(`${BASE}/export/traffic-lights.xlsx`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      if (!res.ok) {
        const text = await res.text().catch(() => '')
        throw new Error(`${res.status} ${res.statusText}${text ? ` — ${text.slice(0, 300)}` : ''}`)
      }
      return res.blob()
    },
    downloadBlob: (blob: Blob, filename: string) => {
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = filename
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      URL.revokeObjectURL(url)
    },
  },

  assistant: {
    chat: (query: string, sessionId: string, roadId?: string | null, topK = 5) =>
      http<AssistantChatResponse>('/assistant/chat', {
        method: 'POST',
        body: JSON.stringify({
          query,
          session_id: sessionId,
          road_id: roadId || null,
          top_k: topK,
        }),
      }),
    chatStream: async (
      params: { query: string; sessionId: string; roadId?: string | null; topK?: number },
      handlers: {
        onStatus?: (text: string) => void
        onToken?: (text: string) => void
        onDone?: (res: AssistantChatResponse) => void
        onError?: (message: string) => void
      }
    ) => {
      const token = tokenStorage.get()
      const res = await fetch(`${BASE}/assistant/chat/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({
          query: params.query,
          session_id: params.sessionId,
          road_id: params.roadId || null,
          top_k: params.topK ?? 5,
        }),
      })

      if (res.status === 401) {
        tokenStorage.clear()
        window.dispatchEvent(new Event('auth:unauthorized'))
      }

      if (!res.ok || !res.body) {
        const text = await res.text().catch(() => '')
        throw new Error(`${res.status} ${res.statusText}${text ? ` — ${text.slice(0, 300)}` : ''}`)
      }

      const reader = res.body.getReader()
      const decoder = new TextDecoder('utf-8')
      let buffer = ''

      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })

        const blocks = buffer.split('\n\n')
        buffer = blocks.pop() ?? ''

        for (const block of blocks) {
          let eventName = 'message'
          let dataLine = ''
          for (const line of block.split('\n')) {
            if (line.startsWith('event:')) eventName = line.slice(6).trim()
            else if (line.startsWith('data:')) dataLine += line.slice(5).trim()
          }
          if (!dataLine) continue
          const parsed = JSON.parse(dataLine)
          if (eventName === 'status') handlers.onStatus?.(parsed.text)
          else if (eventName === 'token') handlers.onToken?.(parsed.text)
          else if (eventName === 'done') handlers.onDone?.(parsed as AssistantChatResponse)
          else if (eventName === 'error') handlers.onError?.(parsed.message)
        }
      }
    },
    clearSession: (sessionId: string) =>
      http<{ status: string }>(`/assistant/chat/${encodeURIComponent(sessionId)}`, {
        method: 'DELETE',
      }),
    listDocuments: () => http<IndexedDocumentInfo[]>('/assistant/documents'),
    uploadGost: (file: File, title: string, documentId?: string) => {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('title', title.trim() || file.name)
      fd.append('document_id', documentId?.trim() || `gost-${Date.now()}`)
      fd.append('source_type', 'gost')
      return http<{ status: string; document_id: string; title: string; chunks_count: number }>(
        '/assistant/ingest/pdf',
        { method: 'POST', body: fd }
      )
    },
    deleteDocument: (documentId: string) =>
      http<{ status: string }>(`/assistant/documents/${encodeURIComponent(documentId)}`, {
        method: 'DELETE',
      }),
  },
}
