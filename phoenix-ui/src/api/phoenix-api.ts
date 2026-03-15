import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'

const API_BASE = 'http://localhost:8000'

// Fetcher helper
const fetcher = async (url: string) => {
  const res = await fetch(`${API_BASE}${url}`)
  if (!res.ok) throw new Error('Network response was not ok')
  return res.json()
}

// ── Hooks ─────────────────────────────────────────────────────────────────

export function useSystemMonitor() {
  return useQuery({
    queryKey: ['monitor'],
    queryFn: () => fetcher('/monitor/latest'),
    refetchInterval: 5000,
  })
}

export function useLogs() {
  return useQuery({
    queryKey: ['logs'],
    queryFn: () => fetcher('/logs?limit=50'),
    refetchInterval: 5000,
  })
}

export function useTraces() {
  return useQuery({
    queryKey: ['traces'],
    queryFn: () => fetcher('/traces?limit=15'),
    refetchInterval: 5000,
  })
}

export function useDependencyGraph() {
  return useQuery({
    queryKey: ['graph'],
    queryFn: () => fetcher('/graph'),
    refetchInterval: 10000,
  })
}

export function usePendingApprovals() {
  return useQuery({
    queryKey: ['pending'],
    queryFn: () => fetcher('/monitor/pending'),
    refetchInterval: 5000,
  })
}

export function useApproveFix() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (incidentId: string) => {
      const res = await fetch(`${API_BASE}/monitor/approve/${incidentId}`, { method: 'POST' })
      if (!res.ok) throw new Error('Failed to approve')
      return res.json()
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['monitor'] })
      queryClient.invalidateQueries({ queryKey: ['pending'] })
    },
  })
}

export function useLlmStatus() {
  return useQuery({
    queryKey: ['llm-status'],
    queryFn: () => fetcher('/llm/status'),
    refetchInterval: 10000,
  })
}

export function useChaosTypes() {
  return useQuery({
    queryKey: ['chaos-types'],
    queryFn: () => fetcher('/chaos/types'),
    staleTime: Infinity,
  })
}

export function useRunChaos() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (experimentId: string) => {
      const res = await fetch(`${API_BASE}/chaos/run/${experimentId}?duration=15`)
      if (!res.ok) throw new Error('Chaos launch failed')
      return res.json()
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['monitor'] })
    }
  })
}
