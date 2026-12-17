import { Link } from 'react-router'

import { formatDate } from '../../../lib/date'
import { useNews } from '../api'
import styles from './NewsBoard.module.css'

const KIND_LABEL = { new: '新規', updated: '更新' } as const

/** 前回ホームを見たとき以降に公開・更新されたテーマ。 */
export function NewsBoard() {
  const { data, isError } = useNews()
  if (isError || !data) return null
  return (
    <section className={styles.section} aria-labelledby="news-heading">
      <h2 id="news-heading" className={styles.heading}>
        新着
      </h2>
      {data.length === 0 ? (
        <p className={styles.empty}>前回から新しく公開・更新されたページはありません。</p>
      ) : (
        <ul className={styles.list}>
          {data.map((item) => (
            <li key={`${item.kind}-${item.topic.id}`} className={styles.item}>
              <span className={styles.kind}>{KIND_LABEL[item.kind]}</span>
              <Link to={`/topics/${item.topic.id}`} className={styles.link}>
                <span className={styles.title}>{item.topic.title}</span>
                <span className={styles.place}>
                  {item.topic.subject.name} › {item.topic.unit.title}・{formatDate(item.date)}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
