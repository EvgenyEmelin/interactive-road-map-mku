import { useEffect } from 'react'
import MapView from './map/MapView'
import Toolbar from './components/Toolbar'
import DetailsPanel from './components/DetailsPanel'
import CreatePanel from './components/CreatePanel'
import { useAppStore } from './store'

export default function App() {
  const reload = useAppStore((s) => s.reload)
  const error = useAppStore((s) => s.error)
  const pending = useAppStore((s) => s.pending)

  useEffect(() => {
    reload()
  }, [reload])

  return (
    <div className="app">
      <Toolbar />
      <div className="workspace">
        <div className="map-wrap">
          <MapView />
        </div>
        <aside className="sidebar">
          {pending ? <CreatePanel /> : <DetailsPanel />}
        </aside>
      </div>
      {error && <div className="toast-error">{error}</div>}
    </div>
  )
}
