import { useEffect, useMemo, useRef, useState } from 'react'
import { useAppStore, type DrawMode } from '../store'
import { api } from '../api/client'
import StatsModal from './StatsModal'

interface Props {
  onOpenLogin: () => void
}

interface SearchHit {
  kind: 'road' | 'crosswalk' | 'traffic_light'
  id: string
  title: string
  subtitle: string
}

const TOOLS: { mode: DrawMode; label: string; hint?: string; editOnly?: boolean }[] = [
  { mode: 'idle', label: 'Выбор' },
  { mode: 'road', label: '+ Дорога', hint: 'Клики по карте, двойной клик — завершить', editOnly: true },
  { mode: 'crosswalk', label: '+ Переход', hint: 'Один клик по карте', editOnly: true },
  { mode: 'traffic_light', label: '+ Светофор', hint: 'Один клик по карте', editOnly: true },
]

export default function Toolbar({ onOpenLogin }: Props) {
  const drawMode = useAppStore((s) => s.drawMode)
  const setDrawMode = useAppStore((s) => s.setDrawMode)
  const reload = useAppStore((s) => s.reload)
  const loading = useAppStore((s) => s.loading)

  const user = useAppStore((s) => s.user)
  const canEdit = useAppStore((s) => s.canEdit)
  const logout = useAppStore((s) => s.logout)
  const onlyGostIssues = useAppStore((s) => s.onlyGostIssues)
  const setOnlyGostIssues = useAppStore((s) => s.setOnlyGostIssues)
  const select = useAppStore((s) => s.select)
  const setFlyToTarget = useAppStore((s) => s.setFlyToTarget)
  const roads = useAppStore((s) => s.roads)
  const crosswalks = useAppStore((s) => s.crosswalks)
  const trafficLights = useAppStore((s) => s.trafficLights)

  const [searchQuery, setSearchQuery] = useState('')
  const [searchOpen, setSearchOpen] = useState(false)
  const [exportOpen, setExportOpen] = useState(false)
  const [statsOpen, setStatsOpen] = useState(false)
  const [filterRoads, setFilterRoads] = useState(true)
  const [filterCrosswalks, setFilterCrosswalks] = useState(true)
  const [filterLights, setFilterLights] = useState(true)

  const searchBoxRef = useRef<HTMLDivElement>(null)
  const exportBoxRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      const target = e.target as Node
      if (searchBoxRef.current && !searchBoxRef.current.contains(target)) {
        setSearchOpen(false)
      }
      if (exportBoxRef.current && !exportBoxRef.current.contains(target)) {
        setExportOpen(false)
      }
    }
    document.addEventListener('mousedown', onDocClick)
    return () => document.removeEventListener('mousedown', onDocClick)
  }, [])

  const visibleTools = TOOLS.filter((t) => !t.editOnly || canEdit)
  const active = visibleTools.find((t) => t.mode === drawMode)

  const exportCrosswalks = async () => {
    setExportOpen(false)
    try {
      const blob = await api.export.crosswalksXlsx()
      api.export.downloadBlob(blob, 'road-atlas-crosswalks.xlsx')
    } catch (e) {
      alert(`Ошибка экспорта переходов: ${e instanceof Error ? e.message : String(e)}`)
    }
  }

  const exportTrafficLights = async () => {
    setExportOpen(false)
    try {
      const blob = await api.export.trafficLightsXlsx()
      api.export.downloadBlob(blob, 'road-atlas-traffic-lights.xlsx')
    } catch (e) {
      alert(`Ошибка экспорта светофоров: ${e instanceof Error ? e.message : String(e)}`)
    }
  }

  const searchResults = useMemo(() => {
    const ql = searchQuery.trim().toLowerCase()
    const results: SearchHit[] = []

    if (filterRoads) {
      for (const r of roads) {
        if (!ql || r.name.toLowerCase().includes(ql) || r.notes?.toLowerCase().includes(ql)) {
          results.push({
            kind: 'road',
            id: r.id,
            title: r.name || 'Дорога без названия',
            subtitle: r.length_m != null ? `Дорога · ${Math.round(r.length_m)} м` : 'Дорога',
          })
        }
      }
    }

    if (filterCrosswalks) {
      for (const cw of crosswalks) {
        const rn = roads.find((r) => r.id === cw.road_id)?.name ?? ''
        if (
          !ql ||
          (rn && rn.toLowerCase().includes(ql)) ||
          cw.notes?.toLowerCase().includes(ql)
        ) {
          results.push({
            kind: 'crosswalk',
            id: cw.id,
            title: rn ? `Переход: ${rn}` : 'Пешеходный переход',
            subtitle: cw.kind === 'regulated' ? 'Регулируемый переход' : 'Нерегулируемый переход',
          })
        }
      }
    }

    if (filterLights) {
      for (const tl of trafficLights) {
        const r1 = roads.find((r) => r.id === tl.road_id)?.name ?? ''
        const r2 = roads.find((r) => r.id === tl.secondary_road_id)?.name ?? ''
        const title =
          tl.intersection_name?.trim() || [r1, r2].filter(Boolean).join(' — ') || 'Светофорный объект'
        if (
          !ql ||
          title.toLowerCase().includes(ql) ||
          r1.toLowerCase().includes(ql) ||
          r2.toLowerCase().includes(ql)
        ) {
          results.push({
            kind: 'traffic_light',
            id: tl.id,
            title,
            subtitle: 'Светофорный объект',
          })
        }
      }
    }

    return results.slice(0, 15)
  }, [searchQuery, filterRoads, filterCrosswalks, filterLights, roads, crosswalks, trafficLights])

  const handleSearchResult = (item: SearchHit) => {
    select({ kind: item.kind, id: item.id })

    if (item.kind === 'road') {
      const road = roads.find((r) => r.id === item.id)
      const coords = road?.geometry.coordinates
      if (coords && coords.length > 0) {
        const mid = coords[Math.floor(coords.length / 2)]
        setFlyToTarget({ lon: mid[0], lat: mid[1], zoom: 16, ts: Date.now() })
      }
    } else if (item.kind === 'crosswalk') {
      const cw = crosswalks.find((c) => c.id === item.id)
      if (cw) {
        const [lon, lat] = cw.geometry.coordinates
        setFlyToTarget({ lon, lat, zoom: 17, ts: Date.now() })
      }
    } else {
      const tl = trafficLights.find((t) => t.id === item.id)
      if (tl) {
        const [lon, lat] = tl.geometry.coordinates
        setFlyToTarget({ lon, lat, zoom: 17, ts: Date.now() })
      }
    }

    setSearchOpen(false)
  }

  return (
    <header className="toolbar">
      <div className="brand">Road Atlas</div>

      <div className="tools">
        {visibleTools.map((t) => (
          <button
            key={t.mode}
            className={t.mode === drawMode ? 'tool active' : 'tool'}
            onClick={() => setDrawMode(t.mode)}
          >
            {t.label}
          </button>
        ))}
      </div>

      {active?.hint && drawMode !== 'idle' && <div className="hint-inline">{active.hint}</div>}

      <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
        <div className="search-box" ref={searchBoxRef}>
          <input
            className="search-input"
            placeholder="Поиск по карте…"
            value={searchQuery}
            onFocus={() => setSearchOpen(true)}
            onChange={(e) => {
              setSearchQuery(e.target.value)
              setSearchOpen(true)
            }}
          />
          {searchQuery && (
            <button
              type="button"
              className="search-clear"
              title="Очистить"
              onClick={() => setSearchQuery('')}
            >
              ✕
            </button>
          )}

          {searchOpen && (
            <div className="search-popover">
              <div className="search-filters">
                <label className="search-filter-item">
                  <input
                    type="checkbox"
                    checked={filterRoads}
                    onChange={(e) => setFilterRoads(e.target.checked)}
                  />
                  Дороги
                </label>
                <label className="search-filter-item">
                  <input
                    type="checkbox"
                    checked={filterCrosswalks}
                    onChange={(e) => setFilterCrosswalks(e.target.checked)}
                  />
                  Переходы
                </label>
                <label className="search-filter-item">
                  <input
                    type="checkbox"
                    checked={filterLights}
                    onChange={(e) => setFilterLights(e.target.checked)}
                  />
                  Светофоры
                </label>
              </div>

              <div className="search-results-list">
                {searchResults.length > 0 ? (
                  searchResults.map((r) => (
                    <div
                      key={`${r.kind}-${r.id}`}
                      className="search-result-item"
                      onClick={() => handleSearchResult(r)}
                    >
                      <div className="search-result-badge">
                        {r.kind === 'road' ? (
                          <span className="dot road" />
                        ) : (
                          <img
                            src={
                              r.kind === 'crosswalk'
                                ? '/icons/crosswalk.png'
                                : '/icons/traffic-light.png'
                            }
                            alt=""
                            className="map-layer-icon"
                          />
                        )}
                      </div>
                      <div style={{ minWidth: 0, flex: 1 }}>
                        <div className="search-result-title">{r.title}</div>
                        <div className="search-result-sub">{r.subtitle}</div>
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="search-empty">
                    {!filterRoads && !filterCrosswalks && !filterLights
                      ? 'Выберите хотя бы один тип объектов выше'
                      : 'Ничего не найдено'}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        <label className="check gost-toggle" style={{ marginLeft: '6px' }}>
          <input
            type="checkbox"
            checked={onlyGostIssues}
            onChange={(e) => setOnlyGostIssues(e.target.checked)}
          />
          ⚠️ Проблемы ГОСТ
        </label>
      </div>

      <div
        className="toolbar-right"
        style={{ marginLeft: 'auto', display: 'flex', gap: '8px', alignItems: 'center' }}
      >
        <button className="tool ghost" onClick={() => reload()} disabled={loading}>
          {loading ? 'Загрузка…' : 'Обновить'}
        </button>

        <button
          className="tool ghost"
          onClick={() => setStatsOpen(true)}
          disabled={loading}
          title="Сводная статистика по УДС и ГОСТ"
        >
          📈 Сводка
        </button>

        <div className="export-menu" ref={exportBoxRef} style={{ position: 'relative' }}>
          <button
            type="button"
            className="tool ghost"
            onClick={() => setExportOpen((v) => !v)}
            disabled={loading}
            title="Выгрузка сводных ведомостей в Excel"
          >
            📋 Реестры ▾
          </button>
           {exportOpen && (
            <div className="export-popover">
              <div className="export-menu-header">Выгрузка ведомостей</div>

              <button
                type="button"
                className="export-menu-item"
                onClick={exportCrosswalks}
                disabled={loading}
              >
                <span className="export-menu-icon">
                  <img src="/icons/crosswalk.png" alt="" className="map-layer-icon" />
                </span>
                <span className="export-menu-text">
                  <span className="export-menu-title">Пешеходные переходы</span>
                  <span className="export-menu-sub">Ведомость в Excel (.xlsx)</span>
                </span>
              </button>

              <button
                type="button"
                className="export-menu-item"
                onClick={exportTrafficLights}
                disabled={loading}
              >
                <span className="export-menu-icon">
                  <img src="/icons/traffic-light.png" alt="" className="map-layer-icon" />
                </span>
                <span className="export-menu-text">
                  <span className="export-menu-title">Светофорные объекты</span>
                  <span className="export-menu-sub">Ведомость в Excel (.xlsx)</span>
                </span>
              </button>
            </div>
          )}
        </div>

        {user ? (
          <>
            <span className="user-info">
              {user.username} ({user.role})
            </span>
            <button className="tool ghost" onClick={() => logout()}>
              Выйти
            </button>
          </>
        ) : (
          <button className="tool ghost" onClick={onOpenLogin}>
            Войти
          </button>
        )}

        {statsOpen && <StatsModal onClose={() => setStatsOpen(false)} />}
      </div>
    </header>
  )
}