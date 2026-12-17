import { useSearchParams } from 'react-router'

import { LoadState } from '../../../components/LoadState/LoadState'
import { VisuallyHidden } from '../../../components/VisuallyHidden/VisuallyHidden'
import { useSubjects, type SubjectFilter } from '../api'
import { NewsBoard } from '../components/NewsBoard'
import { SearchBox } from '../components/SearchBox'
import { SubjectFilters } from '../components/SubjectFilters'
import { SubjectList } from '../components/SubjectList'
import styles from './HomePage.module.css'

export function HomePage() {
  // 絞り込みは URL に入れる（戻るボタンで元に戻り、共有もできる）
  const [params, setParams] = useSearchParams()
  const filter: SubjectFilter = { year: params.get('year') ?? '', field: params.get('field') ?? '' }
  const subjects = useSubjects(filter)

  const changeFilter = (next: SubjectFilter) => {
    const nextParams = new URLSearchParams()
    if (next.year) nextParams.set('year', next.year)
    if (next.field) nextParams.set('field', next.field)
    setParams(nextParams, { replace: true })
  }

  return (
    <div className={styles.page}>
      <VisuallyHidden as="h1">ホーム</VisuallyHidden>
      <SearchBox />
      <NewsBoard />
      <section className={styles.subjects} aria-label="教科">
        <SubjectFilters value={filter} onChange={changeFilter} />
        {subjects.data ? (
          <SubjectList subjects={subjects.data} />
        ) : (
          <LoadState error={subjects.error} />
        )}
      </section>
    </div>
  )
}
