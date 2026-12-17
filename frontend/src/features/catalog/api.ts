import { useQuery } from '@tanstack/react-query'

import { api } from '../../api/client'
import type { SubjectDetail, UnitDetail } from '../../api/types'

export function useSubject(id: string) {
  return useQuery({
    queryKey: ['subject', id],
    queryFn: () => api<SubjectDetail>(`/subjects/${id}/`),
  })
}

export function useUnit(id: string, ordering: '' | 'stars' = '') {
  return useQuery({
    queryKey: ['unit', id, ordering],
    queryFn: () => api<UnitDetail>(`/units/${id}/${ordering ? `?ordering=${ordering}` : ''}`),
  })
}
