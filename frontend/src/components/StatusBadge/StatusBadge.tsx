import styles from './StatusBadge.module.css'

/** 下書きの印（管理者にだけ見える）。 */
export function DraftBadge() {
  return <span className={styles.badge}>下書き</span>
}
