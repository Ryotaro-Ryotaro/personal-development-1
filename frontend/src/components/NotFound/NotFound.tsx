import { Link } from 'react-router'

import { PageTitle } from '../PageTitle/PageTitle'
import styles from './NotFound.module.css'

/** ページが見つからないとき（URL の間違い、下書き、削除されたページ）。 */
export function NotFound() {
  return (
    <div className={styles.box}>
      <PageTitle>ページが見つかりません</PageTitle>
      <p>URL が間違っているか、ページが削除されたか、非公開になっています。</p>
      <Link to="/">ホームに戻る</Link>
    </div>
  )
}
