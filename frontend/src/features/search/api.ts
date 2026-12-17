import { useQuery } from '@tanstack/react-query'

import { api } from '../../api/client'
import type { TopicListPage } from '../../api/types'

export function useSearch(q: string, ordering: string, page: number) {
  const params = new URLSearchParams({ q })
  if (ordering) params.set('ordering', ordering)
  if (page > 1) params.set('page', String(page))
  return useQuery({
    queryKey: ['search', q, ordering, page],
    queryFn: () => api<TopicListPage>(`/search/?${params.toString()}`),
    enabled: q.trim().length > 0,
  })
}
