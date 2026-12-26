import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import LoadError from '../components/LoadError'
import MatchCard from '../components/MatchCard'
import { useMatchStore } from '../stores/matchStore'

export default function MatchListPage() {
  const { items, loading, error, load } = useMatchStore()

  useEffect(() => {
    load()
  }, [load])

  return (
    <main className="page">
      <div className="page-header">
        <h1>Matches</h1>
        {items?.length > 0 && (
          <Link to="/matches/new" className="button">
            Add match
          </Link>
        )}
      </div>

      {error && <LoadError message={error} onRetry={load} />}
      {!items && !error && <p role="status">Loading…</p>}
      {items?.length === 0 && (
        <div className="empty">
          <p>No matches yet</p>
          <Link to="/matches/new" className="button">
            Add your first match
          </Link>
        </div>
      )}
      {items?.length > 0 && (
        <ul className="match-list" aria-label="Matches" aria-busy={loading}>
          {items.map((match) => (
            <li key={match.id}>
              <MatchCard match={match} />
            </li>
          ))}
        </ul>
      )}
    </main>
  )
}
