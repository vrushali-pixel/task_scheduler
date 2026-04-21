import { useEffect, useRef } from 'react'
import { useQueryClient } from '@tanstack/react-query'

export const useTaskWebSocket = () => {
  const qc = useQueryClient()
  const ws = useRef(null)
  const reconnectTimer = useRef(null)

  const connect = () => {
    const token = localStorage.getItem('access_token')
    if (!token) return

    const url = `ws://localhost:8000/ws/tasks/?token=${token}`
    ws.current = new WebSocket(url)

    ws.current.onopen = () => {
      console.log('WebSocket connected')
      if (reconnectTimer.current) {
        clearTimeout(reconnectTimer.current)
        reconnectTimer.current = null
      }
    }

    ws.current.onmessage = (e) => {
      const { type, payload } = JSON.parse(e.data)

      if (type === 'task_update') {
        qc.setQueryData(['tasks', {}], (old = []) =>
          old.map(t => t.id === payload.id ? payload : t)
        )
        qc.invalidateQueries({ queryKey: ['stats'] })
      }

      if (type === 'task_created') {
        qc.setQueryData(['tasks', {}], (old = []) => [payload, ...old])
        qc.invalidateQueries({ queryKey: ['stats'] })
      }

      if (type === 'task_deleted') {
        qc.setQueryData(['tasks', {}], (old = []) =>
          old.filter(t => t.id !== payload.id)
        )
        qc.invalidateQueries({ queryKey: ['stats'] })
      }
    }

    ws.current.onclose = () => {
      console.log('WebSocket disconnected — reconnecting in 3s')
      reconnectTimer.current = setTimeout(connect, 3000)
    }

    ws.current.onerror = (err) => {
      console.error('WebSocket error:', err)
      ws.current.close()
    }
  }

  useEffect(() => {
    connect()
    return () => {
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current)
      if (ws.current) ws.current.close()
    }
  }, [])
}