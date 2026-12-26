import { Link } from 'react-router-dom'
import { formatDate } from '../dates'
import Surface from './Surface'

const STATUS = { planned: 'Planned', played: 'Played' }

// One match on the list; the whole card opens the edit form.
export default function MatchCard({ match }) {
  return (
    <Link to={`/matches/${match.id}/edit`} className="card match-card">
      <div className="match-line">
        <time dateTime={match.match_date}>{formatDate(match.match_date)}</time>
        <span className={`badge badge-${match.status}`}>{STATUS[match.status]}</span>
      </div>
      <div className="match-line">
        <h2 className="match-opponent">{match.opponent.name}</h2>
        {match.score && <span className="match-score">{match.score}</span>}
      </div>
      <p className="match-court">
        {match.court.name} <Surface surface={match.court.surface} />
      </p>
      {match.tags.length > 0 && (
        <ul className="tag-list" aria-label="Tags">
          {match.tags.map((tag) => (
            <li key={tag.id} className="tag">
              {tag.name}
            </li>
          ))}
        </ul>
      )}
      {match.notes && <p className="match-notes">{match.notes}</p>}
    </Link>
  )
}
