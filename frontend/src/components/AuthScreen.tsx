import { useState } from 'react'
import { tokenStorage } from '../api/client'
import { useAppStore } from '../store'

export default function AuthScreen() {
  const initAuth = useAppStore((s) => s.initAuth)
  const reload = useAppStore((s) => s.reload)

  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [fullName, setFullName] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      if (mode === 'register') {
        const regRes = await fetch('/api/auth/register', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            email: email.trim(),
            full_name: fullName.trim() || 'Пользователь',
            password,
          }),
        })
        if (!regRes.ok) {
          const data = await regRes.json().catch(() => ({}))
          throw new Error(data?.detail?.message || data?.detail || 'Ошибка регистрации')
        }
      }

      const loginRes = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: email.trim(),
          password,
        }),
      })

      if (!loginRes.ok) {
        const data = await loginRes.json().catch(() => ({}))
        throw new Error(data?.detail?.message || data?.detail || 'Неверный email или пароль')
      }

      const tokens = await loginRes.json()
      tokenStorage.set(tokens.access_token)

      await initAuth()
      await reload()
    } catch (err: any) {
      setError(err?.message || 'Ошибка соединения с сервером')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={styles.backdrop}>
      <div style={styles.card}>
        <div style={styles.logoWrap}>
          <svg width="40" height="40" viewBox="0 0 36 36" fill="none">
            <rect width="36" height="36" rx="10" fill="#0b57d0" />
            <path
              d="M11 26L15 10M25 26L21 10M18 12v3M18 18v3M18 24v2"
              stroke="#ffffff"
              strokeWidth="2.4"
              strokeLinecap="round"
            />
          </svg>
        </div>

        <h1 style={styles.title}>{mode === 'login' ? 'Вход' : 'Создание аккаунта'}</h1>
        <p style={styles.subtitle}>
          {mode === 'login'
            ? 'Используйте учётную запись Road Atlas'
            : 'Зарегистрируйтесь для работы с картой дорог'}
        </p>

        <form onSubmit={handleSubmit} style={styles.form}>
          {mode === 'register' && (
            <div style={styles.field}>
              <label style={styles.label}>Имя и фамилия</label>
              <input
                type="text"
                required
                minLength={2}
                placeholder="Иван Иванов"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                style={styles.input}
                disabled={loading}
              />
            </div>
          )}

          <div style={styles.field}>
            <label style={styles.label}>Электронная почта</label>
            <input
              type="text"
              required
              autoFocus
              placeholder="admin@roadatlas.local"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              style={styles.input}
              disabled={loading}
            />
          </div>

          <div style={styles.field}>
            <label style={styles.label}>Пароль</label>
            <input
              type="password"
              required
              minLength={8}
              placeholder="Минимум 8 символов"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              style={styles.input}
              disabled={loading}
            />
          </div>

          {error && <div style={styles.errorBox}>{error}</div>}

          <div style={styles.actions}>
            <button
              type="button"
              onClick={() => {
                setMode(mode === 'login' ? 'register' : 'login')
                setError(null)
              }}
              style={styles.linkBtn}
              disabled={loading}
            >
              {mode === 'login' ? 'Создать аккаунт' : 'Войти в аккаунт'}
            </button>

            <button type="submit" style={styles.primaryBtn} disabled={loading}>
              {loading ? 'Подождите...' : mode === 'login' ? 'Далее' : 'Создать'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

const styles: Record<string, React.CSSProperties> = {
  backdrop: {
    minHeight: '100vh',
    width: '100vw',
    backgroundColor: '#f0f4f9',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    padding: '16px',
    fontFamily: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
  },
  card: {
    width: '100%',
    maxWidth: '420px',
    backgroundColor: '#ffffff',
    borderRadius: '28px',
    padding: '44px 40px 36px',
    boxShadow: '0 4px 24px rgba(15, 23, 42, 0.08)',
    boxSizing: 'border-box',
  },
  logoWrap: {
    display: 'flex',
    justifyContent: 'center',
    marginBottom: '16px',
  },
  title: {
    margin: '0 0 8px',
    fontSize: '26px',
    fontWeight: 400,
    color: '#1f1f1f',
    textAlign: 'center',
  },
  subtitle: {
    margin: '0 0 28px',
    fontSize: '15px',
    color: '#444746',
    textAlign: 'center',
  },
  form: {
    display: 'flex',
    flexDirection: 'column',
    gap: '16px',
  },
  field: {
    display: 'flex',
    flexDirection: 'column',
    gap: '6px',
  },
  label: {
    fontSize: '13px',
    fontWeight: 500,
    color: '#374151',
  },
  input: {
    height: '48px',
    padding: '0 14px',
    fontSize: '15px',
    borderRadius: '8px',
    border: '1px solid #747775',
    outline: 'none',
  },
  errorBox: {
    padding: '10px 12px',
    borderRadius: '8px',
    backgroundColor: '#fef2f2',
    border: '1px solid #fecaca',
    color: '#b91c1c',
    fontSize: '13px',
  },
  actions: {
    marginTop: '16px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: '12px',
  },
  linkBtn: {
    background: 'none',
    border: 'none',
    color: '#0b57d0',
    fontSize: '14px',
    fontWeight: 500,
    cursor: 'pointer',
    padding: '8px 4px',
  },
  primaryBtn: {
    backgroundColor: '#0b57d0',
    color: '#ffffff',
    border: 'none',
    borderRadius: '20px',
    padding: '10px 24px',
    fontSize: '14px',
    fontWeight: 500,
    cursor: 'pointer',
  },
}
