import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import client from '../api/axiosClient'

export const useTasks = (filters = {}) => {
  const params = new URLSearchParams()
  if (filters.category) params.append('category', filters.category)
  if (filters.priority) params.append('priority', filters.priority)
  if (filters.status) params.append('status', filters.status)

  return useQuery({
    queryKey: ['tasks', filters],
    queryFn: () => client.get(`/tasks/?${params}`).then(r => r.data.results),  // paginated: first 50, newest first
    // No refetchInterval — WebSocket handles real-time updates
    staleTime: 30000,
  })
}

export const useStats = () =>
  useQuery({
    queryKey: ['stats'],
    queryFn: () => client.get('/tasks/stats/').then(r => r.data),
    staleTime: 10000,
  })

export const useCategories = () =>
  useQuery({
    queryKey: ['categories'],
    queryFn: () => client.get('/categories/').then(r => r.data),
  })

export const useCreateTask = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: data => client.post('/tasks/', data).then(r => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['tasks'] }),
  })
}

export const useDeleteTask = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: id => client.delete(`/tasks/${id}/`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['tasks'] })
      qc.invalidateQueries({ queryKey: ['stats'] })
    },
  })
}

export const useCreateCategory = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: data => client.post('/categories/', data).then(r => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['categories'] }),
  })
}

export const useAISummary = () =>
  useQuery({
    queryKey: ['ai-summary'],
    queryFn: () => client.get('/tasks/summary/').then(r => r.data),
    enabled: false,
    retry: false,
  })