import { useEffect, useState } from 'react'
import { getHealth } from '../services/api'

// Placeholder for phase 1; phase 3 replaces "/" with the protected home page.
export default function HealthPage() {
  const [health, setHealth] = useState({ status: 'loading', error: null })

  useEffect(() => {
    let active = true
    getHealth()
      .then(() => active && setHealth({ status: 'ok', error: null }))
      .catch((error) => active && setHealth({ status: 'error', error: error.message }))
    return () => {
      active = false
    }
  }, [])

  return (
    <main className="page">
      <h1>Tennis Journal</h1>
      {health.status === 'loading' && <p role="status">Checking API…</p>}
      {health.status === 'ok' && <p className="status status-ok">API: ok</p>}
      {health.status === 'error' && (
        <p role="alert" className="status status-error">
          API error: {health.error}
        </p>
      )}
    </main>
  )
}
