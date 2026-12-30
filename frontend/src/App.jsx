import { useEffect } from 'react'
import { Navigate, Route, Routes, useLocation, useNavigationType } from 'react-router-dom'
import RequireAuth from './components/RequireAuth'
import AskPage from './pages/AskPage'
import AuthPage from './pages/AuthPage'
import CourtsPage from './pages/CourtsPage'
import MatchFormPage from './pages/MatchFormPage'
import MatchListPage from './pages/MatchListPage'
import OpponentsPage from './pages/OpponentsPage'
import TagsPage from './pages/TagsPage'

// A new page starts at the top. Going back keeps the position of the browser.
function useScrollToTop() {
  const { pathname } = useLocation()
  const navigationType = useNavigationType()

  useEffect(() => {
    if (navigationType !== 'POP') window.scrollTo(0, 0)
  }, [pathname, navigationType])
}

export default function App() {
  useScrollToTop()

  return (
    <Routes>
      <Route path="/login" element={<AuthPage />} />
      <Route element={<RequireAuth />}>
        <Route path="/" element={<MatchListPage />} />
        <Route path="/matches/new" element={<MatchFormPage />} />
        <Route path="/matches/:id/edit" element={<MatchFormPage />} />
        <Route path="/opponents" element={<OpponentsPage />} />
        <Route path="/courts" element={<CourtsPage />} />
        <Route path="/tags" element={<TagsPage />} />
        <Route path="/ask" element={<AskPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
