import { useEffect } from 'react'
import MapView from './map/MapView'
import Toolbar from './components/Toolbar'
import DetailsPanel from './components/DetailsPanel'
import CreatePanel from './components/CreatePanel'
import AuthScreen from './components/AuthScreen'
import { useAppStore } from './store'

export default function App() {
  const user = useAppStore((s) => s.user)
  const initAuth = useAppStore((s) => s.initAuth)
  const logout = useAppStore((s) => s.logout)
  const authReady = useAppStore((s) => s.authReady)
  const canEdit = useAppStore((s) => s.canEdit)
  const reload = useAppStore((s) => s.reload)
  const error = useAppStore((s) => s.error)
  const pending = useAppStore((s) => s.pending)

  useEffect(() => {
    initAuth()
  }, [initAuth])

  useEffect(() => {
    if (authReady && user) {
      reload()
    }
  }, [authReady, user, reload])

  useEffect(() => {
    const onUnauthorized = () => {
      logout()
    }
    window.addEventListener('auth:unauthorized', onUnauthorized)
    return () => window.removeEventListener('auth:unauthorized', onUnauthorized)
  }, [logout])

  if (!authReady) {
    return <div className="app-loading">Загрузка...</div>
  }

  // Полноэкранный вход в стиле Google до появления основного интерфейса
  if (!user) {
    return <AuthScreen />
  }

  return (
    <div className="app">
      <Toolbar onOpenLogin={() => {}} />
      <div className="workspace">
        <div className="map-wrap">
          <MapView />
        </div>
        {canEdit ? (
          <aside className="sidebar">
            {pending ? <CreatePanel /> : <DetailsPanel />}
          </aside>
        ) : (
          <DetailsPanel />
        )}
      </div>
      {error && <div className="toast-error">{error}</div>}
    </div>
  )
}