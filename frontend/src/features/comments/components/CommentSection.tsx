import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { LoadState } from '../../../components/LoadState/LoadState'
import { commentsKey, deleteComment, editComment, postComment, useComments } from '../api'
import { CommentForm } from './CommentForm'
import { CommentItem } from './CommentItem'
import styles from './Comments.module.css'

/** テーマのページの下のコメント。ログインした全員が読み書きでき、返信は 1 段だけ。 */
export function CommentSection({ topicId }: { topicId: number }) {
  const queryClient = useQueryClient()
  const { data: comments, error } = useComments(topicId)
  const [replyTo, setReplyTo] = useState<number | null>(null)
  const refresh = () => queryClient.invalidateQueries({ queryKey: commentsKey(topicId) })

  const count =
    comments?.reduce(
      (sum, c) => sum + (c.is_deleted ? 0 : 1) + c.replies.filter((r) => !r.is_deleted).length,
      0,
    ) ?? 0

  const itemHandlers = (id: number) => ({
    onEdit: async (body: string) => {
      await editComment(id, body)
      await refresh()
    },
    onDelete: async () => {
      await deleteComment(id)
      await refresh()
    },
  })

  return (
    <section className={styles.section} aria-labelledby="comments-heading">
      <h2 id="comments-heading" className={styles.heading}>
        コメント {count > 0 && <span className={styles.count}>{count}</span>}
      </h2>
      <p className={styles.note}>
        誤りや分かりにくい所を見つけたら書いてください。管理者に知らせが届きます。
      </p>
      {!comments ? (
        <LoadState error={error} />
      ) : (
        <ol className={styles.threads}>
          {comments.map((comment) => (
            <li key={comment.id} className={styles.thread}>
              <CommentItem
                comment={comment}
                {...itemHandlers(comment.id)}
                onReply={() => setReplyTo(comment.id)}
              />
              {(comment.replies.length > 0 || replyTo === comment.id) && (
                <ol className={styles.replies}>
                  {comment.replies.map((reply) => (
                    <li key={reply.id}>
                      <CommentItem
                        comment={reply}
                        {...itemHandlers(reply.id)}
                        onReply={() => setReplyTo(comment.id)}
                      />
                    </li>
                  ))}
                  {replyTo === comment.id && (
                    <li>
                      <CommentForm
                        label="返信"
                        submitLabel="返信する"
                        onSubmit={async (body) => {
                          await postComment(topicId, body, comment.id)
                          setReplyTo(null)
                          await refresh()
                        }}
                        onCancel={() => setReplyTo(null)}
                      />
                    </li>
                  )}
                </ol>
              )}
            </li>
          ))}
        </ol>
      )}
      <CommentForm
        label="コメントを書く"
        submitLabel="送信"
        onSubmit={async (body) => {
          await postComment(topicId, body)
          await refresh()
        }}
      />
    </section>
  )
}
