import { useState } from 'react'
import {
  CONTROL_TYPE_LABELS,
  LOCATION_TYPE_LABELS,
  SUPPORT_MATERIAL_LABELS,
  SUPPORT_TYPE_LABELS,
  TECHNICAL_CONDITION_LABELS,
  TL_KIND_LABELS,
  WORK_MODE_LABELS,
  type BackupPower,
  type CableCondition,
  type CableLaying,
  type ControlType,
  type ControllerMount,
  type LightSource,
  type LocationType,
  type Road,
  type SupportMaterial,
  type SupportType,
  type TechnicalCondition,
  type TrafficLightCreate,
  type TrafficLightKind,
  type TvpType,
  type WorkMode,
} from '../api/types'

// TODO: этих констант нет в ../api/types — лучше перенести туда.
// Ключи угаданы по defaultTrafficLightValues: сверьте с реальными enum.
const BACKUP_POWER_LABELS: Record<string, string> = {
  none: 'Нет',
  battery: 'Аккумуляторы',
  diesel: 'ДГУ',
  ups: 'ИБП',
}
const CABLE_CONDITION_LABELS: Record<string, string> = {
  good: 'Хорошее',
  satisfactory: 'Удовлетворительное',
  bad: 'Неудовлетворительное',
}
const CABLE_LAYING_LABELS: Record<string, string> = {
  underground: 'Подземная',
  air: 'Воздушная',
  tray: 'В лотках',
}
const CONTROLLER_MOUNT_LABELS: Record<string, string> = {
  cabinet: 'Шкаф',
  pole: 'На опоре',
  rack: 'Стойка',
}
const LIGHT_SOURCE_LABELS: Record<string, string> = {
  led: 'Светодиодные',
  incandescent: 'Лампы накаливания',
  halogen: 'Галогенные',
}
const TVP_TYPE_LABELS: Record<string, string> = {
  none: 'Нет',
  mechanical: 'Механические',
  electronic: 'Электронные',
  combined: 'Комбинированные',
}

export type TrafficLightFormValues = Omit<TrafficLightCreate, 'geometry'>

export function defaultTrafficLightValues(): TrafficLightFormValues {
  return {
    road_id: null,
    secondary_road_id: null,
    intersection_name: '',
    location_type: 'cross_x',
    balance_holder: '',
    maintenance_org: '',
    kind: 'combined',
    installed_types: 'Т.1, П.1',
    work_mode: 'continuous',
    night_yellow_hours: '',
    control_type: 'local_fixed',
    has_separate_pedestrian_phase: false,
    controller_brand_model: '',
    controller_year: null,
    controller_serial: '',
    controller_mount: 'cabinet',
    light_source: 'led',
    aperture_mm: 200,
    support_type: 'straight',
    support_material: 'galvanized',
    has_countdown_timer: false,
    has_yield_pedestrian_sign: false,
    has_led_contours: false,
    cable_laying: 'underground',
    cable_condition: 'good',
    power_connection_point: '',
    meter_number: '',
    backup_power: 'none',
    near_school: false,
    has_sound_signal: false,
    has_vibro_module: false,
    has_night_quiet_mode: false,
    tvp_count: 0,
    tvp_type: 'none',
    tvp_accessible_height: true,
    tvp_indicator_working: true,
    asudd_connected: false,
    asudd_channel: '',
    detectors_info: '',
    has_overview_cameras: false,
    has_traffic_enforcement_cameras: false,
    built_year: null,
    modernized_year: null,
    technical_condition: 'ok',
    odd_scheme_url: '',
    notes: '',
  }
}

interface Props {
  values: TrafficLightFormValues
  onChange: (next: TrafficLightFormValues) => void
  roads: Road[]
  disabled?: boolean
}

