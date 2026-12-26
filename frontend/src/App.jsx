import { Navigate, Route, Routes } from 'react-router-dom'
import RequireAuth from './components/RequireAuth'
import AuthPage from './pages/AuthPage'
import CourtsPage from './pages/CourtsPage'
import HomePage from './pages/HomePage'
import OpponentsPage from './pages/OpponentsPage'
import TagsPage from './pages/TagsPage'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage />} />
      <Route element={<RequireAuth />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/opponents" element={<OpponentsPage />} />
        <Route path="/courts" element={<CourtsPage />} />
        <Route path="/tags" element={<TagsPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
