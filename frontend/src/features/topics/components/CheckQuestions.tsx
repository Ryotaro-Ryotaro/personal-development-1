import { useId, useState } from 'react'

import type { TopicDetail } from '../../../api/types'
import { Icon } from '../../../components/Icon/Icon'
import { Markdown } from '../../../components/Markdown/Markdown'
import styles from './CheckQuestions.module.css'

type Question = TopicDetail['questions'][number]

function QuestionItem({ question, number }: { question: Question; number: number }) {
  const [open, setOpen] = useState(false)
  const answerId = useId()
  return (
    <li className={styles.item}>
      <p className={styles.number}>問 {number}</p>
      <Markdown source={question.question} />
      <button
        type="button"
        className={styles.toggle}
        aria-expanded={open}
        aria-controls={answerId}
        onClick={() => setOpen((value) => !value)}
      >
        {open ? '答えを閉じる' : '答えを見る'}
        <Icon name={open ? 'keyboard_arrow_up' : 'keyboard_arrow_down'} />
      </button>
      {/* 採点も記録もしない。開いて読むだけ */}
      <div id={answerId} className={styles.answer} hidden={!open}>
        <Markdown source={question.answer} />
      </div>
    </li>
  )
}

/** テーマの最後の確認問題。「答えを見る」を押すと、そのすぐ下に解答と解説が開く。 */
export function CheckQuestions({ questions }: { questions: Question[] }) {
  if (questions.length === 0) return null
  return (
    <section className={styles.section} aria-labelledby="check-questions">
      <h2 id="check-questions" className={styles.heading}>
        確認問題
      </h2>
      <ol className={styles.list}>
        {questions.map((question, index) => (
          <QuestionItem key={question.id} question={question} number={index + 1} />
        ))}
      </ol>
    </section>
  )
}
