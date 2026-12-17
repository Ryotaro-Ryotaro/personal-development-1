import { Icon } from '../Icon/Icon'
import styles from './TopicList.module.css'

/** 一覧に出すスターの数。 */
export function StarCount({ count }: { count: number }) {
  return (
    <span className={styles.stars} aria-label={`スター ${count}`}>
      <Icon name="star_fill" size="sm" />
      {count}
    </span>
  )
}
