import { useQuery } from '@tanstack/react-query'

import { api } from '../../api/client'
import type { Field, NewsItem, Subject } from '../../api/types'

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

/**
 * 新着。呼ぶとサーバーの「前回ホームを見た時刻」が今になるので、
 * 結果は再読み込みするまで覚えておき、画面の行き来やフォーカスでは取り直さない。
 */
export function useNews() {
  return useQuery({
    queryKey: ['news'],
    queryFn: () => api<NewsItem[]>('/home/news/'),
    staleTime: Infinity,
    gcTime: Infinity,
    refetchOnMount: false,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
    retry: false,
  })
}
