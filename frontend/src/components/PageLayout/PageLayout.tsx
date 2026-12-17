import type { ReactNode } from 'react'

import styles from './PageLayout.module.css'

/** ログイン後の画面の本文の枠。ヘッダーなどは #21 で足す。 */
export function PageLayout({ children }: { children: ReactNode }) {
  return <main className={styles.main}>{children}</main>
}
