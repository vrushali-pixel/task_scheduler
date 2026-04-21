import { useDeleteTask } from '../hooks/useTasks'

const PRIORITY_BADGE = {
  high:   { label: '🔴 High',   bg: '#fee2e2', color: '#991b1b' },
  medium: { label: '🟡 Medium', bg: '#fef9c3', color: '#854d0e' },
  low:    { label: '🟢 Low',    bg: '#dcfce7', color: '#166534' },
}

export default function TaskCard({ task }) {
  const { mutate: deleteTask } = useDeleteTask()
  const badge = PRIORITY_BADGE[task.priority] || PRIORITY_BADGE.medium
  const fmt   = dt => dt ? new Date(dt).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }) : '—'

  return (
    <div style={s.card}>
      <div style={s.header}>
        <span style={s.title}>{task.title}</span>
        <button style={s.del} onClick={() => deleteTask(task.id)} title='Delete'>×</button>
      </div>

      <div style={s.badges}>
        <span style={{ ...s.badge, background: badge.bg, color: badge.color }}>{badge.label}</span>
        {task.category_name && (
          <span style={{ ...s.badge, background: task.category_color + '22', color: task.category_color }}>
            {task.category_name}
          </span>
        )}
        {task.email_notify && (
          <span style={{ ...s.badge, background: '#e0f2fe', color: '#0369a1' }}>📧</span>
        )}
      </div>

      <p style={s.meta}>Scheduled: {fmt(task.scheduled_time)}</p>
      {task.executed_at && <p style={s.meta}>Executed: {fmt(task.executed_at)}</p>}
      {task.retry_count > 0 && (
        <span style={s.retry}>↺ {task.retry_count} retr{task.retry_count === 1 ? 'y' : 'ies'}</span>
      )}
    </div>
  )
}

const s = {
  card:   { background: '#fff', border: '1px solid #e5e7eb', borderRadius: 10, padding: '0.85rem', marginBottom: '0.6rem', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' },
  header: { display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 6 },
  title:  { fontWeight: 600, fontSize: 14, flex: 1, paddingRight: 8 },
  del:    { background: 'none', border: 'none', color: '#bbb', fontSize: 18, lineHeight: 1, padding: 0, cursor: 'pointer' },
  badges: { display: 'flex', gap: 5, flexWrap: 'wrap', marginBottom: 6 },
  badge:  { fontSize: 11, fontWeight: 500, borderRadius: 4, padding: '2px 6px' },
  meta:   { fontSize: 12, color: '#888', marginBottom: 2 },
  retry:  { display: 'inline-block', marginTop: 4, fontSize: 11, color: '#ef4444', background: '#fee2e2', borderRadius: 4, padding: '2px 6px' },
}