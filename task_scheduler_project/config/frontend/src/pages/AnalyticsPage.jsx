import { useStats, useTasks } from '../hooks/useTasks'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, BarChart, Bar, Legend,
} from 'recharts'
import { format, subDays, parseISO } from 'date-fns'

const STATUS_COLORS = {
  completed: '#10b981',
  failed:    '#ef4444',
  pending:   '#f59e0b',
  running:   '#3b82f6',
}

const PRIORITY_COLORS = {
  high:   '#ef4444',
  medium: '#f59e0b',
  low:    '#10b981',
}

function buildTimelineData(tasks) {
  const days = {}
  for (let i = 6; i >= 0; i--) {
    const d = format(subDays(new Date(), i), 'MMM dd')
    days[d] = { date: d, completed: 0, failed: 0 }
  }
  tasks.forEach(t => {
    if (!t.executed_at) return
    const d = format(parseISO(t.executed_at), 'MMM dd')
    if (!days[d]) return
    if (t.status === 'completed') days[d].completed++
    if (t.status === 'failed')    days[d].failed++
  })
  return Object.values(days)
}

export default function AnalyticsPage({ onBack }) {
  const { data: stats } = useStats()
  const { data: tasks = [] } = useTasks()

  const timelineData = buildTimelineData(tasks)

  const statusData = stats ? [
    { name: 'Completed', value: stats.completed, color: STATUS_COLORS.completed },
    { name: 'Failed',    value: stats.failed,    color: STATUS_COLORS.failed },
    { name: 'Pending',   value: stats.pending,   color: STATUS_COLORS.pending },
    { name: 'Running',   value: stats.running,   color: STATUS_COLORS.running },
  ].filter(d => d.value > 0) : []

  const priorityData = stats ? [
    { name: 'High',   count: stats.high,   fill: PRIORITY_COLORS.high },
    { name: 'Medium', count: stats.medium, fill: PRIORITY_COLORS.medium },
    { name: 'Low',    count: stats.low,    fill: PRIORITY_COLORS.low },
  ] : []

  const successRate = stats && stats.total > 0
    ? Math.round((stats.completed / stats.total) * 100)
    : 0

  return (
    <div style={s.wrapper}>
      <header style={s.header}>
        <button style={s.back} onClick={onBack}>← Back</button>
        <h1 style={s.title}>Analytics</h1>
      </header>

      <main style={s.main}>

        {/* Summary cards */}
        <div style={s.cards}>
          {[
            { label: 'Total tasks',    value: stats?.total     ?? 0, color: '#6366f1' },
            { label: 'Completed',      value: stats?.completed ?? 0, color: '#10b981' },
            { label: 'Failed',         value: stats?.failed    ?? 0, color: '#ef4444' },
            { label: 'Success rate',   value: `${successRate}%`,     color: '#0ea5e9' },
          ].map(({ label, value, color }) => (
            <div key={label} style={s.card}>
              <span style={{ ...s.cardNum, color }}>{value}</span>
              <span style={s.cardLabel}>{label}</span>
            </div>
          ))}
        </div>

        {/* Timeline chart */}
        <div style={s.chartBox}>
          <h2 style={s.chartTitle}>Task completions — last 7 days</h2>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={timelineData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="date" tick={{ fontSize: 12 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="completed" stroke="#10b981" strokeWidth={2} dot={{ r: 4 }} name="Completed" />
              <Line type="monotone" dataKey="failed"    stroke="#ef4444" strokeWidth={2} dot={{ r: 4 }} name="Failed" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div style={s.row}>
          {/* Status pie chart */}
          <div style={{ ...s.chartBox, flex: 1 }}>
            <h2 style={s.chartTitle}>Status breakdown</h2>
            {statusData.length === 0
              ? <p style={s.empty}>No tasks yet</p>
              : (
                <ResponsiveContainer width="100%" height={220}>
                  <PieChart>
                    <Pie data={statusData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}>
                      {statusData.map((entry, i) => (
                        <Cell key={i} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              )
            }
          </div>

          {/* Priority bar chart */}
          <div style={{ ...s.chartBox, flex: 1 }}>
            <h2 style={s.chartTitle}>Priority distribution</h2>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={priorityData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" name="Tasks" radius={[4, 4, 0, 0]}>
                  {priorityData.map((entry, i) => (
                    <Cell key={i} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

      </main>
    </div>
  )
}

const s = {
  wrapper:    { minHeight: '100vh', background: '#f0f2f5' },
  header:     { display: 'flex', alignItems: 'center', gap: 16, padding: '1rem 2rem', background: '#fff', borderBottom: '1px solid #e5e7eb' },
  back:       { background: 'none', border: 'none', fontSize: 14, color: '#6366f1', cursor: 'pointer', fontWeight: 600 },
  title:      { fontSize: 20, fontWeight: 700 },
  main:       { padding: '1.5rem 2rem' },
  cards:      { display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12, marginBottom: '1.5rem' },
  card:       { background: '#fff', border: '1px solid #e5e7eb', borderRadius: 10, padding: '1rem', display: 'flex', flexDirection: 'column', alignItems: 'center' },
  cardNum:    { fontSize: 28, fontWeight: 700 },
  cardLabel:  { fontSize: 12, color: '#888', marginTop: 4 },
  chartBox:   { background: '#fff', border: '1px solid #e5e7eb', borderRadius: 12, padding: '1.25rem', marginBottom: '1.25rem' },
  chartTitle: { fontSize: 15, fontWeight: 600, marginBottom: '1rem', color: '#333' },
  row:        { display: 'flex', gap: '1.25rem' },
  empty:      { textAlign: 'center', color: '#bbb', padding: '2rem 0' },
}