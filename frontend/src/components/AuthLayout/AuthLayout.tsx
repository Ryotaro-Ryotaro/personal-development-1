import type { ReactNode } from 'react'

import styles from './AuthLayout.module.css'

/** ログインやパスワード設定など、ログイン前の画面の枠。 */
export function AuthLayout({ title, children }: { title: string; children: ReactNode }) {
  return (
    <main className={styles.page}>
      <p className={styles.brand}>Studia</p>
      <h1 className={styles.title}>{title}</h1>
      {children}
    </main>
  )
}
