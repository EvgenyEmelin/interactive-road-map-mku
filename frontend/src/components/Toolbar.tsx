import { useAppStore, type DrawMode } from '../store'

interface Props {
  onOpenLogin: () => void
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

  const visibleTools = TOOLS.filter((t) => !t.editOnly || canEdit)
  const active = visibleTools.find((t) => t.mode === drawMode)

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

      <div className="toolbar-right" style={{ marginLeft: 'auto', display: 'flex', gap: '8px', alignItems: 'center' }}>
        <button className="tool ghost" onClick={() => reload()} disabled={loading}>
          {loading ? 'Загрузка…' : 'Обновить'}
        </button>

        {user ? (
          <>
            <span className="user-badge">
              {user.username} ({user.role})
            </span>
            <button className="tool ghost" onClick={logout}>
              Выйти
            </button>
          </>
        ) : (
          <button className="tool" onClick={onOpenLogin}>
            Войти
          </button>
        )}
      </div>
    </header>
  )
}
