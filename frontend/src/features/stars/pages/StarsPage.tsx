import { LoadState } from '../../../components/LoadState/LoadState'
import { Pager } from '../../../components/Pager/Pager'
import { usePage } from '../../../components/Pager/usePage'
import { PageTitle } from '../../../components/PageTitle/PageTitle'
import { SortToggle } from '../../../components/SortToggle/SortToggle'
import { useOrdering } from '../../../components/SortToggle/useOrdering'
import { TopicList } from '../../../components/TopicList/TopicList'
import { useStars } from '../api'
import styles from '../../search/pages/ResultPage.module.css'

/** 自分がスターを付けたテーマ。どのテーマに付けたかは本人にしか見えない。 */
export function StarsPage() {
  const ordering = useOrdering()
  const page = usePage()
  const { data, error } = useStars(ordering, page)
  return (
    <div className={styles.page}>
      <PageTitle>スター</PageTitle>
      <SortToggle />
      {!data ? (
        <LoadState error={error} />
      ) : data.count === 0 ? (
        <p className={styles.empty}>
          スターを付けたテーマはまだありません。テーマのページの ☆ で付けられます。
        </p>
      ) : (
        <>
          <TopicList topics={data.results} />
          <Pager hasPrevious={Boolean(data.previous)} hasNext={Boolean(data.next)} />
        </>
      )}
    </div>
  )
}
