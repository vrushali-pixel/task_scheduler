import { useState, useEffect } from 'react'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import AnalyticsPage from './pages/AnalyticsPage'

export default function App() {
  const [token, setToken]   = useState(() => localStorage.getItem('access_token'))
  const [page, setPage]     = useState('dashboard')

  useEffect(() => {
    if (token) localStorage.setItem('access_token', token)
    else localStorage.removeItem('access_token')
  }, [token])

  const handleLogout = () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    setToken(null)
    setPage('dashboard')
  }

  if (!token) return <LoginPage onLogin={setToken} />
  if (page === 'analytics') return <AnalyticsPage onBack={() => setPage('dashboard')} />
  return <DashboardPage onLogout={handleLogout} onAnalytics={() => setPage('analytics')} />
}