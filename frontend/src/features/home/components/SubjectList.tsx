import { useId, useState } from 'react'
import { Link } from 'react-router'

import type { Subject } from '../../../api/types'
import { Icon } from '../../../components/Icon/Icon'
import styles from './SubjectList.module.css'

function SubjectItem({ subject }: { subject: Subject }) {
  const [open, setOpen] = useState(false)
  const panelId = useId()
  return (
    <li className={styles.item}>
      {/* スマホにはホバーがないので、クリック（タップ）だけで開く */}
      <button
        type="button"
        className={styles.toggle}
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((value) => !value)}
      >
        <span className={styles.name}>{subject.name}</span>
        <span className={styles.meta}>
          {subject.term_label}・{subject.field.name}
        </span>
        <Icon name={open ? 'keyboard_arrow_up' : 'keyboard_arrow_down'} />
      </button>
      <div id={panelId} hidden={!open}>
        {subject.units.length === 0 ? (
          <p className={styles.empty}>単元はまだありません</p>
        ) : (
          <ul className={styles.units}>
            {subject.units.map((unit) => (
              <li key={unit.id}>
                <Link to={`/units/${unit.id}`} className={styles.unit}>
                  <span>{unit.title}</span>
                  <Icon name="chevron_right" />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </li>
  )
}

/** 教科の一覧を回生ごとにまとめて出す。教科をクリックすると単元の一覧が開く。 */
export function SubjectList({ subjects }: { subjects: Subject[] }) {
  if (subjects.length === 0) {
    return <p className={styles.empty}>条件に合う教科はありません</p>
  }
  const years = [...new Set(subjects.map((s) => s.year_level))]
  return (
    <div className={styles.years}>
      {years.map((year) => (
        <section key={year} aria-labelledby={`year-${year}`}>
          <h2 id={`year-${year}`} className={styles.year}>
            {year} 回生
          </h2>
          <ul className={styles.list}>
            {subjects
              .filter((s) => s.year_level === year)
              .map((subject) => (
                <SubjectItem key={subject.id} subject={subject} />
              ))}
          </ul>
        </section>
      ))}
    </div>
  )
}
