import { Link } from 'react-router'

import styles from './Breadcrumbs.module.css'

export type Crumb = { label: string; to: string }

/** 「ホーム › 教科 › 単元」のパンくず。どの上の階層にも 1 クリックで戻れる。 */
export function Breadcrumbs({ items }: { items: Crumb[] }) {
  const all = [{ label: 'ホーム', to: '/' }, ...items]
  return (
    <nav aria-label="パンくず" className={styles.nav}>
      <ol className={styles.list}>
        {all.map((item) => (
          <li key={item.to} className={styles.item}>
            <Link to={item.to}>{item.label}</Link>
          </li>
        ))}
      </ol>
    </nav>
  )
}
