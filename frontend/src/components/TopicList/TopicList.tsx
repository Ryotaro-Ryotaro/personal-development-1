import { Link } from 'react-router'

import type { TopicListItem } from '../../api/types'
import { formatDate } from '../../lib/date'
import { DraftBadge } from '../StatusBadge/StatusBadge'
import { StarCount } from './StarCount'
import styles from './TopicList.module.css'

/** スターの一覧と検索結果のテーマ。どこのテーマか（教科 › 単元）も出す。 */
export function TopicList({ topics }: { topics: TopicListItem[] }) {
  return (
    <ul className={styles.list}>
      {topics.map((topic) => (
        <li key={topic.id} className={styles.row}>
          <Link to={`/topics/${topic.id}`} className={styles.link}>
            <span className={styles.main}>
              <span className={styles.place}>
                {topic.subject.name} › {topic.unit.title}
              </span>
              <span className={styles.title}>{topic.title}</span>
              {topic.content_updated_at && (
                <span className={styles.sub}>{formatDate(topic.content_updated_at)} 更新</span>
              )}
            </span>
            {topic.status === 'draft' && <DraftBadge />}
            <StarCount count={topic.star_count} />
          </Link>
        </li>
      ))}
    </ul>
  )
}
