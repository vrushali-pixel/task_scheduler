import { useState } from 'react'
import TaskBoard from '../components/TaskBoard'
import CreateTaskModal from '../components/CreateTaskModal'
import AISummaryPanel from '../components/AISummaryPanel'
import StatsBar from '../components/StatsBar'
import FilterBar from '../components/FilterBar'
import { useTaskWebSocket } from '../hooks/useWebSocket'

export default function DashboardPage({ onLogout, onAnalytics }) {
  const [showModal, setShowModal] = useState(false)
  const [showAI,    setShowAI]    = useState(false)
  const [filters,   setFilters]   = useState({})

  useTaskWebSocket()

  return (
    <div style={s.wrapper}>
      <header style={s.header}>
        <div style={s.left}>
          <h1 style={s.title}>Task Scheduler</h1>
          <span style={s.wsBadge}>Live</span>
        </div>
        <div style={s.actions}>
          <button style={s.analyticsBtn} onClick={onAnalytics}>Analytics</button>
          <button style={s.aiBtn}        onClick={() => setShowAI(v => !v)}>AI Summary</button>
          <button style={s.createBtn}    onClick={() => setShowModal(true)}>+ New Task</button>
          <button style={s.logoutBtn}    onClick={onLogout}>Logout</button>
        </div>
      </header>

      <main style={s.main}>
        <StatsBar />
        <FilterBar filters={filters} onChange={setFilters} />
        {showAI && <AISummaryPanel onClose={() => setShowAI(false)} />}
        <TaskBoard filters={filters} />
      </main>

      {showModal && <CreateTaskModal onClose={() => setShowModal(false)} />}
    </div>
  )
}

const s = {
  wrapper:      { minHeight: '100vh', background: '#f0f2f5' },
  header:       { display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '1rem 2rem', background: '#fff', borderBottom: '1px solid #e5e7eb', boxShadow: '0 1px 4px rgba(0,0,0,0.06)' },
  left:         { display: 'flex', alignItems: 'center', gap: 10 },
  title:        { fontSize: 20, fontWeight: 700 },
  wsBadge:      { fontSize: 11, fontWeight: 600, background: '#dcfce7', color: '#166534', borderRadius: 999, padding: '2px 8px' },
  actions:      { display: 'flex', gap: 10 },
  analyticsBtn: { padding: '0.5rem 1.2rem', background: '#7c3aed', color: '#fff', border: 'none', borderRadius: 8, fontWeight: 600, fontSize: 14, cursor: 'pointer' },
  aiBtn:        { padding: '0.5rem 1.2rem', background: '#0ea5e9', color: '#fff', border: 'none', borderRadius: 8, fontWeight: 600, fontSize: 14, cursor: 'pointer' },
  createBtn:    { padding: '0.5rem 1.2rem', background: '#4f46e5', color: '#fff', border: 'none', borderRadius: 8, fontWeight: 600, fontSize: 14, cursor: 'pointer' },
  logoutBtn:    { padding: '0.5rem 1rem',  background: 'transparent', color: '#666', border: '1px solid #ddd', borderRadius: 8, fontSize: 14, cursor: 'pointer' },
  main:         { padding: '1.5rem 2rem' },
}