import type { ReactNode } from 'react'

import styles from './PageTitle.module.css'

/** ページのタイトル（1 ページに 1 つだけ）。 */
export function PageTitle({ children }: { children: ReactNode }) {
  return <h1 className={styles.title}>{children}</h1>
}
