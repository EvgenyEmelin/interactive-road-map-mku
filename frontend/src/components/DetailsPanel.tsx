import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api/client'
import type {
  Crosswalk,
  Road,
  RoadDocument,
  RoadType,
  TrafficLight,
  TrafficLightKind,
} from '../api/types'
import { useAppStore } from '../store'
import { useAsyncAction } from '../hooks/useAsyncAction'
import CreatePanel from './CreatePanel'

const ROAD_TYPES: { value: RoadType; label: string }[] = [
  { value: 'local', label: 'Местная' },
  { value: 'arterial', label: 'Магистральная' },
  { value: 'highway', label: 'Трасса' },
  { value: 'service', label: 'Служебная' },
]

const LIGHT_KINDS: { value: TrafficLightKind; label: string }[] = [
  { value: 'pedestrian', label: 'Пешеходный' },
  { value: 'vehicle', label: 'Транспортный' },
  { value: 'combined', label: 'Совмещённый' },
]

function fmtSize(bytes: number) {
  if (bytes < 1024) return `${bytes} Б`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} КБ`
  return `${(bytes / 1024 / 1024).toFixed(1)} МБ`
}

function fmtLength(m: number | null) {
  if (m == null) return '—'
  return m >= 1000 ? `${(m / 1000).toFixed(2)} км` : `${Math.round(m)} м`
}

export default function DetailsPanel() {
  const pending = useAppStore((s) => s.pending)
  const selection = useAppStore((s) => s.selection)
  const roads = useAppStore((s) => s.roads)
  const crosswalks = useAppStore((s) => s.crosswalks)
  const trafficLights = useAppStore((s) => s.trafficLights)
  const canEdit = useAppStore((s) => s.canEdit)

  if (pending && canEdit) return <CreatePanel />

  if (!selection) {
    return (
      <div className="panel hint">
        <h2>Ничего не выбрано</h2>
        <p>
          {canEdit
            ? 'Кликните по объекту на карте, чтобы открыть карточку, или нарисуйте новый.'
            : 'Кликните по объекту на карте, чтобы просмотреть информацию.'}
        </p>
        <ul className="legend">
          <li><span className="dot road" /> Дорога</li>
          <li><span className="dot cw-reg" /> Регулируемый переход</li>
          <li><span className="dot cw-unreg" /> Нерегулируемый переход</li>
          <li><span className="dot light" /> Светофор</li>
        </ul>
      </div>
    )
  }

  if (selection.kind === 'road') {
    const road = roads.find((r) => r.id === selection.id)
    return road ? <RoadDetails key={road.id} road={road} /> : null
  }
  if (selection.kind === 'crosswalk') {
    const cw = crosswalks.find((c) => c.id === selection.id)
    return cw ? <CrosswalkDetails key={cw.id} crosswalk={cw} /> : null
  }
  const tl = trafficLights.find((t) => t.id === selection.id)
  return tl ? <TrafficLightDetails key={tl.id} light={tl} /> : null
}

/* ------------------------------ Дорога ------------------------------ */

function RoadDetails({ road }: { road: Road }) {
  const reload = useAppStore((s) => s.reload)
  const select = useAppStore((s) => s.select)
  const canEdit = useAppStore((s) => s.canEdit)
  const isAdmin = useAppStore((s) => s.isAdmin)

  const [name, setName] = useState(road.name)
  const [roadType, setRoadType] = useState<RoadType>(road.road_type)
  const [notes, setNotes] = useState(road.notes ?? '')

  const [docs, setDocs] = useState<RoadDocument[]>([])
  const [docsError, setDocsError] = useState<string | null>(null)

  const [file, setFile] = useState<File | null>(null)
  const [title, setTitle] = useState('')
  const [docType, setDocType] = useState('passport')
  const fileInputRef = useRef<HTMLInputElement>(null)

  const save = useAsyncAction()
  const upload = useAsyncAction()
  const remove = useAsyncAction()

  const loadDocs = useCallback(async () => {
    try {
      setDocsError(null)
      setDocs(await api.documents.listByRoad(road.id))
    } catch (e) {
      setDocsError(e instanceof Error ? e.message : String(e))
    }
  }, [road.id])

  useEffect(() => {
    loadDocs()
  }, [loadDocs])

  const onSave = () =>
    save.run(async () => {
      await api.roads.update(road.id, {
        name: name.trim() || 'Без названия',
        road_type: roadType,
        notes: notes.trim() || null,
      })
      await reload()
    })

  const onDelete = () =>
    remove.run(async () => {
      await api.roads.remove(road.id)
      select(null)
      await reload()
    })

  const onUpload = () =>
    upload.run(async () => {
      if (!file) throw new Error('Выберите PDF-файл')
      await api.documents.upload(road.id, file, { title: title || file.name, docType })
      setFile(null)
      setTitle('')
      if (fileInputRef.current) fileInputRef.current.value = ''
      await loadDocs()
    })

  return (
    <div className="panel">
      <h2>Дорога</h2>
      <div className="meta">
        <span>Длина: {fmtLength(road.length_m)}</span>
        <span>ID: {road.id.slice(0, 8)}…</span>
      </div>

      <label>
        Название
        <input value={name} onChange={(e) => setName(e.target.value)} disabled={!canEdit} />
      </label>
      <label>
        Тип
        <select
          value={roadType}
          onChange={(e) => setRoadType(e.target.value as RoadType)}
          disabled={!canEdit}
        >
          {ROAD_TYPES.map((t) => (
            <option key={t.value} value={t.value}>
              {t.label}
            </option>
          ))}
        </select>
      </label>
      <label>
        Примечания
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          rows={3}
          disabled={!canEdit}
        />
      </label>

      {save.error && <div className="error">{save.error}</div>}
      {(canEdit || isAdmin) && (
        <div className="actions">
          {canEdit && (
            <button className="primary" onClick={onSave} disabled={save.busy}>
              {save.busy ? 'Сохранение…' : 'Сохранить'}
            </button>
          )}
          {isAdmin && (
            <button className="danger" onClick={onDelete} disabled={remove.busy}>
              Удалить дорогу
            </button>
          )}
        </div>
      )}

      <h3>Документация ({docs.length})</h3>
      {docsError && <div className="error">{docsError}</div>}

      <ul className="doc-list">
        {docs.map((d) => (
          <li key={d.id}>
            <div className="doc-main">
              <a href={api.documents.downloadUrl(d.id)} target="_blank" rel="noreferrer">
                {d.title}
              </a>
              <div className="doc-sub">
                {d.doc_type} · {fmtSize(d.size_bytes)} · {d.filename}
              </div>
            </div>
            {isAdmin && (
              <button
                className="icon danger"
                title="Удалить документ"
                onClick={() =>
                  remove.run(async () => {
                    await api.documents.remove(d.id)
                    await loadDocs()
                  })
                }
              >
                ✕
              </button>
            )}
          </li>
        ))}
        {docs.length === 0 && !docsError && <li className="empty">Документов пока нет</li>}
      </ul>

      {canEdit && (
        <div className="upload">
          <input
            ref={fileInputRef}
            type="file"
            accept="application/pdf"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
          <input
            placeholder="Название документа"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <select value={docType} onChange={(e) => setDocType(e.target.value)}>
            <option value="passport">Паспорт дороги</option>
            <option value="project">Проект</option>
            <option value="survey">Обследование</option>
            <option value="order">Распоряжение</option>
            <option value="other">Другое</option>
          </select>
          {upload.error && <div className="error">{upload.error}</div>}
          <button className="primary" onClick={onUpload} disabled={upload.busy || !file}>
            {upload.busy ? 'Загрузка…' : 'Загрузить PDF'}
          </button>
        </div>
      )}
    </div>
  )
}

/* ----------------------------- Переход ------------------------------ */

function CrosswalkDetails({ crosswalk }: { crosswalk: Crosswalk }) {
  const reload = useAppStore((s) => s.reload)
  const select = useAppStore((s) => s.select)
  const roads = useAppStore((s) => s.roads)
  const canEdit = useAppStore((s) => s.canEdit)
  const isAdmin = useAppStore((s) => s.isAdmin)

  const [isRegulated, setIsRegulated] = useState(crosswalk.is_regulated)
  const [hasMarkings, setHasMarkings] = useState(crosswalk.has_markings)
  const [hasLighting, setHasLighting] = useState(crosswalk.has_lighting)
  const [notes, setNotes] = useState(crosswalk.notes ?? '')
  const [roadId, setRoadId] = useState(crosswalk.road_id ?? '')

  const save = useAsyncAction()
  const remove = useAsyncAction()

  return (
    <div className="panel">
      <h2>Пешеходный переход</h2>

      <label className="check">
        <input
          type="checkbox"
          checked={isRegulated}
          onChange={(e) => setIsRegulated(e.target.checked)}
          disabled={!canEdit}
        />
        Регулируемый
      </label>
      <label className="check">
        <input
          type="checkbox"
          checked={hasMarkings}
          onChange={(e) => setHasMarkings(e.target.checked)}
          disabled={!canEdit}
        />
        Есть разметка
      </label>
      <label className="check">
        <input
          type="checkbox"
          checked={hasLighting}
          onChange={(e) => setHasLighting(e.target.checked)}
          disabled={!canEdit}
        />
        Есть освещение
      </label>

      <label>
        Привязать к дороге
        <select value={roadId} onChange={(e) => setRoadId(e.target.value)} disabled={!canEdit}>
          <option value="">— не привязан —</option>
          {roads.map((r) => (
            <option key={r.id} value={r.id}>
              {r.name}
            </option>
          ))}
        </select>
      </label>

      <label>
        Примечания
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          rows={3}
          disabled={!canEdit}
        />
      </label>

      {save.error && <div className="error">{save.error}</div>}
      {(canEdit || isAdmin) && (
        <div className="actions">
          {canEdit && (
            <button
              className="primary"
              disabled={save.busy}
              onClick={() =>
                save.run(async () => {
                  await api.crosswalks.update(crosswalk.id, {
                    is_regulated: isRegulated,
                    has_markings: hasMarkings,
                    has_lighting: hasLighting,
                    notes: notes.trim() || null,
                    road_id: roadId || null,
                  })
                  await reload()
                })
              }
            >
              Сохранить
            </button>
          )}
          {isAdmin && (
            <button
              className="danger"
              disabled={remove.busy}
              onClick={() =>
                remove.run(async () => {
                  await api.crosswalks.remove(crosswalk.id)
                  select(null)
                  await reload()
                })
              }
            >
              Удалить
            </button>
          )}
        </div>
      )}
    </div>
  )
}

/* ----------------------------- Светофор ----------------------------- */

function TrafficLightDetails({ light }: { light: TrafficLight }) {
  const reload = useAppStore((s) => s.reload)
  const select = useAppStore((s) => s.select)
  const roads = useAppStore((s) => s.roads)
  const canEdit = useAppStore((s) => s.canEdit)
  const isAdmin = useAppStore((s) => s.isAdmin)

  const [kind, setKind] = useState<TrafficLightKind>(light.kind)
  const [sound, setSound] = useState(light.has_sound_signal)
  const [notes, setNotes] = useState(light.notes ?? '')
  const [roadId, setRoadId] = useState(light.road_id ?? '')

  const save = useAsyncAction()
  const remove = useAsyncAction()

  return (
    <div className="panel">
      <h2>Светофорный объект</h2>

      <label>
        Тип
        <select
          value={kind}
          onChange={(e) => setKind(e.target.value as TrafficLightKind)}
          disabled={!canEdit}
        >
          {LIGHT_KINDS.map((k) => (
            <option key={k.value} value={k.value}>
              {k.label}
            </option>
          ))}
        </select>
      </label>
      <label className="check">
        <input
          type="checkbox"
          checked={sound}
          onChange={(e) => setSound(e.target.checked)}
          disabled={!canEdit}
        />
        Звуковой сигнал
      </label>

      <label>
        Привязать к дороге
        <select value={roadId} onChange={(e) => setRoadId(e.target.value)} disabled={!canEdit}>
          <option value="">— не привязан —</option>
          {roads.map((r) => (
            <option key={r.id} value={r.id}>
              {r.name}
            </option>
          ))}
        </select>
      </label>

      <label>
        Примечания
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          rows={3}
          disabled={!canEdit}
        />
      </label>

      {save.error && <div className="error">{save.error}</div>}
      {(canEdit || isAdmin) && (
        <div className="actions">
          {canEdit && (
            <button
              className="primary"
              disabled={save.busy}
              onClick={() =>
                save.run(async () => {
                  await api.trafficLights.update(light.id, {
                    kind,
                    has_sound_signal: sound,
                    notes: notes.trim() || null,
                    road_id: roadId || null,
                  })
                  await reload()
                })
              }
            >
              Сохранить
            </button>
          )}
          {isAdmin && (
            <button
              className="danger"
              disabled={remove.busy}
              onClick={() =>
                remove.run(async () => {
                  await api.trafficLights.remove(light.id)
                  select(null)
                  await reload()
                })
              }
            >
              Удалить
            </button>
          )}
        </div>
      )}
    </div>
  )
}