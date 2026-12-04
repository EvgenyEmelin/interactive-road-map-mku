import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api/client'
import {
  CROSSING_LEVEL_LABELS,
  SAFETY_ISLAND_LABELS,
  T7_BEACON_LABELS,
  TRAFFIC_INTENSITY_LABELS,
  type CrossingLevel,
  type Crosswalk,
  type CrosswalkKind,
  type Road,
  type RoadDocument,
  type RoadType,
  type SafetyIslandType,
  type T7BeaconType,
  type TrafficIntensity,
  type TrafficLight,
  type TrafficLightKind,
} from '../api/types'
import { useAppStore } from '../store'
import { useAsyncAction } from '../hooks/useAsyncAction'
import CreatePanel from './CreatePanel'
import TrafficLightFields, { type TrafficLightFormValues } from './TrafficLightFields'
import { CrosswalkViewOnly, RoadViewOnly, TrafficLightViewOnly } from './ViewOnlyCards'

const ROAD_TYPES: { value: RoadType; label: string }[] = [
  { value: 'local', label: 'Местная' },
  { value: 'arterial', label: 'Магистральная' },
  { value: 'highway', label: 'Трасса' },
  { value: 'service', label: 'Служебная' },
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
  const select = useAppStore((s) => s.select)
  const roads = useAppStore((s) => s.roads)
  const crosswalks = useAppStore((s) => s.crosswalks)
  const trafficLights = useAppStore((s) => s.trafficLights)
  const canEdit = useAppStore((s) => s.canEdit)

  useEffect(() => {
    if (canEdit || !selection) return
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') select(null)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [canEdit, selection, select])

  if (pending && canEdit) return <CreatePanel />

  if (!canEdit) {
    if (!selection) return null
    const road = selection.kind === 'road' ? roads.find((r) => r.id === selection.id) : null
    const cw = selection.kind === 'crosswalk' ? crosswalks.find((c) => c.id === selection.id) : null
    const tl =
      selection.kind === 'traffic_light'
        ? trafficLights.find((t) => t.id === selection.id)
        : null

    if (!road && !cw && !tl) return null

    return (
      <div className="viewer-modal-backdrop" onClick={() => select(null)}>
        <div className="viewer-modal-card" onClick={(e) => e.stopPropagation()}>
          <button
            type="button"
            className="viewer-modal-close"
            title="Закрыть"
            onClick={() => select(null)}
          >
            ✕
          </button>
          {road && <RoadViewOnly road={road} />}
          {cw && <CrosswalkViewOnly crosswalk={cw} />}
          {tl && <TrafficLightViewOnly light={tl} />}
        </div>
      </div>
    )
  }

  if (!selection) {
    return (
      <div className="panel hint">
        <h2>Ничего не выбрано</h2>
        <p>Кликните по объекту на карте, чтобы открыть карточку, или нарисуйте новый.</p>
        <ul className="legend">
          <li>
            <span className="dot road" /> Дорога
          </li>
          <li>
            <span className="dot cw-reg" /> Регулируемый переход
          </li>
          <li>
            <span className="dot cw-unreg" /> Нерегулируемый переход
          </li>
          <li>
            <span className="dot light" /> Светофор
          </li>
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
      await api.documents.upload(road.id, file, {
        title: title || file.name,
        docType,
      })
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
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          disabled={!canEdit}
        />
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
              <a
                href={api.documents.downloadUrl(d.id)}
                target="_blank"
                rel="noreferrer"
              >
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
        {docs.length === 0 && !docsError && (
          <li className="empty">Документов пока нет</li>
        )}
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
          <button
            className="primary"
            onClick={onUpload}
            disabled={upload.busy || !file}
          >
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

  const [tab, setTab] = useState<'main' | 'regulation' | 'safety'>('main')

  const [crossingLevel, setCrossingLevel] = useState<CrossingLevel>(
    crosswalk.crossing_level
  )
  const [kind, setKind] = useState<CrosswalkKind>(crosswalk.kind)

  const [hasCallButton, setHasCallButton] = useState(crosswalk.has_call_button)
  const [hasSeparatePhase, setHasSeparatePhase] = useState(
    crosswalk.has_separate_pedestrian_phase
  )
  const [hasCountdownTimer, setHasCountdownTimer] = useState(
    crosswalk.has_countdown_timer
  )
  const [hasSoundSignal, setHasSoundSignal] = useState(crosswalk.has_sound_signal)

  const [lanesCount, setLanesCount] = useState(
    crosswalk.lanes_count != null ? String(crosswalk.lanes_count) : ''
  )
  const [widthM, setWidthM] = useState(
    crosswalk.width_m != null ? String(crosswalk.width_m) : ''
  )
  const [lengthM, setLengthM] = useState(
    crosswalk.length_m != null ? String(crosswalk.length_m) : ''
  )

  const [safetyIsland, setSafetyIsland] = useState<SafetyIslandType>(
    crosswalk.safety_island
  )
  const [t7Beacon, setT7Beacon] = useState<T7BeaconType>(crosswalk.t7_beacon)
  const [hasSpeedBump, setHasSpeedBump] = useState(crosswalk.has_speed_bump)
  const [hasGuardrails, setHasGuardrails] = useState(crosswalk.has_guardrails)
  const [hasLighting, setHasLighting] = useState(crosswalk.has_lighting)
  const [lightingWorking, setLightingWorking] = useState(
    crosswalk.lighting_working
  )
  const [hasProjectionLighting, setHasProjectionLighting] = useState(
    crosswalk.has_projection_lighting
  )
  const [nearSchool, setNearSchool] = useState(crosswalk.near_school)
  const [trafficIntensity, setTrafficIntensity] = useState(
    crosswalk.traffic_intensity
  )
  const [hasMarkings, setHasMarkings] = useState(crosswalk.has_markings)
  const [notes, setNotes] = useState(crosswalk.notes ?? '')
  const [roadId, setRoadId] = useState(crosswalk.road_id ?? '')

  const save = useAsyncAction()
  const remove = useAsyncAction()

  return (
    <div className="panel">
      <h2>Пешеходный переход</h2>

      <div style={{ display: 'flex', gap: '4px', marginBottom: '10px' }}>
        <button
          type="button"
          className={tab === 'main' ? 'primary' : ''}
          style={{ flex: 1, padding: '6px 4px', fontSize: '12px' }}
          onClick={() => setTab('main')}
        >
          1. Основное
        </button>
        <button
          type="button"
          className={tab === 'regulation' ? 'primary' : ''}
          style={{ flex: 1, padding: '6px 4px', fontSize: '12px' }}
          onClick={() => setTab('regulation')}
        >
          2. Регулир.
        </button>
        <button
          type="button"
          className={tab === 'safety' ? 'primary' : ''}
          style={{ flex: 1, padding: '6px 4px', fontSize: '12px' }}
          onClick={() => setTab('safety')}
        >
          3. Безопасн.
        </button>
      </div>

      {tab === 'main' && (
        <>
          <label>
            1. Вид перехода
            <select
              value={crossingLevel}
              onChange={(e) => setCrossingLevel(e.target.value as CrossingLevel)}
              disabled={!canEdit}
            >
              {Object.entries(CROSSING_LEVEL_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>

          <label>
            4. Пересекаемых полос
            <input
              type="number"
              value={lanesCount}
              onChange={(e) => setLanesCount(e.target.value)}
              disabled={!canEdit}
            />
          </label>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
            <label>
              5а. Ширина (м)
              <input
                type="number"
                step="0.1"
                value={widthM}
                onChange={(e) => setWidthM(e.target.value)}
                disabled={!canEdit}
              />
            </label>
            <label>
              5б. Длина (м)
              <input
                type="number"
                step="0.1"
                value={lengthM}
                onChange={(e) => setLengthM(e.target.value)}
                disabled={!canEdit}
              />
            </label>
          </div>

          <label>
            13. Интенсивность движения
            <select
              value={trafficIntensity}
              onChange={(e) =>
                setTrafficIntensity(e.target.value as TrafficIntensity)
              }
              disabled={!canEdit}
            >
              {Object.entries(TRAFFIC_INTENSITY_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>

          <label>
            Привязать к дороге
            <select
              value={roadId}
              onChange={(e) => setRoadId(e.target.value)}
              disabled={!canEdit}
            >
              <option value="">— не привязан —</option>
              {roads.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
        </>
      )}

      {tab === 'regulation' && (
        <>
          <label>
            2. Тип регулирования
            <select
              value={kind}
              onChange={(e) => setKind(e.target.value as CrosswalkKind)}
              disabled={!canEdit}
            >
              <option value="regulated">Регулируемый</option>
              <option value="unregulated">Нерегулируемый</option>
            </select>
          </label>

          {kind === 'regulated' && (
            <>
              <label className="check">
                <input
                  type="checkbox"
                  checked={hasCallButton}
                  onChange={(e) => setHasCallButton(e.target.checked)}
                  disabled={!canEdit}
                />
                Кнопка вызова (ТВП)
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={hasSeparatePhase}
                  onChange={(e) => setHasSeparatePhase(e.target.checked)}
                  disabled={!canEdit}
                />
                Отдельная пешеходная фаза
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={hasCountdownTimer}
                  onChange={(e) => setHasCountdownTimer(e.target.checked)}
                  disabled={!canEdit}
                />
                Таймер обратного отсчёта
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={hasSoundSignal}
                  onChange={(e) => setHasSoundSignal(e.target.checked)}
                  disabled={!canEdit}
                />
                Звуковой сигнал
              </label>
            </>
          )}

          <label>
            7. Светофор Т.7 (жёлтый мигающий)
            <select
              value={t7Beacon}
              onChange={(e) => setT7Beacon(e.target.value as T7BeaconType)}
              disabled={!canEdit}
            >
              {Object.entries(T7_BEACON_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>
        </>
      )}

      {tab === 'safety' && (
        <>
          <label>
            6. Островок безопасности
            <select
              value={safetyIsland}
              onChange={(e) =>
                setSafetyIsland(e.target.value as SafetyIslandType)
              }
              disabled={!canEdit}
            >
              {Object.entries(SAFETY_ISLAND_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>

          <label className="check">
            <input
              type="checkbox"
              checked={hasSpeedBump}
              onChange={(e) => setHasSpeedBump(e.target.checked)}
              disabled={!canEdit}
            />
            Искусственная неровность (ИДН)
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={hasGuardrails}
              onChange={(e) => setHasGuardrails(e.target.checked)}
              disabled={!canEdit}
            />
            Пешеходные ограждения (50 м)
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={hasMarkings}
              onChange={(e) => setHasMarkings(e.target.checked)}
              disabled={!canEdit}
            />
            Дорожная разметка («зебра»)
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={hasLighting}
              onChange={(e) => setHasLighting(e.target.checked)}
              disabled={!canEdit}
            />
            Стационарное освещение
          </label>
          {hasLighting && (
            <label className="check" style={{ paddingLeft: '22px' }}>
              <input
                type="checkbox"
                checked={lightingWorking}
                onChange={(e) => setLightingWorking(e.target.checked)}
                disabled={!canEdit}
              />
              Освещение исправно
            </label>
          )}
          <label className="check">
            <input
              type="checkbox"
              checked={hasProjectionLighting}
              onChange={(e) => setHasProjectionLighting(e.target.checked)}
              disabled={!canEdit}
            />
            Проекционное освещение
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={nearSchool}
              onChange={(e) => setNearSchool(e.target.checked)}
              disabled={!canEdit}
            />
            Вблизи школы / ДОУ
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
        </>
      )}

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
                    road_id: roadId || null,
                    crossing_level: crossingLevel,
                    kind,
                    has_call_button: kind === 'regulated' ? hasCallButton : false,
                    has_separate_pedestrian_phase:
                      kind === 'regulated' ? hasSeparatePhase : false,
                    has_countdown_timer:
                      kind === 'regulated' ? hasCountdownTimer : false,
                    has_sound_signal:
                      kind === 'regulated' ? hasSoundSignal : false,
                    lanes_count: lanesCount ? Number(lanesCount) : null,
                    width_m: widthM ? Number(widthM) : null,
                    length_m: lengthM ? Number(lengthM) : null,
                    safety_island: safetyIsland,
                    t7_beacon: t7Beacon,
                    has_speed_bump: hasSpeedBump,
                    has_guardrails: hasGuardrails,
                    has_lighting: hasLighting,
                    lighting_working: hasLighting ? lightingWorking : false,
                    has_projection_lighting: hasProjectionLighting,
                    near_school: nearSchool,
                    traffic_intensity: trafficIntensity,
                    has_markings: hasMarkings,
                    notes: notes.trim() || null,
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

  const { id, geometry, created_at, ...initialValues } = light
  const [values, setValues] = useState<TrafficLightFormValues>(initialValues)

  const save = useAsyncAction()
  const remove = useAsyncAction()
  const [lat, lon] = [geometry.coordinates[1], geometry.coordinates[0]]

  return (
    <div className="panel">
      <h2>Светофорный объект</h2>
      <div className="meta">
        <span>
          Координаты: {lat.toFixed(6)}, {lon.toFixed(6)}
        </span>
      </div>

      <TrafficLightFields
        values={values}
        onChange={setValues}
        roads={roads}
        disabled={!canEdit}
      />

      {save.error && <div className="error">{save.error}</div>}

      {(canEdit || isAdmin) && (
        <div className="actions">
          {canEdit && (
            <button
              className="primary"
              disabled={save.busy}
              onClick={() =>
                save.run(async () => {
                  await api.trafficLights.update(id, values)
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
                  await api.trafficLights.remove(id)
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