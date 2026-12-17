import type { KatexOptions } from 'katex'
import { defaultUrlTransform } from 'react-markdown'
import rehypeKatex from 'rehype-katex'
import rehypeSanitize, { defaultSchema } from 'rehype-sanitize'
import remarkGfm from 'remark-gfm'
import remarkMath from 'remark-math'
import type { PluggableList } from 'unified'

/**
 * 危険な HTML を取り除く設定。
 * 既定の設定に、数式の目印（remark-math が付けるクラス）と、図の `image:番号` を足す。
 * sanitize は KaTeX より先に動かす（KaTeX が作った HTML を消さないため）。
 */
const schema = {
  ...defaultSchema,
  attributes: {
    ...defaultSchema.attributes,
    code: [['className', /^language-./, 'math-inline', 'math-display']],
  },
  protocols: {
    ...defaultSchema.protocols,
    src: ['http', 'https', 'image'],
  },
}

const katexOptions: KatexOptions = {
  // 画面では数式のエラーで全体を壊さない（公開前のエラーは編集画面が止める）
  throwOnError: false,
  // 色は使わないので、エラーの式も黒で出す
  errorColor: '#111111',
  strict: 'ignore',
}

export const remarkPlugins: PluggableList = [remarkGfm, remarkMath]
export const rehypePlugins: PluggableList = [
  [rehypeSanitize, schema],
  [rehypeKatex, katexOptions],
]

/** 図の `image:番号` はそのまま通し、それ以外は react-markdown の既定（危険な URL を消す）。 */
export function urlTransform(url: string): string {
  return /^image:\d+$/.test(url) ? url : defaultUrlTransform(url)
}

/** `image:12` から図の番号を取り出す。 */
export function imageIdFrom(src: string | undefined): number | null {
  const match = src?.match(/^image:(\d+)$/)
  return match ? Number(match[1]) : null
}
