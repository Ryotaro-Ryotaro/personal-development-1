import { Button } from '../../../components/Button/Button'
import { TextArea } from '../../../components/TextArea/TextArea'
import { newQuestionKey, type QuestionDraft } from '../draft'
import styles from './QuestionsEditor.module.css'

type Props = { questions: QuestionDraft[]; onChange: (questions: QuestionDraft[]) => void }

/** 確認問題の入力。1 問ずつ「問題」と「解答と解説」を分けて入れる。 */
export function QuestionsEditor({ questions, onChange }: Props) {
  const update = (index: number, patch: Partial<QuestionDraft>) =>
    onChange(questions.map((q, i) => (i === index ? { ...q, ...patch } : q)))
  const move = (index: number, delta: number) => {
    const next = [...questions]
    const [item] = next.splice(index, 1)
    next.splice(index + delta, 0, item)
    onChange(next)
  }

  return (
    <div className={styles.list}>
      {questions.length === 0 && (
        <p className={styles.empty}>確認問題はまだありません（1 テーマに 2〜5 問）</p>
      )}
      {questions.map((q, index) => (
        <fieldset key={q.key} className={styles.item}>
          <legend className={styles.legend}>問 {index + 1}</legend>
          <TextArea
            label="問題"
            code
            rows={3}
            value={q.question}
            onChange={(e) => update(index, { question: e.target.value })}
          />
          <TextArea
            label="解答と解説"
            code
            rows={4}
            value={q.answer}
            onChange={(e) => update(index, { answer: e.target.value })}
          />
          <div className={styles.actions}>
            <Button variant="text" disabled={index === 0} onClick={() => move(index, -1)}>
              上へ
            </Button>
            <Button
              variant="text"
              disabled={index === questions.length - 1}
              onClick={() => move(index, 1)}
            >
              下へ
            </Button>
            <Button
              variant="text"
              onClick={() => onChange(questions.filter((_, i) => i !== index))}
            >
              問 {index + 1} を消す
            </Button>
          </div>
        </fieldset>
      ))}
      <div>
        <Button
          variant="secondary"
          onClick={() =>
            onChange([...questions, { key: newQuestionKey(), question: '', answer: '' }])
          }
        >
          確認問題を足す
        </Button>
      </div>
    </div>
  )
}
