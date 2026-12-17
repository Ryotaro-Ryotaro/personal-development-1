import { useQuery } from '@tanstack/react-query'

import { api } from '../../api/client'
import type { Comment, Reply } from '../../api/types'

export function commentsKey(topicId: number) {
  return ['comments', topicId]
}

export function useComments(topicId: number) {
  return useQuery({
    queryKey: commentsKey(topicId),
    queryFn: () => api<Comment[]>(`/topics/${topicId}/comments/`),
  })
}

export function postComment(topicId: number, body: string, parent?: number) {
  return api<Reply>(`/topics/${topicId}/comments/`, {
    method: 'POST',
    body: parent ? { body, parent } : { body },
  })
}

export function editComment(id: number, body: string) {
  return api<Reply>(`/comments/${id}/`, { method: 'PATCH', body: { body } })
}

export function deleteComment(id: number) {
  return api<void>(`/comments/${id}/`, { method: 'DELETE' })
}
