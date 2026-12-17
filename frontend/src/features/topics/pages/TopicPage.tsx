import { useParams } from 'react-router'

import { Breadcrumbs } from '../../../components/Breadcrumbs/Breadcrumbs'
import { LoadState } from '../../../components/LoadState/LoadState'
import { Markdown } from '../../../components/Markdown/Markdown'
import { PageTitle } from '../../../components/PageTitle/PageTitle'
import { DraftBadge } from '../../../components/StatusBadge/StatusBadge'
import { formatDateTime } from '../../../lib/date'
import { CommentSection } from '../../comments/components/CommentSection'
import { useTopic } from '../api'
import { CheckQuestions } from '../components/CheckQuestions'
import { StarButton } from '../components/StarButton'
import styles from './TopicPage.module.css'

export function TopicPage() {
  const { id = '' } = useParams()
  const { data: topic, error } = useTopic(id)
  if (!topic) return <LoadState error={error} />

  return (
    <article className={styles.page}>
      <Breadcrumbs
        items={[
          { label: topic.subject.name, to: `/subjects/${topic.subject.id}` },
          { label: topic.unit.title, to: `/units/${topic.unit.id}` },
          { label: topic.title, to: `/topics/${topic.id}` },
        ]}
      />
      <header className={styles.header}>
        <PageTitle>{topic.title}</PageTitle>
        <div className={styles.meta}>
          {topic.status === 'draft' && <DraftBadge />}
          {topic.content_updated_at && (
            <span>
              最終更新{' '}
              <time dateTime={topic.content_updated_at}>
                {formatDateTime(topic.content_updated_at)}
              </time>
            </span>
          )}
          <StarButton topic={topic} />
        </div>
      </header>
      <Markdown source={topic.body ?? ''} />
      <CheckQuestions questions={topic.questions} />
      <CommentSection topicId={topic.id} />
    </article>
  )
}
