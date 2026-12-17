import type { ReactNode } from 'react'

import styles from './FormMessage.module.css'

/** フォーム全体へのお知らせ（エラーや完了）。読み上げソフトにも伝わるように role を付ける。 */
export function FormMessage({
  kind = 'error',
  children,
}: {
  kind?: 'error' | 'info'
  children: ReactNode
}) {
  return (
    <p
      className={kind === 'error' ? styles.error : styles.info}
      role={kind === 'error' ? 'alert' : 'status'}
    >
      {children}
    </p>
  )
}
