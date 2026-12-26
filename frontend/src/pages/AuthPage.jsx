import { useState } from 'react'
import { Navigate } from 'react-router-dom'
import { BallIcon } from '../components/icons'
import { useAuthStore } from '../stores/authStore'

const MODES = {
  login: {
    title: 'Log in',
    sending: 'Logging in…',
    passwordAutoComplete: 'current-password',
    switchTo: 'register',
    switchLabel: 'No account yet? Register',
  },
  register: {
    title: 'Register',
    sending: 'Creating account…',
    passwordAutoComplete: 'new-password',
    switchTo: 'login',
    switchLabel: 'Already have an account? Log in',
  },
}

export default function AuthPage() {
  const token = useAuthStore((state) => state.token)
  const login = useAuthStore((state) => state.login)
  const register = useAuthStore((state) => state.register)
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [passwordVisible, setPasswordVisible] = useState(false)
  const [sending, setSending] = useState(false)
  const [error, setError] = useState(null)

  if (token) return <Navigate to="/" replace />

  const text = MODES[mode]

  function switchMode() {
    setMode(text.switchTo)
    setError(null)
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const submit = mode === 'login' ? login : register
    setSending(true)
    setError(null)
    try {
      await submit({ email, password })
    } catch (submitError) {
      if (submitError.accountCreated) setMode('login')
      setError(submitError.message)
    } finally {
      setSending(false)
    }
  }

  return (
    <main className="page auth">
      <h1 className="auth-title">
        <BallIcon />
        Tennis Journal
      </h1>
      <form className="card form" onSubmit={handleSubmit}>
        <h2>{text.title}</h2>

        <div className="field">
          <label htmlFor="email">Email</label>
          <input
            id="email"
            className="input"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </div>

        <div className="field">
          <label htmlFor="password">Password</label>
          <div className="password-field">
            <input
              id="password"
              className="input"
              type={passwordVisible ? 'text' : 'password'}
              autoComplete={text.passwordAutoComplete}
              autoCapitalize="none"
              spellCheck={false}
              aria-describedby={mode === 'register' ? 'password-hint' : undefined}
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            <button
              type="button"
              className="button button-secondary"
              aria-label={passwordVisible ? 'Hide password' : 'Show password'}
              onClick={() => setPasswordVisible(!passwordVisible)}
            >
              {passwordVisible ? 'Hide' : 'Show'}
            </button>
          </div>
          {mode === 'register' && (
            <p id="password-hint" className="hint">
              At least 8 characters
            </p>
          )}
        </div>

        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}

        <button type="submit" className="button" disabled={sending}>
          {sending ? text.sending : text.title}
        </button>
      </form>

      <button type="button" className="button button-link" disabled={sending} onClick={switchMode}>
        {text.switchLabel}
      </button>
    </main>
  )
}
