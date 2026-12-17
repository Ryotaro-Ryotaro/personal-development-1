import type { ReactNode } from 'react'

import styles from './PageLayout.module.css'

/** 本文の枠。幅は --content-width まで（wide なら --wide-width まで）、スマホでは左右に --space-2 の余白。 */
export function PageLayout({ children, wide = false }: { children: ReactNode; wide?: boolean }) {
  return <main className={wide ? `${styles.main} ${styles.wide}` : styles.main}>{children}</main>
}
