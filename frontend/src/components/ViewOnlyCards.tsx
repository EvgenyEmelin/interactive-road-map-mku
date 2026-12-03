import { useEffect, useState } from 'react'
import { api } from '../api/client'
import {
  CONTROL_TYPE_LABELS,
  CROSSING_LEVEL_LABELS,
  LOCATION_TYPE_LABELS,
  SAFETY_ISLAND_LABELS,
  SUPPORT_MATERIAL_LABELS,
  SUPPORT_TYPE_LABELS,
  T7_BEACON_LABELS,
  TECHNICAL_CONDITION_LABELS,
  TL_KIND_LABELS,
  TRAFFIC_INTENSITY_LABELS,
  WORK_MODE_LABELS,
  type Crosswalk,
  type Road,
  type RoadDocument,
  type RoadType,
  type TrafficLight,
} from '../api/types'
import { useAppStore } from '../store'

const ROAD_TYPE_LABELS: Record<RoadType, string> = {
  local: 'Местная',
  arterial: 'Магистральная',
  highway: 'Трасса',
  service: 'Служебная',
}

function fmtSize(bytes: number) {
  if (bytes < 1024) return String(bytes) + ' Б'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' КБ'
  return (bytes / 1024 / 1024).toFixed(1) + ' МБ'
}

function fmtLength(m: number | null) {
  if (m == null) return '—'
  return m >= 1000 ? (m / 1000).toFixed(2) + ' км' : String(Math.round(m)) + ' м'
}

function InfoRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="view-only-row">
      <span className="view-only-label">{label}</span>
      <span className="view-only-value">{value}</span>
    </div>
  )
}

/* ----------------------------- Дорога ----------------------------- */

export function RoadViewOnly({ road }: { road: Road }) {
  const [docs, setDocs] = useState<RoadDocument[]>([])
  const [docsError, setDocsError] = useState<string | null>(null)

  useEffect(() => {
    api.documents
      .listByRoad(road.id)
      .then(setDocs)
      .catch((e) => setDocsError(e instanceof Error ? e.message : String(e)))
  }, [road.id])

  return (
    <div className="panel view-only">
      <h2>{road.name || 'Дорога без названия'}</h2>

      <InfoRow
        label="Тип дороги"
        value={ROAD_TYPE_LABELS[road.road_type] || road.road_type}
      />
      <InfoRow label="Протяжённость" value={fmtLength(road.length_m)} />
      {road.notes && road.notes.trim() && (
        <InfoRow label="Примечания" value={road.notes} />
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
          </li>
        ))}
        {docs.length === 0 && !docsError && (
          <li className="empty">Документов пока нет</li>
        )}
      </ul>
    </div>
  )
}

/* ---------------------------- Переход ----------------------------- */

