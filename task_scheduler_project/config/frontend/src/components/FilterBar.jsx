import { useCategories } from '../hooks/useTasks'

export default function FilterBar({ filters, onChange }) {
  const { data: categories = [] } = useCategories()

  const set = (key, val) => onChange(prev => ({ ...prev, [key]: val || undefined }))

  return (
    <div style={s.row}>
      <select style={s.select} value={filters.priority || ''} onChange={e => set('priority', e.target.value)}>
        <option value=''>All priorities</option>
        <option value='high'>🔴 High</option>
        <option value='medium'>🟡 Medium</option>
        <option value='low'>🟢 Low</option>
      </select>

      <select style={s.select} value={filters.category || ''} onChange={e => set('category', e.target.value)}>
        <option value=''>All categories</option>
        {categories.map(c => (
          <option key={c.id} value={c.id}>{c.name}</option>
        ))}
      </select>

      {(filters.priority || filters.category) && (
        <button style={s.clear} onClick={() => onChange({})}>✕ Clear filters</button>
      )}
    </div>
  )
}

const s = {
  row:    { display: 'flex', gap: 10, marginBottom: '1.25rem', alignItems: 'center' },
  select: { padding: '0.45rem 0.75rem', border: '1px solid #ddd', borderRadius: 8, fontSize: 13, background: '#fff', cursor: 'pointer' },
  clear:  { padding: '0.45rem 0.9rem', background: 'transparent', border: '1px solid #ddd', borderRadius: 8, fontSize: 13, color: '#666', cursor: 'pointer' },
}