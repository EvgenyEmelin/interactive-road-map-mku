import { useAppStore, type DrawMode } from '../store'

const TOOLS: { mode: DrawMode; label: string; hint?: string }[] = [
  { mode: 'idle', label: 'Выбор' },
  { mode: 'road', label: '+ Дорога', hint: 'Клики по карте, двойной клик — завершить' },
  { mode: 'crosswalk', label: '+ Переход', hint: 'Один клик по карте' },
  { mode: 'traffic_light', label: '+ Светофор', hint: 'Один клик по карте' },
]

export default function Toolbar() {
  const drawMode = useAppStore((s) => s.drawMode)
  const setDrawMode = useAppStore((s) => s.setDrawMode)
  const reload = useAppStore((s) => s.reload)
  const loading = useAppStore((s) => s.loading)

  const active = TOOLS.find((t) => t.mode === drawMode)

  return (
    <header className="toolbar">
      <div className="brand">Road Atlas</div>

      <div className="tools">
        {TOOLS.map((t) => (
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

      <button className="tool ghost" onClick={() => reload()} disabled={loading}>
        {loading ? 'Загрузка…' : 'Обновить'}
      </button>
    </header>
  )
}