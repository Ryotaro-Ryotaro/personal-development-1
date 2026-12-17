import { useState } from 'react'

import type { Reply } from '../../../api/types'
import { Button } from '../../../components/Button/Button'
import { formatDateTime } from '../../../lib/date'
import { CommentForm } from './CommentForm'
import styles from './Comments.module.css'

type Props = {
  comment: Reply
  onEdit: (body: string) => Promise<unknown>
  onDelete: () => Promise<unknown>
  onReply?: () => void
}

/** コメント 1 件。本文はテキストとして出し、HTML として解釈しない（改行はそのまま）。 */
export function CommentItem({ comment, onEdit, onDelete, onReply }: Props) {
  const [editing, setEditing] = useState(false)

  if (comment.is_deleted) {
    return <p className={styles.deleted}>削除されたコメント</p>
  }

  return (
    <article className={styles.comment}>
      <p className={styles.meta}>
        <span className={styles.author}>{comment.author_name ?? '退会したユーザー'}</span>
        <time dateTime={comment.created_at}>{formatDateTime(comment.created_at)}</time>
        {comment.edited_at && <span>編集済み</span>}
      </p>
      {editing ? (
        <CommentForm
          label="コメントを編集"
          submitLabel="保存"
          initial={comment.body ?? ''}
          onSubmit={async (body) => {
            await onEdit(body)
            setEditing(false)
          }}
          onCancel={() => setEditing(false)}
        />
      ) : (
        <p className={styles.body}>{comment.body}</p>
      )}
      {!editing && (
        <div className={styles.actions}>
          {onReply && (
            <Button variant="text" onClick={onReply}>
              返信
            </Button>
          )}
          {comment.is_mine && (
            <Button variant="text" onClick={() => setEditing(true)}>
              編集
            </Button>
          )}
          {comment.can_delete && (
            <Button
              variant="text"
              onClick={() => {
                if (window.confirm('このコメントを削除します。元に戻せません。')) void onDelete()
              }}
            >
              削除
            </Button>
          )}
        </div>
      )}
    </article>
  )
}
