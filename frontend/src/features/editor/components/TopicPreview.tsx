import { useDeferredValue } from 'react'

import { Markdown } from '../../../components/Markdown/Markdown'
import { CheckQuestions } from '../../topics/components/CheckQuestions'
import type { TopicDraft } from '../draft'
import styles from './TopicPreview.module.css'

/** テーマのページと同じ部品で描くプレビュー。打つたびに重くならないよう、少し遅れて描く。 */
export function TopicPreview({ draft }: { draft: TopicDraft }) {
  const deferred = useDeferredValue(draft)
  return (
    <div className={styles.preview} aria-label="プレビュー" role="region">
      <p className={styles.title}>{deferred.title || '（タイトル）'}</p>
      <Markdown source={deferred.body} />
      <CheckQuestions
        questions={deferred.questions.map((q, i) => ({
          id: i,
          order: i + 1,
          question: q.question,
          answer: q.answer,
        }))}
      />
    </div>
  )
}
