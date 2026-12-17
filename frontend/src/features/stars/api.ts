import { useQuery } from '@tanstack/react-query'

import { api } from '../../api/client'
import type { TopicListPage } from '../../api/types'

export function useStars(ordering: string, page: number) {
  const params = new URLSearchParams()
  if (ordering) params.set('ordering', ordering)
  if (page > 1) params.set('page', String(page))
  const query = params.toString()
  return useQuery({
    queryKey: ['stars', ordering, page],
    queryFn: () => api<TopicListPage>(`/stars/${query ? `?${query}` : ''}`),
  })
}
