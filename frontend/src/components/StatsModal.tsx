import { useEffect, useMemo } from 'react'
import { useAppStore } from '../store'
import { TECHNICAL_CONDITION_LABELS } from '../api/types'

interface Props {
  onClose: () => void
}

interface IssueItem {
  kind: 'crosswalk' | 'traffic_light'
  id: string
  title: string
  reasons: string[]
  lon: number
  lat: number
}

export default function StatsModal({ onClose }: Props) {
  const roads = useAppStore((s) => s.roads)
  const crosswalks = useAppStore((s) => s.crosswalks)
  const trafficLights = useAppStore((s) => s.trafficLights)
  const select = useAppStore((s) => s.select)
  const setFlyToTarget = useAppStore((s) => s.setFlyToTarget)

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [onClose])

  const stats = useMemo(() => {
    const totalLengthKm =
      roads.reduce((acc, r) => acc + (r.length_m ?? 0), 0) / 1000

    const regulatedCw = crosswalks.filter((c) => c.kind === 'regulated').length
    const unregulatedCw = crosswalks.length - regulatedCw
    const nearSchoolCw = crosswalks.filter((c) => c.near_school).length

    const okTl = trafficLights.filter((t) => t.technical_condition === 'ok').length
    const repairTl = trafficLights.filter((t) => t.technical_condition === 'minor_repair').length
    const reconstrTl = trafficLights.filter(
      (t) => t.technical_condition === 'major_reconstruction'
    ).length
    const asuddTl = trafficLights.filter((t) => t.asudd_connected).length

    let noIslandCount = 0
    let schoolNoT7Count = 0
    let brokenLightCount = 0
    const issues: IssueItem[] = []

    for (const cw of crosswalks) {
      const reasons: string[] = []
      if (
        cw.crossing_level === 'at_grade' &&
        cw.kind === 'unregulated' &&
        cw.lanes_count != null &&
        cw.lanes_count >= 4 &&
        cw.safety_island === 'none'
      ) {
        noIslandCount++
        reasons.push('≥ 4 полос без островка безопасности')
      }
      if (cw.near_school && cw.kind === 'unregulated' && cw.t7_beacon === 'none') {
        schoolNoT7Count++
        reasons.push('У школы / ДОУ без светофора Т.7')
      }
      if (cw.has_lighting && !cw.lighting_working) {
        brokenLightCount++
        reasons.push('Неисправно освещение')
      }

      if (reasons.length > 0) {
        const roadName = roads.find((r) => r.id === cw.road_id)?.name
        const [lon, lat] = cw.geometry.coordinates
        issues.push({
          kind: 'crosswalk',
          id: cw.id,
          title: roadName ? `Переход: ${roadName}` : 'Пешеходный переход (без улицы)',
          reasons,
          lon,
          lat,
        })
      }
    }

    for (const tl of trafficLights) {
      if (tl.technical_condition !== 'ok') {
        const r1 = roads.find((r) => r.id === tl.road_id)?.name
        const r2 = roads.find((r) => r.id === tl.secondary_road_id)?.name
        const title =
          tl.intersection_name?.trim() ||
          [r1, r2].filter(Boolean).join(' — ') ||
          'Светофорный объект'
        const [lon, lat] = tl.geometry.coordinates
        issues.push({
          kind: 'traffic_light',
          id: tl.id,
          title: `Светофор: ${title}`,
          reasons: [TECHNICAL_CONDITION_LABELS[tl.technical_condition]],
          lon,
          lat,
        })
      }
    }

    const totalInfra = crosswalks.length + trafficLights.length
    const compliantCount = Math.max(0, totalInfra - issues.length)
    const compliancePct =
      totalInfra > 0 ? Math.round((compliantCount / totalInfra) * 100) : 100

    return {
      totalLengthKm,
      regulatedCw,
      unregulatedCw,
      nearSchoolCw,
      okTl,
      repairTl,
      reconstrTl,
      asuddTl,
      noIslandCount,
      schoolNoT7Count,
      brokenLightCount,
      issues,
      compliancePct,
    }
  }, [roads, crosswalks, trafficLights])

  const handleJump = (item: IssueItem) => {
    select({ kind: item.kind, id: item.id })
    setFlyToTarget({
      lon: item.lon,
      lat: item.lat,
      zoom: 17,
      ts: Date.now(),
    })
    onClose()
  }

  return (
    <div className="viewer-modal-backdrop" onClick={onClose}>
      <div
        className="viewer-modal-card"
        style={{ maxWidth: '680px' }}
        onClick={(e) => e.stopPropagation()}
      >
        <button type="button" className="viewer-modal-close" title="Закрыть" onClick={onClose}>
          ✕
        </button>

        <div className="panel" style={{ paddingRight: '48px' }}>
          <h2>Сводная статистика УДС и ГОСТ</h2>

          <div className="stats-grid">
            <div className="stat-card">
              <div className="stat-title">Дорожная сеть</div>
              <div className="stat-main">{roads.length} уч.</div>
              <div className="stat-sub">Протяжённость: {stats.totalLengthKm.toFixed(2)} км</div>
            </div>

            <div className="stat-card">
              <div className="stat-title">Пешеходные переходы</div>
              <div className="stat-main">{crosswalks.length} шт.</div>
              <div className="stat-sub">
                Регул.: {stats.regulatedCw} · Нерегул.: {stats.unregulatedCw} · У школ:{' '}
                {stats.nearSchoolCw}
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-title">Светофорные объекты</div>
              <div className="stat-main">{trafficLights.length} шт.</div>
              <div className="stat-sub">
                Исправно: {stats.okTl} · Ремонт: {stats.repairTl + stats.reconstrTl} · АСУДД:{' '}
                {stats.asuddTl}
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-title">Соответствие ГОСТ</div>
              <div className="stat-main">{stats.compliancePct}%</div>
              <div className="stat-sub">Объектов с замечаниями: {stats.issues.length}</div>
            </div>
          </div>

          <h3>Сводка замечаний ГОСТ и техсостояния</h3>
          <div className="stats-breakdown">
            <span>• ≥ 4 полос без островка: {stats.noIslandCount}</span>
            <span>• У школ без Т.7: {stats.schoolNoT7Count}</span>
            <span>• Неисправно освещение: {stats.brokenLightCount}</span>
            <span>• Светофоры (ремонт/реконстр.): {stats.repairTl + stats.reconstrTl}</span>
          </div>

          <h3>Проблемные объекты ({stats.issues.length})</h3>
          {stats.issues.length === 0 ? (
            <div className="stats-ok-box">Замечаний по ГОСТ не выявлено.</div>
          ) : (
            <div className="stats-issues-list">
              {stats.issues.map((item) => (
                <div
                  key={`${item.kind}-${item.id}`}
                  className="stats-issue-row"
                  onClick={() => handleJump(item)}
                  title="Нажмите, чтобы перейти к объекту на карте"
                >
                  <div>
                    <div className="stats-issue-title">{item.title}</div>
                    <div className="stats-issue-reason">{item.reasons.join('; ')}</div>
                  </div>
                  <span className="stats-issue-link">На карту →</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
