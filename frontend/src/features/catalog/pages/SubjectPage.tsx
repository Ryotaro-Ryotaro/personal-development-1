import { Link, useParams } from 'react-router'

import { Breadcrumbs } from '../../../components/Breadcrumbs/Breadcrumbs'
import { Icon } from '../../../components/Icon/Icon'
import { LoadState } from '../../../components/LoadState/LoadState'
import { PageTitle } from '../../../components/PageTitle/PageTitle'
import { useSubject } from '../api'
import styles from './List.module.css'

export function SubjectPage() {
  const { id = '' } = useParams()
  const { data: subject, error } = useSubject(id)
  if (!subject) return <LoadState error={error} />

  return (
    <div className={styles.page}>
      <Breadcrumbs items={[{ label: subject.name, to: `/subjects/${subject.id}` }]} />
      <PageTitle>{subject.name}</PageTitle>
      <p className={styles.meta}>
        {subject.year_level} 回生・{subject.term_label}・{subject.field.name}
      </p>
      {subject.units.length === 0 ? (
        <p className={styles.empty}>単元はまだありません</p>
      ) : (
        <ul className={styles.list}>
          {subject.units.map((unit) => (
            <li key={unit.id} className={styles.row}>
              <Link to={`/units/${unit.id}`} className={styles.link}>
                <span className={styles.main}>
                  <span className={styles.title}>{unit.title}</span>
                  <span className={styles.sub}>テーマ {unit.topic_count} 件</span>
                </span>
                <Icon name="chevron_right" />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
