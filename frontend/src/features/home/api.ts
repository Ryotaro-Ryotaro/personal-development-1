import { useQuery } from '@tanstack/react-query'

import { api } from '../../api/client'
import type { Field, Subject } from '../../api/types'

export type SubjectFilter = { year: string; field: string }

export function useFields() {
  return useQuery({ queryKey: ['fields'], queryFn: () => api<Field[]>('/fields/') })
}

export function useSubjects({ year, field }: SubjectFilter) {
  const params = new URLSearchParams()
  if (year) params.set('year_level', year)
  if (field) params.set('field', field)
  const query = params.toString()
  return useQuery({
    queryKey: ['subjects', { year, field }],
    queryFn: () => api<Subject[]>(`/subjects/${query ? `?${query}` : ''}`),
  })
}
