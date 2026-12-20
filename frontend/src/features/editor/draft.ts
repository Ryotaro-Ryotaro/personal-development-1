import type { EditorTopic, EditorTopicWrite } from '../../api/types'
import { findMathErrors, type MathError } from '../../lib/math'

/** 取り込んだときの図の名前（image:u2t3-fig1 など）。image:番号 に直すまで公開しない */
const UNRESOLVED_FIGURE = /!\[[^\]]*\]\(image:(?!\d+\))/

/** 編集中のテーマ（入力欄の中身）。 */
export type QuestionDraft = { key: string; question: string; answer: string }

export type TopicDraft = {
  unit: string
  title: string
  order: string
  body: string
  status: 'draft' | 'published'
  questions: QuestionDraft[]
}

let keySeed = 0
export function newQuestionKey() {
  keySeed += 1
  return `q${keySeed}`
}

export const emptyDraft: TopicDraft = {
  unit: '',
  title: '',
  order: '1',
  body: '',
  status: 'draft',
  questions: [],
}

export function draftFromTopic(topic: EditorTopic): TopicDraft {
  return {
    unit: String(topic.unit.id),
    title: topic.title,
    order: String(topic.order),
    body: topic.body ?? '',
    status: topic.status as TopicDraft['status'],
    questions: topic.questions.map((q) => ({
      key: newQuestionKey(),
      question: q.question,
      answer: q.answer,
    })),
  }
}

export function toPayload(draft: TopicDraft): EditorTopicWrite {
  return {
    unit: Number(draft.unit),
    title: draft.title.trim(),
    order: Number(draft.order) || 0,
    body: draft.body,
    status: draft.status,
    questions: draft.questions.map(({ question, answer }) => ({ question, answer })),
  }
}

/** 保存の前の検査。数式のエラーと、入力の漏れ。 */
export function checkDraft(draft: TopicDraft): { math: MathError[]; fields: string[] } {
  const math = [
    ...findMathErrors(draft.title, 'タイトル'),
    ...findMathErrors(draft.body, '本文'),
    ...draft.questions.flatMap((q, i) => [
      ...findMathErrors(q.question, `問 ${i + 1} の問題`),
      ...findMathErrors(q.answer, `問 ${i + 1} の解答と解説`),
    ]),
  ]
  const fields: string[] = []
  if (!draft.unit) fields.push('単元を選んでください')
  if (!draft.title.trim()) fields.push('タイトルを入力してください')
  if (draft.title.trim().length > 100) fields.push('タイトルは 100 文字までです')
  draft.questions.forEach((q, i) => {
    if (!q.question.trim()) fields.push(`問 ${i + 1} の問題を入力してください`)
    if (!q.answer.trim()) fields.push(`問 ${i + 1} の解答と解説を入力してください`)
  })
  if (draft.status === 'published') {
    const texts = [
      draft.title,
      draft.body,
      ...draft.questions.flatMap((q) => [q.question, q.answer]),
    ]
    if (texts.some((t) => t.includes('【要確認'))) {
      fields.push('【要確認】が残っているので公開できません')
    }
    if (texts.some((t) => UNRESOLVED_FIGURE.test(t))) {
      fields.push('図の名前（image:名前）が残っているので公開できません')
    }
  }
  return { math, fields }
}
