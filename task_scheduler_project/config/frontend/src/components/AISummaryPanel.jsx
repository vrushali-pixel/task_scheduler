import { useAISummary } from '../hooks/useTasks'

export default function AISummaryPanel({ onClose }) {
  const { data, isFetching, refetch } = useAISummary()

  return (
    <div style={s.panel}>
      <div style={s.header}>
        <span style={s.title}>AI Task Summary</span>
        <div style={s.btns}>
          <button style={s.refreshBtn} onClick={() => refetch()} disabled={isFetching}>
            {isFetching ? 'Analyzing...' : '↻ Generate'}
          </button>
          <button style={s.close} onClick={onClose}>✕</button>
        </div>
      </div>

      <div style={s.body}>
        {!data && !isFetching && (
          <p style={s.hint}>Click "Generate" to get an AI analysis of your tasks.</p>
        )}
        {isFetching && (
          <div style={s.loading}>
            <div style={s.spinner} />
            <span>Analyzing your tasks with AI...</span>
          </div>
        )}
        {data?.summary && !isFetching && (
          <pre style={s.summary}>{data.summary}</pre>
        )}
      </div>
    </div>
  )
}

const s = {
  panel:      { background: '#fff', border: '1px solid #e5e7eb', borderRadius: 12, padding: '1.25rem', marginBottom: '1.25rem', boxShadow: '0 2px 8px rgba(0,0,0,0.06)' },
  header:     { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' },
  title:      { fontSize: 15, fontWeight: 700, color: '#0ea5e9' },
  btns:       { display: 'flex', gap: 8 },
  refreshBtn: { padding: '0.4rem 1rem', background: '#0ea5e9', color: '#fff', border: 'none', borderRadius: 8, fontSize: 13, fontWeight: 600, cursor: 'pointer' },
  close:      { padding: '0.4rem 0.7rem', background: 'transparent', border: '1px solid #ddd', borderRadius: 8, fontSize: 14, cursor: 'pointer', color: '#888' },
  body:       { minHeight: 60 },
  hint:       { color: '#aaa', fontSize: 13, textAlign: 'center', padding: '1rem 0' },
  loading:    { display: 'flex', alignItems: 'center', gap: 10, color: '#888', fontSize: 13, padding: '0.5rem 0' },
  spinner:    { width: 16, height: 16, border: '2px solid #e5e7eb', borderTop: '2px solid #0ea5e9', borderRadius: '50%', animation: 'spin 0.8s linear infinite' },
  summary:    { whiteSpace: 'pre-wrap', fontSize: 13, lineHeight: 1.7, color: '#333', fontFamily: 'inherit', margin: 0 },
}