import { Link, useSearchParams } from 'react-router'

import { Button } from '../../../components/Button/Button'
import { LoadState } from '../../../components/LoadState/LoadState'
import { PageTitle } from '../../../components/PageTitle/PageTitle'
import { DraftBadge } from '../../../components/StatusBadge/StatusBadge'
import { ToggleGroup } from '../../../components/ToggleGroup/ToggleGroup'
import { formatDateTime } from '../../../lib/date'
import { useEditorTopics, type StatusFilter } from '../api'
import listStyles from '../../catalog/pages/List.module.css'
import styles from './EditorListPage.module.css'

const STATUS_OPTIONS: { value: StatusFilter; label: string }[] = [
  { value: 'draft', label: '下書き' },
  { value: 'published', label: '公開' },
  { value: '', label: 'すべて' },
]

/** 管理者の編集の入口。下書きの一覧と新規作成。 */
export function EditorListPage() {
  const [params, setParams] = useSearchParams()
  const status = (params.get('status') ?? 'draft') as StatusFilter
  const page = Number(params.get('page') ?? '1') || 1
  const { data, error } = useEditorTopics(status, page)

  const go = (next: { status?: StatusFilter; page?: number }) => {
    const nextParams = new URLSearchParams()
    nextParams.set('status', next.status ?? status)
    if ((next.page ?? 1) > 1) nextParams.set('page', String(next.page))
    setParams(nextParams)
  }

  return (
    <div className={styles.page}>
      <div className={styles.top}>
        <PageTitle>編集</PageTitle>
        <Link to="/editor/topics/new" className={styles.newLink}>
          新しいテーマ
        </Link>
      </div>
      <ToggleGroup
        label="状態"
        options={STATUS_OPTIONS}
        value={status}
        onChange={(value) => go({ status: value, page: 1 })}
      />
      {!data ? (
        <LoadState error={error} />
      ) : data.results.length === 0 ? (
        <p className={listStyles.empty}>テーマはありません</p>
      ) : (
        <>
          <ul className={listStyles.list}>
            {data.results.map((topic) => (
              <li key={topic.id} className={listStyles.row}>
                <Link to={`/editor/topics/${topic.id}`} className={listStyles.link}>
                  <span className={listStyles.main}>
                    <span className={listStyles.title}>{topic.title}</span>
                    <span className={listStyles.sub}>
                      {topic.subject.name} › {topic.unit.title}・{formatDateTime(topic.updated_at)}{' '}
                      保存
                    </span>
                  </span>
                  {topic.status === 'draft' && <DraftBadge />}
                </Link>
              </li>
            ))}
          </ul>
          <div className={styles.pager}>
            <Button
              variant="secondary"
              disabled={!data.previous}
              onClick={() => go({ page: page - 1 })}
            >
              前へ
            </Button>
            <Button
              variant="secondary"
              disabled={!data.next}
              onClick={() => go({ page: page + 1 })}
            >
              次へ
            </Button>
          </div>
        </>
      )}
    </div>
  )
}
