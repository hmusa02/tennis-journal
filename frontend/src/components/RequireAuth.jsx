import { useCallback, useEffect, useState } from 'react'
import { Navigate, Outlet } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'
import NavBar from './NavBar'

// Guards every protected page. A refused token logs the user out (see
// api.js), so the token disappears and this redirects to /login.
export default function RequireAuth() {
  const token = useAuthStore((state) => state.token)
  const user = useAuthStore((state) => state.user)
  const loadUser = useAuthStore((state) => state.loadUser)
  const [error, setError] = useState(null)

  const load = useCallback(() => {
    setError(null)
    loadUser().catch((loadError) => setError(loadError.message))
  }, [loadUser])

  useEffect(() => {
    if (token && !user) load()
  }, [token, user, load])

  if (!token) return <Navigate to="/login" replace />

  if (error) {
    return (
      <main className="page">
        <p role="alert" className="error">
          {error}
        </p>
        <button type="button" className="button" onClick={load}>
          Try again
        </button>
      </main>
    )
  }

  if (!user) {
    return (
      <main className="page">
        <p role="status">Loading…</p>
      </main>
    )
  }

  return (
    <>
      <NavBar />
      <Outlet />
    </>
  )
}
