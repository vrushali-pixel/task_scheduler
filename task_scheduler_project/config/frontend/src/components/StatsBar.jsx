import { useStats } from '../hooks/useTasks'

const STAT_ITEMS = [
  { key: 'total',     label: 'Total',     color: '#6366f1' },
  { key: 'pending',   label: 'Pending',   color: '#f59e0b' },
  { key: 'running',   label: 'Running',   color: '#3b82f6' },
  { key: 'completed', label: 'Completed', color: '#10b981' },
  { key: 'failed',    label: 'Failed',    color: '#ef4444' },
]

export default function StatsBar() {
  const { data: stats } = useStats()
  if (!stats) return null

  return (
    <div style={s.row}>
      {STAT_ITEMS.map(({ key, label, color }) => (
        <div key={key} style={s.card}>
          <span style={{ ...s.num, color }}>{stats[key] ?? 0}</span>
          <span style={s.label}>{label}</span>
        </div>
      ))}
      <div style={s.card}>
        <span style={{ ...s.num, color: '#ef4444' }}>🔴 {stats.high ?? 0}</span>
        <span style={s.label}>High priority</span>
      </div>
    </div>
  )
}

const s = {
  row:   { display: 'flex', gap: 12, marginBottom: '1.25rem', flexWrap: 'wrap' },
  card:  { background: '#fff', border: '1px solid #e5e7eb', borderRadius: 10, padding: '0.75rem 1.25rem', display: 'flex', flexDirection: 'column', alignItems: 'center', minWidth: 90 },
  num:   { fontSize: 24, fontWeight: 700 },
  label: { fontSize: 12, color: '#888', marginTop: 2 },
}