import { useSearchParams } from 'react-router'

import { LoadState } from '../../../components/LoadState/LoadState'
import { Pager } from '../../../components/Pager/Pager'
import { usePage } from '../../../components/Pager/usePage'
import { SortToggle } from '../../../components/SortToggle/SortToggle'
import { useOrdering } from '../../../components/SortToggle/useOrdering'
import { TopicList } from '../../../components/TopicList/TopicList'
import { VisuallyHidden } from '../../../components/VisuallyHidden/VisuallyHidden'
import { SearchBox } from '../../home/components/SearchBox'
import { useSearch } from '../api'
import styles from './ResultPage.module.css'

export function SearchPage() {
  const [params] = useSearchParams()
  const q = (params.get('q') ?? '').trim()
  const ordering = useOrdering()
  const page = usePage()
  const { data, error } = useSearch(q, ordering, page)

  return (
    <div className={styles.page}>
      <VisuallyHidden as="h1">検索結果</VisuallyHidden>
      {/* 言葉を変えて検索し直せるよう、今の言葉を入れておく（key で入れ替える） */}
      <SearchBox key={q} initial={q} />
      {!q ? (
        <p className={styles.empty}>探す言葉を入れてください。</p>
      ) : !data ? (
        <LoadState error={error} />
      ) : data.count === 0 ? (
        <p className={styles.empty}>「{q}」に合うテーマは見つかりませんでした。</p>
      ) : (
        <>
          <p className={styles.count}>
            「{q}」の検索結果 {data.count} 件
          </p>
          <SortToggle />
          <TopicList topics={data.results} />
          <Pager hasPrevious={Boolean(data.previous)} hasNext={Boolean(data.next)} />
        </>
      )}
    </div>
  )
}
