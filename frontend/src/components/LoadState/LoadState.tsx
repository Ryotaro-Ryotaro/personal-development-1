import { ApiError } from '../../api/client'
import { NotFound } from '../NotFound/NotFound'
import styles from './LoadState.module.css'

/** 読み込み中と、読み込みに失敗したときの表示。404 は「ページが見つかりません」。 */
export function LoadState({ error }: { error?: unknown }) {
  if (error instanceof ApiError && error.status === 404) return <NotFound />
  if (error) {
    return (
      <p role="alert" className={styles.text}>
        読み込みに失敗しました。再読み込みしてください。
      </p>
    )
  }
  return (
    <p className={styles.text} aria-live="polite">
      読み込み中…
    </p>
  )
}
