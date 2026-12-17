import { Link, useParams } from 'react-router'

import { Breadcrumbs } from '../../../components/Breadcrumbs/Breadcrumbs'
import { LoadState } from '../../../components/LoadState/LoadState'
import { PageTitle } from '../../../components/PageTitle/PageTitle'
import { SortToggle } from '../../../components/SortToggle/SortToggle'
import { useOrdering } from '../../../components/SortToggle/useOrdering'
import { StarCount } from '../../../components/TopicList/StarCount'
import { DraftBadge } from '../../../components/StatusBadge/StatusBadge'
import { formatDate } from '../../../lib/date'
import { useUnit } from '../api'
import styles from './List.module.css'

export function UnitPage() {
  const { id = '' } = useParams()
  const ordering = useOrdering()
  const { data: unit, error } = useUnit(id, ordering)
  if (!unit) return <LoadState error={error} />

  return (
    <div className={styles.page}>
      <Breadcrumbs
        items={[
          { label: unit.subject.name, to: `/subjects/${unit.subject.id}` },
          { label: unit.title, to: `/units/${unit.id}` },
        ]}
      />
      <PageTitle>{unit.title}</PageTitle>
      <SortToggle />
      {unit.topics.length === 0 ? (
        <p className={styles.empty}>テーマはまだありません</p>
      ) : (
        <ul className={styles.list}>
          {unit.topics.map((topic) => (
            <li key={topic.id} className={styles.row}>
              <Link to={`/topics/${topic.id}`} className={styles.link}>
                <span className={styles.main}>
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
      )}
    </div>
  )
}