export default function TrafficLightFields({
  values,
  onChange,
  roads,
  disabled,
}: Props) {
  const [tab, setTab] = useState<'general' | 'modes' | 'hardware' | 'peds'>(
    'general'
  )

  const patch = <K extends keyof TrafficLightFormValues>(
    key: K,
    val: TrafficLightFormValues[K]
  ) => {
    onChange({ ...values, [key]: val })
  }

  return (
    <>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(4, 1fr)',
          gap: '4px',
          marginBottom: '8px',
        }}
      >
        <button
          type="button"
          className={tab === 'general' ? 'primary' : ''}
          style={tabBtn}
          onClick={() => setTab('general')}
        >
          1. Общее
        </button>
        <button
          type="button"
          className={tab === 'modes' ? 'primary' : ''}
          style={tabBtn}
          onClick={() => setTab('modes')}
        >
          2. Режимы
        </button>
        <button
          type="button"
          className={tab === 'hardware' ? 'primary' : ''}
          style={tabBtn}
          onClick={() => setTab('hardware')}
        >
          3. Оборуд.
        </button>
        <button
          type="button"
          className={tab === 'peds' ? 'primary' : ''}
          style={tabBtn}
          onClick={() => setTab('peds')}
        >
          4. Пешех.
        </button>
      </div>

      {tab === 'general' && (
        <>
          <label>
            1. Наименование улиц / перекрёстка / км дороги
            <input
              placeholder="ул. Ленина — ул. Гагарина"
              value={values.intersection_name ?? ''}
              onChange={(e) => patch('intersection_name', e.target.value)}
              disabled={disabled}
            />
          </label>

          <label>
            Привязка к дороге
            <select
              value={values.road_id ?? ''}
              onChange={(e) => patch('road_id', e.target.value || null)}
              disabled={disabled}
            >
              <option value="">Автоматически (ближайшая)</option>
              {roads.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>

          {values.location_type === 'cross_x' && (
          <label>
            Вторая пересекаемая дорога (для перекрёстка)
            <select
              value={values.secondary_road_id ?? ''}
              onChange={(e) => patch('secondary_road_id', e.target.value || null)}
              disabled={disabled}
            >
              <option value="">Автоматически (если на перекрёстке)</option>
              <option value="">— нет —</option>
              {roads.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
          )}

          <label>
            3. Расположение и конфигурация
            <select
              value={values.location_type}
              onChange={(e) =>
                patch('location_type', e.target.value as LocationType)
              }
              disabled={disabled}
            >
              {Object.entries(LOCATION_TYPE_LABELS).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>

          <label>
            5. Назначение светофорного объекта
            <select
              value={values.kind}
              onChange={(e) =>
                patch('kind', e.target.value as TrafficLightKind)
              }
              disabled={disabled}
            >
              {Object.entries(TL_KIND_LABELS).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>

          <label>
            4а. Балансодержатель
            <input
              value={values.balance_holder ?? ''}
              onChange={(e) => patch('balance_holder', e.target.value)}
              disabled={disabled}
            />
          </label>

          <label>
            4б. Обслуживающая организация
            <input
              value={values.maintenance_org ?? ''}
              onChange={(e) => patch('maintenance_org', e.target.value)}
              disabled={disabled}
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
              21а. Год постройки
              <input
                type="number"
                value={values.built_year ?? ''}
                onChange={(e) =>
                  patch(
                    'built_year',
                    e.target.value ? Number(e.target.value) : null
                  )
                }
                disabled={disabled}
              />
            </label>
            <label>
              21б. Модернизация
              <input
                type="number"
                value={values.modernized_year ?? ''}
                onChange={(e) =>
                  patch(
                    'modernized_year',
                    e.target.value ? Number(e.target.value) : null
                  )
                }
                disabled={disabled}
              />
            </label>
          </div>

          <label>
            22. Техническое состояние
            <select
              value={values.technical_condition}
              onChange={(e) =>
                patch(
                  'technical_condition',
                  e.target.value as TechnicalCondition
                )
              }
              disabled={disabled}
            >
              {Object.entries(TECHNICAL_CONDITION_LABELS).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
        </>
      )}

      {tab === 'modes' && (
        <>
          <label>
            6. Типы светофоров (Т.1, Т.2, Т.3, Т.7, Т.8, П.1, П.2)
            <input
              placeholder="Т.1 (4 шт.), Т.2 (2 шт.), П.1 (4 шт.)"
              value={values.installed_types ?? ''}
              onChange={(e) => patch('installed_types', e.target.value)}
              disabled={disabled}
            />
          </label>

          <label>
            7. Режим работы
            <select
              value={values.work_mode}
              onChange={(e) =>
                patch('work_mode', e.target.value as WorkMode)
              }
              disabled={disabled}
            >
              {Object.entries(WORK_MODE_LABELS).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>

          {values.work_mode === 'night_yellow' && (
            <label>
              Часы ночного жёлтого мигания (ЖМ)
              <input
                placeholder="с 23:00 до 06:00"
                value={values.night_yellow_hours ?? ''}
                onChange={(e) =>
                  patch('night_yellow_hours', e.target.value)
                }
                disabled={disabled}
              />
            </label>
          )}

          <label>
            8. Способ управления
            <select
              value={values.control_type}
              onChange={(e) =>
                patch('control_type', e.target.value as ControlType)
              }
              disabled={disabled}
            >
              {Object.entries(CONTROL_TYPE_LABELS).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>

          <label className="check">
            <input
              type="checkbox"
              checked={values.has_separate_pedestrian_phase}
              onChange={(e) =>
                patch('has_separate_pedestrian_phase', e.target.checked)
              }
              disabled={disabled}
            />
            9. Выделенная пешеходная фаза (полное перекрытие)
          </label>

          <label className="check">
            <input
              type="checkbox"
              checked={values.asudd_connected}
              onChange={(e) => patch('asudd_connected', e.target.checked)}
              disabled={disabled}
            />
            19. Подключен к центру управления АСУДД
          </label>

          {values.asudd_connected && (
            <label>
              Канал связи АСУДД
              <input
                placeholder="GSM/LTE или оптоволокно"
                value={values.asudd_channel ?? ''}
                onChange={(e) => patch('asudd_channel', e.target.value)}
                disabled={disabled}
              />
            </label>
          )}
        </>
      )}

      {tab === 'hardware' && (
        <>
          <label>
            10а. Дорожный контроллер (марка, модель)
            <input
              placeholder="ДКС-2010 / Спектр / Комкон"
              value={values.controller_brand_model ?? ''}
              onChange={(e) =>
                patch('controller_brand_model', e.target.value)
              }
              disabled={disabled}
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
              10б. Год выпуска ДК
              <input
                type="number"
                value={values.controller_year ?? ''}
                onChange={(e) =>
                  patch(
                    'controller_year',
                    e.target.value ? Number(e.target.value) : null
                  )
                }
                disabled={disabled}
              />
            </label>
            <label>
              10в. Серийный № ДК
              <input
                value={values.controller_serial ?? ''}
                onChange={(e) => patch('controller_serial', e.target.value)}
                disabled={disabled}
              />
            </label>
          </div>

          <label>
            10г. Место установки ДК
            <select
              value={values.controller_mount}
              onChange={(e) =>
                patch(
                  'controller_mount',
                  e.target.value as ControllerMount
                )
              }
              disabled={disabled}
            >
              {Object.entries(CONTROLLER_MOUNT_LABELS).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: '1fr 1fr',
              gap: '8px',
            }}
          >
            <label>
              11а. Источник света
              <select
                value={values.light_source}
                onChange={(e) =>
                  patch('light_source', e.target.value as LightSource)
                }
                disabled={disabled}
              >
                {Object.entries(LIGHT_SOURCE_LABELS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            <label>
              11б. Апертура (мм)
              <input
                type="number"
                value={values.aperture_mm ?? ''}
                onChange={(e) =>
                  patch('aperture_mm', Number(e.target.value) || 0)
                }
                disabled={disabled}
              />
            </label>
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: '1fr 1fr',
              gap: '8px',
            }}
          >
            <label>
              12а. Тип опор
              <select
                value={values.support_type}
                onChange={(e) =>
                  patch('support_type', e.target.value as SupportType)
                }
                disabled={disabled}
              >
                {Object.entries(SUPPORT_TYPE_LABELS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            <label>
              12б. Материал опор
              <select
                value={values.support_material}
                onChange={(e) =>
                  patch(
                    'support_material',
                    e.target.value as SupportMaterial
                  )
                }
                disabled={disabled}
              >
                {Object.entries(SUPPORT_MATERIAL_LABELS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <label className="check">
            <input
              type="checkbox"
              checked={values.has_countdown_timer}
              onChange={(e) =>
                patch('has_countdown_timer', e.target.checked)
              }
              disabled={disabled}
            />
            13. Таймер обратного отсчёта
          </label>

          <label className="check">
            <input
              type="checkbox"
              checked={values.has_yield_pedestrian_sign}
              onChange={(e) =>
                patch('has_yield_pedestrian_sign', e.target.checked)
              }
              disabled={disabled}
            />
            Знак «Уступите дорогу пешеходам»
          </label>

          <label className="check">
            <input
              type="checkbox"
              checked={values.has_led_contours}
              onChange={(e) =>
                patch('has_led_contours', e.target.checked)
              }
              disabled={disabled}
            />
            LED-контуры светофоров
          </label>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: '1fr 1fr',
              gap: '8px',
            }}
          >
            <label>
              14а. Прокладка кабеля
              <select
                value={values.cable_laying}
                onChange={(e) =>
                  patch('cable_laying', e.target.value as CableLaying)
                }
                disabled={disabled}
              >
                {Object.entries(CABLE_LAYING_LABELS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            <label>
              14б. Состояние кабеля
              <select
                value={values.cable_condition}
                onChange={(e) =>
                  patch(
                    'cable_condition',
                    e.target.value as CableCondition
                  )
                }
                disabled={disabled}
              >
                {Object.entries(CABLE_CONDITION_LABELS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <label>
            15а. Точка подключения энергоснабжения
            <input
              value={values.power_connection_point ?? ''}
              onChange={(e) =>
                patch('power_connection_point', e.target.value)
              }
              disabled={disabled}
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
              15б. № прибора учёта
              <input
                value={values.meter_number ?? ''}
                onChange={(e) => patch('meter_number', e.target.value)}
                disabled={disabled}
              />
            </label>
            <label>
              15в. Резервное питание
              <select
                value={values.backup_power}
                onChange={(e) =>
                  patch('backup_power', e.target.value as BackupPower)
                }
                disabled={disabled}
              >
                {Object.entries(BACKUP_POWER_LABELS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </>
      )}

      {tab === 'peds' && (
        <>
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: '1fr 1fr',
              gap: '8px',
            }}
          >
            <label>
              18а. Кол-во кнопок ТВП
              <input
                type="number"
                value={values.tvp_count ?? ''}
                onChange={(e) =>
                  patch('tvp_count', Number(e.target.value) || 0)
                }
                disabled={disabled}
              />
            </label>
            <label>
              18б. Тип кнопок ТВП
              <select
                value={values.tvp_type}
                onChange={(e) =>
                  patch('tvp_type', e.target.value as TvpType)
                }
                disabled={disabled}
              >
                {Object.entries(TVP_TYPE_LABELS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
          </div>

          {values.tvp_type !== 'none' && (
            <>
              <label className="check">
                <input
                  type="checkbox"
                  checked={values.tvp_accessible_height}
                  onChange={(e) =>
                    patch('tvp_accessible_height', e.target.checked)
                  }
                  disabled={disabled}
                />
                ТВП на доступной высоте
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={values.tvp_indicator_working}
                  onChange={(e) =>
                    patch('tvp_indicator_working', e.target.checked)
                  }
                  disabled={disabled}
                />
                Индикатор ТВП исправен
              </label>
            </>
          )}

          <label className="check">
            <input
              type="checkbox"
              checked={values.near_school}
              onChange={(e) => patch('near_school', e.target.checked)}
              disabled={disabled}
            />
            Вблизи школы / ДОУ
          </label>

          <label className="check">
            <input
              type="checkbox"
              checked={values.has_sound_signal}
              onChange={(e) =>
                patch('has_sound_signal', e.target.checked)
              }
              disabled={disabled}
            />
            Звуковой сигнал для пешеходов
          </label>

          <label className="check">
            <input
              type="checkbox"
              checked={values.has_vibro_module}
              onChange={(e) =>
                patch('has_vibro_module', e.target.checked)
              }
              disabled={disabled}
            />
            Вибромодуль
          </label>

          <label className="check">
            <input
              type="checkbox"
              checked={values.has_night_quiet_mode}
              onChange={(e) =>
                patch('has_night_quiet_mode', e.target.checked)
              }
              disabled={disabled}
            />
            Ночной «тихий» режим звука
          </label>

          <label>
            20а. Детекторы транспорта
            <input
              placeholder="Тип, количество, зона"
              value={values.detectors_info ?? ''}
              onChange={(e) => patch('detectors_info', e.target.value)}
              disabled={disabled}
            />
          </label>

          <label className="check">
            <input
              type="checkbox"
              checked={values.has_overview_cameras}
              onChange={(e) =>
                patch('has_overview_cameras', e.target.checked)
              }
              disabled={disabled}
            />
            Камеры обзорного видеонаблюдения
          </label>

          <label className="check">
            <input
              type="checkbox"
              checked={values.has_traffic_enforcement_cameras}
              onChange={(e) =>
                patch(
                  'has_traffic_enforcement_cameras',
                  e.target.checked
                )
              }
              disabled={disabled}
            />
            Камеры фотовидеофиксации
          </label>

          <label>
            23. Ссылка на паспорт и схему ОДД / циклограмму
            <input
              placeholder="https://…"
              value={values.odd_scheme_url ?? ''}
              onChange={(e) => patch('odd_scheme_url', e.target.value)}
              disabled={disabled}
            />
          </label>

          <label>
            Примечания
            <textarea
              value={values.notes ?? ''}
              onChange={(e) => patch('notes', e.target.value)}
              rows={3}
              disabled={disabled}
            />
          </label>
        </>
      )}
    </>
  )
}

const tabBtn: React.CSSProperties = {
  padding: '6px 2px',
  fontSize: '11px',
}