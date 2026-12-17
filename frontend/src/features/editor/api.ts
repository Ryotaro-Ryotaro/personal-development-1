import { useQuery } from '@tanstack/react-query'

import { api } from '../../api/client'
import type { EditorTopic, EditorTopicPage, EditorTopicWrite, UploadedImage } from '../../api/types'

export type StatusFilter = '' | 'draft' | 'published'

export function useEditorTopics(status: StatusFilter, page: number) {
  const params = new URLSearchParams()
  if (status) params.set('status', status)
  if (page > 1) params.set('page', String(page))
  const query = params.toString()
  return useQuery({
    queryKey: ['editor-topics', status, page],
    queryFn: () => api<EditorTopicPage>(`/editor/topics/${query ? `?${query}` : ''}`),
  })
}

export function useEditorTopic(id: string | undefined) {
  return useQuery({
    queryKey: ['editor-topic', id],
    queryFn: () => api<EditorTopic>(`/editor/topics/${id}/`),
    enabled: Boolean(id),
    // 編集中に取り直すと、入力中の内容とずれるので取り直さない
    staleTime: Infinity,
  })
}

export function createTopic(data: EditorTopicWrite) {
  return api<EditorTopic>('/editor/topics/', { method: 'POST', body: data })
}

export function updateTopic(id: number, data: EditorTopicWrite) {
  return api<EditorTopic>(`/editor/topics/${id}/`, { method: 'PUT', body: data })
}

export function deleteTopic(id: number) {
  return api<void>(`/editor/topics/${id}/`, { method: 'DELETE' })
}

export function uploadImage(topicId: number, file: File, alt: string) {
  const form = new FormData()
  form.append('file', file)
  form.append('alt', alt)
  return api<UploadedImage>(`/editor/topics/${topicId}/images/`, { method: 'POST', body: form })
}

export function deleteImage(imageId: number) {
  return api<void>(`/editor/images/${imageId}/`, { method: 'DELETE' })
}
