import { useState } from 'react'
import { api } from '../api/client'
import {
  CROSSING_LEVEL_LABELS,
  SAFETY_ISLAND_LABELS,
  T7_BEACON_LABELS,
  TRAFFIC_INTENSITY_LABELS,
  type CrossingLevel,
  type CrosswalkKind,
  type RoadType,
  type SafetyIslandType,
  type T7BeaconType,
  type TrafficIntensity,
} from '../api/types'
import { useAppStore } from '../store'
import { useAsyncAction } from '../hooks/useAsyncAction'
import TrafficLightFields, {
  defaultTrafficLightValues,
  type TrafficLightFormValues,
} from './TrafficLightFields'

const ROAD_TYPES: { value: RoadType; label: string }[] = [
  { value: 'local', label: 'Местная' },
  { value: 'arterial', label: 'Магистральная' },
  { value: 'highway', label: 'Трасса' },
  { value: 'service', label: 'Служебная' },
]

export default function CreatePanel() {
  const pending = useAppStore((s) => s.pending)
  const setPending = useAppStore((s) => s.setPending)
  const roads = useAppStore((s) => s.roads)
  const reload = useAppStore((s) => s.reload)
  const select = useAppStore((s) => s.select)

  const [cwTab, setCwTab] = useState<'main' | 'regulation' | 'safety'>('main')

  // Дорога
  const [name, setName] = useState('')
  const [roadType, setRoadType] = useState<RoadType>('local')

  // Переход (13 критериев)
  const [crossingLevel, setCrossingLevel] = useState<CrossingLevel>('at_grade')
  const [cwKind, setCwKind] = useState<CrosswalkKind>('unregulated')
  const [hasCallButton, setHasCallButton] = useState(false)
  const [hasSeparatePhase, setHasSeparatePhase] = useState(false)
  const [hasCountdownTimer, setHasCountdownTimer] = useState(false)
  const [cwSoundSignal, setCwSoundSignal] = useState(false)
  const [lanesCount, setLanesCount] = useState('2')
  const [widthM, setWidthM] = useState('4')
  const [lengthM, setLengthM] = useState('7.5')
  const [safetyIsland, setSafetyIsland] = useState<SafetyIslandType>('none')
  const [t7Beacon, setT7Beacon] = useState<T7BeaconType>('none')
  const [hasSpeedBump, setHasSpeedBump] = useState(false)
  const [hasGuardrails, setHasGuardrails] = useState(false)
  const [hasMarkings, setHasMarkings] = useState(true)
  const [hasLighting, setHasLighting] = useState(true)
  const [lightingWorking, setLightingWorking] = useState(true)
  const [hasProjectionLighting, setHasProjectionLighting] = useState(false)
  const [nearSchool, setNearSchool] = useState(false)
  const [trafficIntensity, setTrafficIntensity] =
    useState<TrafficIntensity>('medium')

  // Светофор (23 критерия)
  const [tlValues, setTlValues] = useState<TrafficLightFormValues>(
    defaultTrafficLightValues
  )

  // Общие поля (для дороги и перехода)
  const [roadId, setRoadId] = useState<string>('')
  const [notes, setNotes] = useState('')

  const create = useAsyncAction()

  if (!pending) return null

  const onCancel = () => {
    setPending(null)
  }

  const parsedLanes = lanesCount ? Number(lanesCount) : null
  const gostWarnings: string[] = []
  if (pending.kind === 'crosswalk') {
    if (
      crossingLevel === 'at_grade' &&
      cwKind === 'unregulated' &&
      parsedLanes !== null &&
      parsedLanes >= 4 &&
      safetyIsland === 'none'
    ) {
      gostWarnings.push(
        'ГОСТ: нерегулируемый переход ≥ 4 полос без островка безопасности.'
      )
    }
    if (nearSchool && cwKind === 'unregulated' && t7Beacon === 'none') {
      gostWarnings.push('ГОСТ (у школ/ДОУ): рекомендуется светофор Т.7.')
    }
    if (nearSchool && !hasSpeedBump && crossingLevel === 'at_grade') {
      gostWarnings.push(
        'Рекомендация (у школ/ДОУ): рассмотрите установку ИДН.'
      )
    }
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
          crossing_level: crossingLevel,
          kind: cwKind,
          has_call_button: cwKind === 'regulated' ? hasCallButton : false,
          has_separate_pedestrian_phase:
            cwKind === 'regulated' ? hasSeparatePhase : false,
          has_countdown_timer:
            cwKind === 'regulated' ? hasCountdownTimer : false,
          has_sound_signal:
            cwKind === 'regulated' ? cwSoundSignal : false,
          lanes_count: parsedLanes,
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
        setPending(null)
        await reload()
        select({ kind: 'crosswalk', id: created.id })
      } else if (pending.kind === 'traffic_light') {
        const created = await api.trafficLights.create({
          ...tlValues,
          geometry: pending.geometry,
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
        {pending.kind === 'traffic_light' && 'Новый светофорный объект'}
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
            <select
              value={roadType}
              onChange={(e) => setRoadType(e.target.value as RoadType)}
            >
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
          <div
            style={{ display: 'flex', gap: '4px', marginBottom: '10px' }}
          >
            <button
              type="button"
              className={cwTab === 'main' ? 'primary' : ''}
              style={{ flex: 1, padding: '6px 4px', fontSize: '12px' }}
              onClick={() => setCwTab('main')}
            >
              1. Основное
            </button>
            <button
              type="button"
              className={cwTab === 'regulation' ? 'primary' : ''}
              style={{ flex: 1, padding: '6px 4px', fontSize: '12px' }}
              onClick={() => setCwTab('regulation')}
            >
              2. Регулир.
            </button>
            <button
              type="button"
              className={cwTab === 'safety' ? 'primary' : ''}
              style={{ flex: 1, padding: '6px 4px', fontSize: '12px' }}
              onClick={() => setCwTab('safety')}
            >
              3. Безопасн.
            </button>
          </div>

          {cwTab === 'main' && (
            <>
              <label>
                Привязка к дороге
                <select
                  value={roadId}
                  onChange={(e) => setRoadId(e.target.value)}
                >
                  <option value="">Автоматически (ближайшая)</option>
                  {roads.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.name}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                1. Вид перехода
                <select
                  value={crossingLevel}
                  onChange={(e) =>
                    setCrossingLevel(e.target.value as CrossingLevel)
                  }
                >
                  {Object.entries(CROSSING_LEVEL_LABELS).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                4. Пересекаемых полос
                <input
                  type="number"
                  min={1}
                  max={16}
                  value={lanesCount}
                  onChange={(e) => setLanesCount(e.target.value)}
                />
              </label>

              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: '1fr 1fr',
                  gap: '8px',
                }}
              >
                <label>
                  5а. Ширина (м)
                  <input
                    type="number"
                    step="0.1"
                    value={widthM}
                    onChange={(e) => setWidthM(e.target.value)}
                  />
                </label>
                <label>
                  5б. Длина (м)
                  <input
                    type="number"
                    step="0.1"
                    value={lengthM}
                    onChange={(e) => setLengthM(e.target.value)}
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
                >
                  {Object.entries(TRAFFIC_INTENSITY_LABELS).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
            </>
          )}

          {cwTab === 'regulation' && (
            <>
              <label>
                2. Тип регулирования
                <select
                  value={cwKind}
                  onChange={(e) => setCwKind(e.target.value as CrosswalkKind)}
                >
                  <option value="unregulated">Нерегулируемый</option>
                  <option value="regulated">Регулируемый</option>
                </select>
              </label>

              {cwKind === 'regulated' && (
                <>
                  <label className="check">
                    <input
                      type="checkbox"
                      checked={hasCallButton}
                      onChange={(e) => setHasCallButton(e.target.checked)}
                    />
                    Кнопка вызова (ТВП)
                  </label>
                  <label className="check">
                    <input
                      type="checkbox"
                      checked={hasSeparatePhase}
                      onChange={(e) => setHasSeparatePhase(e.target.checked)}
                    />
                    Отдельная пешеходная фаза
                  </label>
                  <label className="check">
                    <input
                      type="checkbox"
                      checked={hasCountdownTimer}
                      onChange={(e) => setHasCountdownTimer(e.target.checked)}
                    />
                    Таймер обратного отсчёта
                  </label>
                  <label className="check">
                    <input
                      type="checkbox"
                      checked={cwSoundSignal}
                      onChange={(e) => setCwSoundSignal(e.target.checked)}
                    />
                    Звуковой сигнал
                  </label>
                </>
              )}

              <label>
                7. Светофор Т.7 (жёлтый мигающий)
                <select
                  value={t7Beacon}
                  onChange={(e) =>
                    setT7Beacon(e.target.value as T7BeaconType)
                  }
                >
                  {Object.entries(T7_BEACON_LABELS).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
            </>
          )}

          {cwTab === 'safety' && (
            <>
              <label>
                6. Островок безопасности
                <select
                  value={safetyIsland}
                  onChange={(e) =>
                    setSafetyIsland(e.target.value as SafetyIslandType)
                  }
                >
                  {Object.entries(SAFETY_ISLAND_LABELS).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>

              <label className="check">
                <input
                  type="checkbox"
                  checked={hasSpeedBump}
                  onChange={(e) => setHasSpeedBump(e.target.checked)}
                />
                Искусственная неровность (ИДН)
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={hasGuardrails}
                  onChange={(e) => setHasGuardrails(e.target.checked)}
                />
                Пешеходные ограждения (50 м)
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={hasMarkings}
                  onChange={(e) => setHasMarkings(e.target.checked)}
                />
                Дорожная разметка («зебра»)
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={hasLighting}
                  onChange={(e) => setHasLighting(e.target.checked)}
                />
                Стационарное освещение
              </label>
              {hasLighting && (
                <label className="check" style={{ paddingLeft: '22px' }}>
                  <input
                    type="checkbox"
                    checked={lightingWorking}
                    onChange={(e) => setLightingWorking(e.target.checked)}
                  />
                  Освещение исправно
                </label>
              )}
              <label className="check">
                <input
                  type="checkbox"
                  checked={hasProjectionLighting}
                  onChange={(e) =>
                    setHasProjectionLighting(e.target.checked)
                  }
                />
                Проекционное освещение
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={nearSchool}
                  onChange={(e) => setNearSchool(e.target.checked)}
                />
                Вблизи школы / ДОУ
              </label>
            </>
          )}

          {gostWarnings.length > 0 && (
            <div
              style={{
                padding: '8px',
                borderRadius: '6px',
                background: '#fffbeb',
                border: '1px solid #fde68a',
                color: '#92400e',
                fontSize: '12px',
                marginTop: '8px',
              }}
            >
              {gostWarnings.map((w, i) => (
                <div key={i}>⚠️ {w}</div>
              ))}
            </div>
          )}
        </>
      )}

      {pending.kind === 'traffic_light' && (
        <TrafficLightFields
          values={tlValues}
          onChange={setTlValues}
          roads={roads}
          disabled={create.busy}
        />
      )}

      {pending.kind !== 'traffic_light' && (
        <label>
          Примечания
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            rows={3}
          />
        </label>
      )}

      {create.error && <div className="error">{create.error}</div>}

      <div className="actions">
        <button className="primary" type="submit" disabled={create.busy}>
          {create.busy ? 'Создание…' : 'Создать'}
        </button>
        <button type="button" onClick={onCancel} disabled={create.busy}>
          Отмена
        </button>
      </div>
    </form>
  )
}