export function CrosswalkViewOnly({ crosswalk }: { crosswalk: Crosswalk }) {
  const roads = useAppStore((s) => s.roads)
  const road = roads.find((r) => r.id === crosswalk.road_id)
  const [lat, lon] = [
    crosswalk.geometry.coordinates[1],
    crosswalk.geometry.coordinates[0],
  ]

  const warnings: string[] = []
  if (
    crosswalk.crossing_level === 'at_grade' &&
    crosswalk.kind === 'unregulated' &&
    crosswalk.lanes_count != null &&
    crosswalk.lanes_count >= 4 &&
    crosswalk.safety_island === 'none'
  ) {
    warnings.push(
      'ГОСТ: нерегулируемый переход ≥ 4 полос без островка безопасности.'
    )
  }
  if (
    crosswalk.near_school &&
    crosswalk.kind === 'unregulated' &&
    crosswalk.t7_beacon === 'none'
  ) {
    warnings.push('ГОСТ (у школ/ДОУ): рекомендуется светофор Т.7.')
  }
  if (crosswalk.has_lighting && !crosswalk.lighting_working) {
    warnings.push('Неисправно стационарное освещение перехода.')
  }

  return (
    <div className="panel view-only">
      <h2>Пешеходный переход</h2>
      <div className="meta">
        <span>
          Координаты: {lat.toFixed(6)}, {lon.toFixed(6)}
        </span>
      </div>

      {road && <InfoRow label="Улица / дорога" value={road.name} />}
      <InfoRow
        label="Вид перехода"
        value={CROSSING_LEVEL_LABELS[crosswalk.crossing_level]}
      />
      <InfoRow
        label="Регулирование"
        value={
          crosswalk.kind === 'regulated' ? 'Регулируемый' : 'Нерегулируемый'
        }
      />
      {crosswalk.lanes_count != null && (
        <InfoRow
          label="Пересекаемых полос"
          value={String(crosswalk.lanes_count)}
        />
      )}
      {(crosswalk.width_m != null || crosswalk.length_m != null) && (
        <InfoRow
          label="Размеры (Ш × Д)"
          value={
            String(crosswalk.width_m ?? '—') +
            ' м × ' +
            String(crosswalk.length_m ?? '—') +
            ' м'
          }
        />
      )}
      <InfoRow
        label="Интенсивность движения"
        value={TRAFFIC_INTENSITY_LABELS[crosswalk.traffic_intensity]}
      />
      <InfoRow
        label="Островок безопасности"
        value={SAFETY_ISLAND_LABELS[crosswalk.safety_island]}
      />
      <InfoRow label="Светофор Т.7" value={T7_BEACON_LABELS[crosswalk.t7_beacon]} />
      <InfoRow
        label="Разметка «зебра»"
        value={crosswalk.has_markings ? 'Есть' : 'Нет'}
      />
      <InfoRow
        label="Освещение"
        value={
          !crosswalk.has_lighting
            ? 'Отсутствует'
            : crosswalk.lighting_working
              ? 'Есть (исправно)'
              : 'Есть (неисправно)'
        }
      />
      {crosswalk.has_speed_bump && (
        <InfoRow label="ИДН" value="Установлен" />
      )}
      {crosswalk.has_guardrails && (
        <InfoRow label="Пешеходные ограждения" value="Установлены" />
      )}
      {crosswalk.has_projection_lighting && (
        <InfoRow label="Проекционная подсветка" value="Есть" />
      )}
      {crosswalk.near_school && (
        <InfoRow label="Рядом со школой / ДОУ" value="Да (100–200 м)" />
      )}

      {crosswalk.kind === 'regulated' && (
        <>
          <InfoRow
            label="Кнопка вызова (ТВП)"
            value={crosswalk.has_call_button ? 'Да' : 'Нет'}
          />
          <InfoRow
            label="Отдельная пешеходная фаза"
            value={crosswalk.has_separate_pedestrian_phase ? 'Да' : 'Нет'}
          />
          <InfoRow
            label="Таймер обратного отсчёта"
            value={crosswalk.has_countdown_timer ? 'Да' : 'Нет'}
          />
          <InfoRow
            label="Звуковой сигнал"
            value={crosswalk.has_sound_signal ? 'Да' : 'Нет'}
          />
        </>
      )}

      {crosswalk.notes && (
        <InfoRow label="Примечания" value={crosswalk.notes} />
      )}

      {warnings.length > 0 && (
        <div className="error" style={{ marginTop: '8px' }}>
          {warnings.map((w, i) => (
            <div key={i}>⚠️ {w}</div>
          ))}
        </div>
      )}
    </div>
  )
}

/* ---------------------------- Светофор ---------------------------- */

