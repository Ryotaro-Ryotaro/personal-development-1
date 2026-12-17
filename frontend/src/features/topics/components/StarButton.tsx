import { useMutation, useQueryClient } from '@tanstack/react-query'

import { api } from '../../../api/client'
import type { StarState, TopicDetail } from '../../../api/types'
import { Icon } from '../../../components/Icon/Icon'
import styles from './StarButton.module.css'

/** スターを付ける・外すボタン。押した瞬間に見た目を変え、失敗したら元に戻す。 */
export function StarButton({ topic }: { topic: TopicDetail }) {
  const queryClient = useQueryClient()
  const key = ['topic', String(topic.id)]

  const mutation = useMutation({
    mutationFn: (star: boolean) =>
      api<StarState>(`/topics/${topic.id}/star/`, { method: star ? 'PUT' : 'DELETE' }),
    onMutate: async (star) => {
      await queryClient.cancelQueries({ queryKey: key })
      const previous = queryClient.getQueryData<TopicDetail>(key)
      if (previous) {
        queryClient.setQueryData<TopicDetail>(key, {
          ...previous,
          starred: star,
          star_count: previous.star_count + (star ? 1 : -1),
        })
      }
      return { previous }
    },
    onError: (_error, _star, context) => {
      if (context?.previous) queryClient.setQueryData(key, context.previous)
    },
    onSuccess: (state) => {
      const current = queryClient.getQueryData<TopicDetail>(key)
      if (current) queryClient.setQueryData<TopicDetail>(key, { ...current, ...state })
      void queryClient.invalidateQueries({ queryKey: ['stars'] })
      void queryClient.invalidateQueries({ queryKey: ['unit'] })
    },
  })

  return (
    <button
      type="button"
      className={styles.button}
      aria-pressed={topic.starred}
      aria-label={topic.starred ? 'スターを外す' : 'スターを付ける'}
      disabled={mutation.isPending}
      onClick={() => mutation.mutate(!topic.starred)}
    >
      <Icon name={topic.starred ? 'star_fill' : 'star'} />
      <span>{topic.star_count}</span>
    </button>
  )
}
