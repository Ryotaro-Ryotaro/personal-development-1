import { useQuery } from '@tanstack/react-query'

import { api } from '../../api/client'
import type { TopicDetail } from '../../api/types'

export function useTopic(id: string) {
  return useQuery({ queryKey: ['topic', id], queryFn: () => api<TopicDetail>(`/topics/${id}/`) })
}