export function TrafficLightViewOnly({ light }: { light: TrafficLight }) {
  const roads = useAppStore((s) => s.roads)
  const [lat, lon] = [
    light.geometry.coordinates[1],
    light.geometry.coordinates[0],
  ]

  const road1 = roads.find((r) => r.id === light.road_id)
  const road2 = roads.find((r) => r.id === light.secondary_road_id)
  const linkedRoads = [road1?.name, road2?.name].filter(Boolean).join(' — ')
  const title =
    light.intersection_name?.trim() || linkedRoads || 'Светофорный объект'

  const backupLabel =
    light.backup_power === 'ups'
      ? 'ИБП'
      : light.backup_power === 'solar'
        ? 'Солнечные панели'
        : 'Нет'

  const tvpLabel =
    light.tvp_type === 'mechanical'
      ? 'механические'
      : light.tvp_type === 'touch'
        ? 'сенсорные'
        : 'отсутствуют'

  const features: string[] = []
  if (light.has_separate_pedestrian_phase)
    features.push('Выделенная пешеходная фаза')
  if (light.has_countdown_timer) features.push('ТООВ (таймер)')
  if (light.has_yield_pedestrian_sign)
    features.push('Табличка «Уступи пешеходу»')
  if (light.has_led_contours) features.push('LED-контуры на опорах')
  if (light.has_sound_signal) features.push('УЗСП (звук)')
  if (light.has_vibro_module) features.push('Вибромодули ТВП')
  if (light.has_night_quiet_mode) features.push('Ночной тихий режим')
  if (light.near_school) features.push('Рядом со школой / ДОУ')
  if (light.has_overview_cameras) features.push('Обзорные камеры')
  if (light.has_traffic_enforcement_cameras) features.push('Комплексы ФВФ')

  const workModeText =
    WORK_MODE_LABELS[light.work_mode] +
    (light.work_mode === 'night_yellow' && light.night_yellow_hours
      ? ' (' + light.night_yellow_hours + ')'
      : '')

  const asuddText = light.asudd_connected
    ? 'Подключен' + (light.asudd_channel ? ' (' + light.asudd_channel + ')' : '')
    : 'Автономно'

  const controllerText =
    (light.controller_brand_model || '') +
    (light.controller_year ? ' (' + String(light.controller_year) + ' г.)' : '')

  const lightSourceText =
    (light.light_source === 'led' ? 'Светодиодные (LED)' : 'Ламповые') +
    ', ' +
    String(light.aperture_mm) +
    ' мм'

  const supportsText =
    SUPPORT_TYPE_LABELS[light.support_type] +
    ', ' +
    SUPPORT_MATERIAL_LABELS[light.support_material].toLowerCase()

  return (
    <div className="panel view-only">
      <h2>{title}</h2>
      <div className="meta">
        <span>
          Координаты: {lat.toFixed(6)}, {lon.toFixed(6)}
        </span>
      </div>

      <div className="view-only-tech-condition" style={{ marginBottom: '10px' }}>
        <span className="badge">
          {TECHNICAL_CONDITION_LABELS[light.technical_condition]}
        </span>
      </div>

      <h3>Общие сведения</h3>
      <InfoRow label="Назначение" value={TL_KIND_LABELS[light.kind]} />
      <InfoRow
        label="Расположение"
        value={LOCATION_TYPE_LABELS[light.location_type]}
      />
      {linkedRoads && <InfoRow label="Улицы" value={linkedRoads} />}
      {light.balance_holder && (
        <InfoRow label="Балансодержатель" value={light.balance_holder} />
      )}
      {light.maintenance_org && (
        <InfoRow label="Обслуживающая орг." value={light.maintenance_org} />
      )}
      {(light.built_year != null || light.modernized_year != null) && (
        <InfoRow
          label="Год постройки / модерн."
          value={
            String(light.built_year ?? '—') +
            ' / ' +
            String(light.modernized_year ?? '—')
          }
        />
      )}

      <h3>Режимы и управление</h3>
      {light.installed_types && (
        <InfoRow label="Типы светофоров" value={light.installed_types} />
      )}
      <InfoRow label="Режим работы" value={workModeText} />
      <InfoRow
        label="Способ управления"
        value={CONTROL_TYPE_LABELS[light.control_type]}
      />
      <InfoRow label="Интеграция с АСУДД" value={asuddText} />

      <h3>Оборудование и сети</h3>
      {light.controller_brand_model && (
        <InfoRow label="Дорожный контроллер" value={controllerText} />
      )}
      <InfoRow label="Источники света" value={lightSourceText} />
      <InfoRow label="Опоры" value={supportsText} />
      <InfoRow
        label="Кабельная сеть"
        value={
          light.cable_laying === 'underground'
            ? 'Подземная в канализации'
            : 'Воздушная СИП'
        }
      />
      {light.power_connection_point && (
        <InfoRow
          label="Точка подключения"
          value={light.power_connection_point}
        />
      )}
      {light.backup_power !== 'none' && (
        <InfoRow label="Резервное питание" value={backupLabel} />
      )}

      <h3>Пешеходы и периферия</h3>
      {light.tvp_count > 0 && (
        <InfoRow
          label="Кнопки вызова (ТВП)"
          value={String(light.tvp_count) + ' шт. (' + tvpLabel + ')'}
        />
      )}
      {light.detectors_info && (
        <InfoRow label="Детекторы транспорта" value={light.detectors_info} />
      )}
      {features.length > 0 && (
        <InfoRow label="Оснащение" value={features.join(' · ')} />
      )}
      {light.notes && <InfoRow label="Примечания" value={light.notes} />}
      {light.odd_scheme_url && (
        <div className="view-only-odd-scheme" style={{ marginTop: '10px' }}>
          <a href={light.odd_scheme_url} target="_blank" rel="noreferrer">
            📄 Открыть паспорт и схему ОДД
          </a>
        </div>
      )}
    </div>
  )
}