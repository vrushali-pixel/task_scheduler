import { useState } from 'react'
import { useCreateTask, useCategories } from '../hooks/useTasks'

export default function CreateTaskModal({ onClose }) {
  const [form, setForm] = useState({ title: '', scheduled_time: '', priority: 'medium', category: '', email_notify: false })
  const [error, setError] = useState('')
  const { data: categories = [] } = useCategories()
  const { mutate: createTask, isPending } = useCreateTask()

  const set = (k, v) => setForm(p => ({ ...p, [k]: v }))

  const handleSubmit = e => {
    e.preventDefault()
    setError('')
    if (!form.title.trim())    return setError('Title is required')
    if (!form.scheduled_time)  return setError('Scheduled time is required')

    const payload = {
      title:          form.title.trim(),
      scheduled_time: new Date(form.scheduled_time).toISOString(),
      priority:       form.priority,
      email_notify:   form.email_notify,
    }
    if (form.category) payload.category = form.category

    createTask(payload, {
      onSuccess: () => onClose(),
      onError:   err => setError(err.response?.data?.scheduled_time?.[0] || 'Failed to create task'),
    })
  }

  const minDateTime = new Date(Date.now() + 60_000).toISOString().slice(0, 16)

  return (
    <div style={s.overlay} onClick={onClose}>
      <div style={s.modal} onClick={e => e.stopPropagation()}>
        <div style={s.header}>
          <h2 style={s.title}>New Task</h2>
          <button style={s.close} onClick={onClose}>×</button>
        </div>

        <form onSubmit={handleSubmit} style={s.form}>
          <label style={s.label}>Title</label>
          <input style={s.input} value={form.title} onChange={e => set('title', e.target.value)} placeholder='e.g. Send weekly report' autoFocus />

          <label style={s.label}>Scheduled time</label>
          <input style={s.input} type='datetime-local' min={minDateTime} value={form.scheduled_time} onChange={e => set('scheduled_time', e.target.value)} />

          <label style={s.label}>Priority</label>
          <select style={s.input} value={form.priority} onChange={e => set('priority', e.target.value)}>
            <option value='high'>🔴 High</option>
            <option value='medium'>🟡 Medium</option>
            <option value='low'>🟢 Low</option>
          </select>

          <label style={s.label}>Category (optional)</label>
          <select style={s.input} value={form.category} onChange={e => set('category', e.target.value)}>
            <option value=''>No category</option>
            {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>

          <label style={{ ...s.label, display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer' }}>
            <input type='checkbox' checked={form.email_notify} onChange={e => set('email_notify', e.target.checked)} />
            Email me when this task completes or fails
          </label>

          {error && <p style={s.error}>{error}</p>}

          <div style={s.footer}>
            <button type='button' style={s.cancelBtn} onClick={onClose}>Cancel</button>
            <button type='submit' style={s.submitBtn} disabled={isPending}>
              {isPending ? 'Scheduling...' : 'Schedule Task'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

const s = {
  overlay:   { position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.4)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 100 },
  modal:     { background: '#fff', borderRadius: 14, padding: '2rem', width: 440, boxShadow: '0 8px 40px rgba(0,0,0,0.15)', maxHeight: '90vh', overflowY: 'auto' },
  header:    { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' },
  title:     { fontSize: 18, fontWeight: 700 },
  close:     { background: 'none', border: 'none', fontSize: 22, color: '#aaa', cursor: 'pointer' },
  form:      { display: 'flex', flexDirection: 'column', gap: 10 },
  label:     { fontSize: 13, fontWeight: 600, color: '#444' },
  input:     { padding: '0.6rem 0.8rem', border: '1px solid #ddd', borderRadius: 8, fontSize: 14, width: '100%' },
  error:     { color: '#ef4444', fontSize: 13 },
  footer:    { display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 8 },
  cancelBtn: { padding: '0.55rem 1.2rem', background: 'transparent', border: '1px solid #ddd', borderRadius: 8, fontSize: 14, cursor: 'pointer' },
  submitBtn: { padding: '0.55rem 1.2rem', background: '#4f46e5', color: '#fff', border: 'none', borderRadius: 8, fontSize: 14, fontWeight: 600, cursor: 'pointer' },
}