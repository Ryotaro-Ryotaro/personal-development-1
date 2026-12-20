/**
 * 取り込み（import_topics）の前の確かめ。スキル /import-topics が scripts/check-math.ts から使う。
 *
 * `import_topics --dump` の JSON を受け取り、数式を編集画面と同じ方法（findMathErrors）で確かめる。
 * あわせて、表示で崩れる書き方（# や #### の見出し、HTML のタグ）を「注意」として返す。
 */
import type { Nodes } from 'mdast'
import remarkMath from 'remark-math'
import remarkParse from 'remark-parse'
import { unified } from 'unified'
// Node で直接動かすので、拡張子まで書く
import { findMathErrors } from './math.ts'

export type DumpText = { where: string; line: number; text: string }
export type DumpTopic = {
  unit: number
  unit_title: string
  order: number
  title: string
  texts: DumpText[]
}
export type Dump = { topics: DumpTopic[]; warnings: string[] }

/** line はファイルの何行目か。 */
export type Finding = { line: number; where: string; message: string; expression?: string }

const parser = unified().use(remarkParse).use(remarkMath)

function styleNotes(node: Nodes, found: { line: number; message: string }[]) {
  const line = node.position?.start.line ?? 1
  if (node.type === 'heading' && node.depth === 1) {
    found.push({ line, message: '# の見出しは使わない（## と ### だけ。# はタイトルに使われる）' })
  } else if (node.type === 'heading' && node.depth >= 4) {
    found.push({ line, message: '#### 以下の見出しは使わない（## と ### だけ）' })
  } else if (node.type === 'html') {
    found.push({ line, message: 'HTML のタグは表示されない（取り除かれる）' })
  }
  if ('children' in node) {
    for (const child of node.children) styleNotes(child as Nodes, found)
  }
}

export function checkDump(dump: Dump): { errors: Finding[]; notes: Finding[] } {
  const errors: Finding[] = []
  const notes: Finding[] = []
  for (const topic of dump.topics) {
    for (const text of topic.texts) {
      const where = `単元 ${topic.unit}・テーマ ${topic.order}「${topic.title}」の${text.where}`
      // テキストの中の行番号（1 から）を、ファイルの行番号に直す
      const toFileLine = (line: number) => text.line + line - 1
      for (const error of findMathErrors(text.text, where)) {
        errors.push({
          line: toFileLine(error.line),
          where,
          message: error.message,
          expression: error.expression,
        })
      }
      if (text.where === 'タイトル') continue
      const found: { line: number; message: string }[] = []
      styleNotes(parser.parse(text.text) as Nodes, found)
      for (const note of found)
        notes.push({ line: toFileLine(note.line), where, message: note.message })
    }
  }
  return { errors, notes }
}
