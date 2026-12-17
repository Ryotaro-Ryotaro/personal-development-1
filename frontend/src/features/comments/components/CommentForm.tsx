import { useState, type FormEvent } from 'react'

import { ApiError } from '../../../api/client'
import { Button } from '../../../components/Button/Button'
import { FormMessage } from '../../../components/FormMessage/FormMessage'
import { TextArea } from '../../../components/TextArea/TextArea'
import styles from './Comments.module.css'

const MAX = 2000

type Props = {
  label: string
  submitLabel: string
  initial?: string
  onSubmit: (body: string) => Promise<unknown>
  onCancel?: () => void
}

/** コメント・返信・編集で使う入力欄。本文はプレーンテキスト（Markdown や数式は使えない）。 */
export function CommentForm({ label, submitLabel, initial = '', onSubmit, onCancel }: Props) {
  const [body, setBody] = useState(initial)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (!body.trim()) return setError('コメントを入力してください。')
    if (body.length > MAX) return setError(`コメントは ${MAX} 文字までです。`)
    setBusy(true)
    setError(null)
    try {
      await onSubmit(body)
      setBody('')
    } catch (e) {
      if (e instanceof ApiError && e.status === 429) {
        setError('短い時間に書き込みすぎです。少し待ってからもう一度試してください。')
      } else {
        setError(
          e instanceof ApiError ? (e.fieldErrors().body ?? e.message) : '通信に失敗しました。',
        )
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className={styles.form} onSubmit={submit} noValidate>
      <TextArea
        label={label}
        rows={3}
        value={body}
        hint={`${body.length} / ${MAX} 文字`}
        onChange={(e) => setBody(e.target.value)}
      />
      {error && <FormMessage>{error}</FormMessage>}
      <div className={styles.formActions}>
        <Button type="submit" variant="secondary" disabled={busy}>
          {submitLabel}
        </Button>
        {onCancel && (
          <Button variant="text" onClick={onCancel}>
            やめる
          </Button>
        )}
      </div>
    </form>
  )
}
