/**
 * 数式の検査（編集画面で、保存の前に使う）。
 *
 * 本文や確認問題の中の数式を、表示と同じ方法（remark-math）で見つけ、
 * KaTeX で throwOnError: true にして 1 つずつ試す。1 つでも失敗したら保存させない。
 */
import katex from 'katex'
import type { Nodes } from 'mdast'
import remarkMath from 'remark-math'
import remarkParse from 'remark-parse'
import { unified } from 'unified'

export type MathError = {
  /** どこの数式か（「本文」「問 1 の問題」など） */
  where: string
  /** 何行目か（1 から） */
  line: number
  expression: string
  message: string
}

const parser = unified().use(remarkParse).use(remarkMath)

function collectMath(node: Nodes, found: { value: string; display: boolean; line: number }[]) {
  if (node.type === 'inlineMath' || node.type === 'math') {
    found.push({
      value: node.value,
      display: node.type === 'math',
      line: node.position?.start.line ?? 1,
    })
  }
  if ('children' in node) {
    for (const child of node.children) collectMath(child as Nodes, found)
  }
}

function explain(error: unknown): string {
  const raw = error instanceof Error ? error.message.replace(/^KaTeX parse error: /, '') : ''
  // KaTeX の説明の後ろには「at position 9: 式（エラーの所に下線の記号）」が付くので取り除く
  const message = raw.replace(/ at (position \d+|end of input):[\s\S]*$/, '').trim()
  const command = message.match(/Undefined control sequence: (\\\S+)/)
  if (command) return `知らない命令です（${command[1]}）`
  if (/unicodeTextInMathMode|Unicode text character/.test(message)) {
    return '数式の中に全角の文字があります。数式の中は半角にし、日本語は \\text{} で囲んでください'
  }
  const after = message.match(/^Expected group after '(.+?)'/)
  if (after) return `「${after[1]}」の後ろに中身がありません（例: x^{2}）`
  if (/^Expected '\}'|^Expected group|^Unexpected end of input/.test(message)) {
    return `括弧 { } の対応が取れていません（${message}）`
  }
  if (/Mismatch|\\end/.test(message)) {
    return `\\begin と \\end の組み合わせが合っていません（${message}）`
  }
  return message ? `数式を読み取れません（${message}）` : '数式を読み取れません'
}

export function findMathErrors(markdown: string, where: string): MathError[] {
  const found: { value: string; display: boolean; line: number }[] = []
  collectMath(parser.parse(markdown) as Nodes, found)
  const errors: MathError[] = []
  for (const math of found) {
    try {
      katex.renderToString(math.value, {
        displayMode: math.display,
        throwOnError: true,
        // 数式の中の全角の文字（＝、＋、日本語など）はエラーにする。それ以外の細かい警告は無視
        strict: (code: string) => (code === 'unicodeTextInMathMode' ? 'error' : 'ignore'),
      })
    } catch (error) {
      errors.push({ where, line: math.line, expression: math.value, message: explain(error) })
    }
  }
  return errors
}
