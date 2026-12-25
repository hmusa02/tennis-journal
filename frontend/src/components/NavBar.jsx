import { Link } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'

export default function NavBar() {
  const user = useAuthStore((state) => state.user)
  const logout = useAuthStore((state) => state.logout)

  return (
    <nav className="nav" aria-label="Main">
      <Link to="/" className="nav-brand">
        Tennis Journal
      </Link>
      <span className="nav-user">{user.email}</span>
      <button type="button" className="button button-secondary" onClick={logout}>
        Log out
      </button>
    </nav>
  )
}
