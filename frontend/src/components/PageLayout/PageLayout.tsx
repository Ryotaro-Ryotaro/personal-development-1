import type { ReactNode } from 'react'

import styles from './PageLayout.module.css'

/** 本文の枠。幅は --content-width まで、スマホでは左右に --space-2 の余白。 */
export function PageLayout({ children }: { children: ReactNode }) {
  return <main className={styles.main}>{children}</main>
}
