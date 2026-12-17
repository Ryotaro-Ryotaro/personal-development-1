import type { ElementType, ReactNode } from 'react'

import styles from './VisuallyHidden.module.css'

/** 画面には出さず、読み上げソフトにだけ伝える文字。 */
export function VisuallyHidden({
  as: Tag = 'span',
  children,
}: {
  as?: ElementType
  children: ReactNode
}) {
  return <Tag className={styles.hidden}>{children}</Tag>
}
