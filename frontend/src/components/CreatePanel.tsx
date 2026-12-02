import { useState } from 'react'
import { api } from '../api/client'
import type { RoadType, TrafficLightKind } from '../api/types'
import { useAppStore } from '../store'
import { useAsyncAction } from '../hooks/useAsyncAction'

const ROAD_TYPES: { value: RoadType; label: string }[] = [
  { value: 'local', label: 'Местная' },
  { value: 'arterial', label: 'Магистральная' },
  { value: 'highway', label: 'Трасса' },
  { value: 'service', label: 'Служебная' },
]

const LIGHT_KINDS: { value: TrafficLightKind; label: string }[] = [
  { value: 'vehicle', label: 'Транспортный' },
  { value: 'pedestrian', label: 'Пешеходный' },
  { value: 'combined', label: 'Совмещённый' },
]

export default function CreatePanel() {
  const pending = useAppStore((s) => s.pending)
  const setPending = useAppStore((s) => s.setPending)
  const roads = useAppStore((s) => s.roads)
  const reload = useAppStore((s) => s.reload)
  const select = useAppStore((s) => s.select)

  // Поля для дороги
  const [name, setName] = useState('')
  const [roadType, setRoadType] = useState<RoadType>('local')

  // Поля для перехода
  const [isRegulated, setIsRegulated] = useState(false)
  const [hasMarkings, setHasMarkings] = useState(true)
  const [hasLighting, setHasLighting] = useState(false)

  // Поля для светофора
  const [lightKind, setLightKind] = useState<TrafficLightKind>('vehicle')
  const [hasSoundSignal, setHasSoundSignal] = useState(false)

  // Общие поля
  const [roadId, setRoadId] = useState<string>('')
  const [notes, setNotes] = useState('')

  const create = useAsyncAction()

  if (!pending) return null

  const onCancel = () => {
    setPending(null)
  }

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    create.run(async () => {
      if (pending.kind === 'road') {
        const created = await api.roads.create({
          name: name.trim() || 'Новая дорога',
          road_type: roadType,
          notes: notes.trim() || null,
          geometry: pending.geometry,
        })
        setPending(null)
        await reload()
        select({ kind: 'road', id: created.id })
      } else if (pending.kind === 'crosswalk') {
        const created = await api.crosswalks.create({
          road_id: roadId || null,
          geometry: pending.geometry,
          is_regulated: isRegulated,
          has_markings: hasMarkings,
          has_lighting: hasLighting,
          notes: notes.trim() || null,
        })
        setPending(null)
        await reload()
        select({ kind: 'crosswalk', id: created.id })
      } else if (pending.kind === 'traffic_light') {
        const created = await api.trafficLights.create({
          road_id: roadId || null,
          geometry: pending.geometry,
          kind: lightKind,
          has_sound_signal: hasSoundSignal,
          notes: notes.trim() || null,
        })
        setPending(null)
        await reload()
        select({ kind: 'traffic_light', id: created.id })
      }
    })
  }

  return (
    <form className="panel" onSubmit={onSubmit}>
      <h2>
        {pending.kind === 'road' && 'Новая дорога'}
        {pending.kind === 'crosswalk' && 'Новый пешеходный переход'}
        {pending.kind === 'traffic_light' && 'Новый светофор'}
      </h2>

      {pending.kind === 'road' && (
        <>
          <label>
            Название
            <input
              placeholder="Например, ул. Ленина"
              value={name}
              onChange={(e) => setName(e.target.value)}
              autoFocus
            />
          </label>
          <label>
            Тип дороги
            <select value={roadType} onChange={(e) => setRoadType(e.target.value as RoadType)}>
              {ROAD_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </label>
        </>
      )}

      {pending.kind === 'crosswalk' && (
        <>
          <label>
            Привязка к дороге
            <select value={roadId} onChange={(e) => setRoadId(e.target.value)}>
              <option value="">Автоматически (ближайшая)</option>
              {roads.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={isRegulated}
              onChange={(e) => setIsRegulated(e.target.checked)}
            />
            Регулируемый
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={hasMarkings}
              onChange={(e) => setHasMarkings(e.target.checked)}
            />
            Есть разметка
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={hasLighting}
              onChange={(e) => setHasLighting(e.target.checked)}
            />
            Есть освещение
          </label>
        </>
      )}

      {pending.kind === 'traffic_light' && (
        <>
          <label>
            Привязка к дороге
            <select value={roadId} onChange={(e) => setRoadId(e.target.value)}>
              <option value="">Автоматически (ближайшая)</option>
              {roads.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Тип светофора
            <select
              value={lightKind}
              onChange={(e) => setLightKind(e.target.value as TrafficLightKind)}
            >
              {LIGHT_KINDS.map((k) => (
                <option key={k.value} value={k.value}>
                  {k.label}
                </option>
              ))}
            </select>
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={hasSoundSignal}
              onChange={(e) => setHasSoundSignal(e.target.checked)}
            />
            Звуковой сигнал
          </label>
        </>
      )}

      <label>
        Примечания
        <textarea
          placeholder="Дополнительная информация..."
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          rows={3}
        />
      </label>

      {create.error && <div className="error">{create.error}</div>}

      <div className="actions">
        <button type="submit" className="primary" disabled={create.busy}>
          {create.busy ? 'Создание…' : 'Создать'}
        </button>
        <button type="button" onClick={onCancel} disabled={create.busy}>
          Отмена
        </button>
      </div>
    </form>
  )
}
