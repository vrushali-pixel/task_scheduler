import { useTasks } from '../hooks/useTasks'
import TaskCard from './TaskCard'

const COLUMNS = [
  { key: 'pending',   label: 'Pending',   color: '#f59e0b', bg: '#fffbeb' },
  { key: 'running',   label: 'Running',   color: '#3b82f6', bg: '#eff6ff' },
  { key: 'completed', label: 'Completed', color: '#10b981', bg: '#f0fdf4' },
  { key: 'failed',    label: 'Failed',    color: '#ef4444', bg: '#fef2f2' },
]

export default function TaskBoard({ filters = {} }) {
  const { data: tasks = [], isLoading, isError } = useTasks(filters)

  if (isLoading) return <p style={{ textAlign: 'center', color: '#888', padding: '2rem' }}>Loading tasks...</p>
  if (isError)   return <p style={{ textAlign: 'center', color: '#ef4444', padding: '2rem' }}>Failed to load tasks.</p>

  return (
    <div style={s.grid}>
      {COLUMNS.map(({ key, label, color, bg }) => {
        const col = tasks.filter(t => t.status === key || (key === 'pending' && t.status === 'queued'))  // queued = picked up, about to run
        return (
          <div key={key} style={{ ...s.column, background: bg }}>
            <div style={s.colHeader}>
              <span style={{ ...s.dot, background: color }} />
              <span style={{ fontWeight: 700, color }}>{label}</span>
              <span style={s.count}>{col.length}</span>
            </div>
            {col.length === 0
              ? <p style={s.empty}>No tasks</p>
              : col.map(t => <TaskCard key={t.id} task={t} />)
            }
          </div>
        )
      })}
    </div>
  )
}

const s = {
  grid:      { display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1.25rem' },
  column:    { borderRadius: 12, padding: '1rem', minHeight: 400, border: '1px solid #e5e7eb' },
  colHeader: { display: 'flex', alignItems: 'center', gap: 8, marginBottom: '1rem', paddingBottom: '0.75rem', borderBottom: '1px solid #e5e7eb' },
  dot:       { width: 10, height: 10, borderRadius: '50%', flexShrink: 0 },
  count:     { marginLeft: 'auto', background: '#e5e7eb', borderRadius: 999, padding: '0 8px', fontSize: 12, fontWeight: 700, color: '#555' },
  empty:     { textAlign: 'center', color: '#bbb', fontSize: 13, marginTop: '2rem' },
}