import { Link, useLocation } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'
import { AskIcon, BallIcon, CourtIcon, PlayerIcon, RacketIcon, TagIcon } from './icons'

const LINKS = [
  { to: '/', label: 'Matches', Icon: RacketIcon },
  { to: '/opponents', label: 'Opponents', Icon: PlayerIcon },
  { to: '/courts', label: 'Courts', Icon: CourtIcon },
  { to: '/tags', label: 'Tags', Icon: TagIcon },
  { to: '/ask', label: 'Ask', Icon: AskIcon },
]

// The match form at /matches/… belongs to the Matches tab.
function isCurrent(to, pathname) {
  return pathname === to || (to === '/' && pathname.startsWith('/matches/'))
}

// On phones the links are a tab bar at the bottom of the screen (see styles.css).
export default function NavBar() {
  const user = useAuthStore((state) => state.user)
  const logout = useAuthStore((state) => state.logout)
  const { pathname } = useLocation()

  return (
    <header className="topbar">
      <div className="topbar-content">
        <Link to="/" className="brand">
          <BallIcon />
          Tennis Journal
        </Link>
        <nav className="tabs" aria-label="Main">
          {LINKS.map(({ to, label, Icon }) => (
            <Link
              key={to}
              to={to}
              className="tab"
              aria-current={isCurrent(to, pathname) ? 'page' : undefined}
            >
              <Icon />
              {label}
            </Link>
          ))}
        </nav>
        <span className="user-email">{user.email}</span>
        <button type="button" className="button button-on-dark" onClick={logout}>
          Log out
        </button>
      </div>
    </header>
  )
}
