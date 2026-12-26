import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import LoadError from '../components/LoadError'
import MatchForm from '../components/MatchForm'
import { useCourtStore } from '../stores/courtStore'
import { useMatchStore } from '../stores/matchStore'
import { useOpponentStore } from '../stores/opponentStore'
import { useTagStore } from '../stores/tagStore'

export default function MatchFormPage() {
  const { id } = useParams()
  // The key starts from scratch when the address changes to another match.
  return <MatchFormLoader key={id ?? 'new'} id={id} />
}

// Loads what the form needs: the three lists and, when editing, the match.
function MatchFormLoader({ id }) {
  const opponents = useOpponentStore()
  const courts = useCourtStore()
  const tags = useTagStore()
  const getMatch = useMatchStore((state) => state.get)
  const [match, setMatch] = useState(null)
  const [matchError, setMatchError] = useState(null)

  const { load: loadOpponents } = opponents
  const { load: loadCourts } = courts
  const { load: loadTags } = tags
  const load = useCallback(() => {
    loadOpponents()
    loadCourts()
    loadTags()
    if (id) {
      setMatchError(null)
      getMatch(id).then(setMatch, setMatchError)
    }
  }, [id, loadOpponents, loadCourts, loadTags, getMatch])

  useEffect(() => {
    load()
  }, [load])

  // 422 is an id that can never exist, like /matches/abc/edit.
  const notFound = matchError?.status === 404 || matchError?.status === 422
  const error = matchError?.message ?? opponents.error ?? courts.error ?? tags.error
  const ready = opponents.items && courts.items && tags.items && (match || !id)

  if (notFound) {
    return (
      <main className="page">
        <h1>Match not found</h1>
        <p>It may have been deleted.</p>
        <Link to="/" className="button">
          Back to matches
        </Link>
      </main>
    )
  }

  return (
    <main className="page">
      <h1>{id ? 'Edit match' : 'Add match'}</h1>
      {error && <LoadError message={error} onRetry={load} />}
      {!ready && !error && <p role="status">Loading…</p>}
      {ready && <MatchForm match={match} />}
    </main>
  )
}
