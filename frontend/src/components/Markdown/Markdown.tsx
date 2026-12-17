import 'katex/dist/katex.min.css'

import ReactMarkdown, { type Components } from 'react-markdown'

import styles from './Markdown.module.css'
import { imageIdFrom, rehypePlugins, remarkPlugins, urlTransform } from './markdownConfig'

const components: Components = {
  img({ src, alt }) {
    const id = imageIdFrom(typeof src === 'string' ? src : undefined)
    // 図はアップロードした画像（image:番号）だけを出す。外のサイトの画像は読み込まない
    if (id === null) return <span>{alt}</span>
    return (
      <span className={styles.figure} role="img" aria-label={alt}>
        図: {alt}
      </span>
    )
  },
}

/**
 * 本文と確認問題の Markdown + 数式（KaTeX）を表示する。
 * テーマのページと編集画面のプレビューで同じ部品を使い、表示がずれないようにする。
 */
export function Markdown({ source }: { source: string }) {
  return (
    <div className={styles.markdown}>
      <ReactMarkdown
        remarkPlugins={remarkPlugins}
        rehypePlugins={rehypePlugins}
        urlTransform={urlTransform}
        components={components}
      >
        {source}
      </ReactMarkdown>
    </div>
  )
}
