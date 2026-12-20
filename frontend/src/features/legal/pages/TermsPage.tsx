import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router'

import { api } from '../../../api/client'
import type { SiteInfo } from '../../../api/types'
import { PageTitle } from '../../../components/PageTitle/PageTitle'
import { useSession } from '../../auth/hooks'
import styles from './TermsPage.module.css'

/** 効力が始まる日（この内容を変えたら、日付も変える） */
const EFFECTIVE_DATE = '2026 年 12 月 21 日'

function ContactEmail() {
  const { data } = useQuery({
    queryKey: ['site-info'],
    queryFn: () => api<SiteInfo>('/site/'),
    staleTime: Infinity,
  })
  // アドレスはリポジトリ（public）に書かず、サーバーの設定から受け取る
  if (data?.contact_email) {
    return <a href={`mailto:${data.contact_email}`}>{data.contact_email}</a>
  }
  return <span>招待メールの送り主と同じアドレス</span>
}

/** 利用規約とプライバシーポリシー。招待されたばかりの人も読めるよう、ログインしなくても開ける。 */
export function TermsPage() {
  const session = useSession()
  return (
    <main className={styles.page}>
      <PageTitle>利用規約とプライバシーポリシー</PageTitle>
      <p className={styles.meta}>{EFFECTIVE_DATE}から適用</p>

      <section className={styles.section}>
        <h2>Studia について</h2>
        <p>
          Studia
          は、テスト勉強のための学習ページを、教科・単元ごとに読める仲間内のウェブアプリです。管理者（開発者）が招待した人だけが使えます。無料で、広告はありません。
        </p>
      </section>

      <section className={styles.section}>
        <h2>学習ページについて</h2>
        <ul>
          <li>
            学習ページは、管理者が授業資料をもとに書き直したものです。内容の正しさは保証しません。誤りに気づいたら、そのページのコメントで教えてください。
          </li>
          <li>
            学習ページの文章や図を、Studia の外に配ったり、SNS などで公開したりしないでください。
          </li>
        </ul>
      </section>

      <section className={styles.section}>
        <h2>してはいけないこと</h2>
        <ul>
          <li>アカウントをほかの人に貸したり、パスワードを教えたりすること</li>
          <li>ほかの人を傷つけるコメントや、学習と関係のない宣伝</li>
          <li>Studia や、ほかの人のアカウントに不正に入ろうとすること</li>
        </ul>
        <p>
          守られないときは、管理者がコメントを消したり、アカウントを止めたりすることがあります。
        </p>
      </section>

      <section className={styles.section}>
        <h2>預かる情報</h2>
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>情報</th>
                <th>使い道</th>
                <th>見える人</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>メールアドレス</td>
                <td>ログイン、招待とパスワード再設定のメール</td>
                <td>本人と管理者</td>
              </tr>
              <tr>
                <td>表示名</td>
                <td>コメントに出す</td>
                <td>ログインした全員</td>
              </tr>
              <tr>
                <td>パスワード</td>
                <td>ログイン。元に戻せない形で保存する</td>
                <td>だれも見られない（管理者も）</td>
              </tr>
              <tr>
                <td>スター</td>
                <td>スターの一覧、ページごとのスターの数</td>
                <td>どのページに付けたかは本人だけ。数はログインした全員</td>
              </tr>
              <tr>
                <td>コメントと返信</td>
                <td>誤りや分かりにくい所の共有</td>
                <td>ログインした全員</td>
              </tr>
              <tr>
                <td>前回ホームを見た日時、最後にログインした日時</td>
                <td>新着の掲示板、アカウントの管理</td>
                <td>本人と管理者</td>
              </tr>
              <tr>
                <td>アクセスの記録（IP アドレス、日時、開いたページ）</td>
                <td>不具合や不正なアクセスの調査</td>
                <td>管理者（サーバーの記録として一定の期間残る）</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p>
          成績、勉強した時間、確認問題の答えなどは記録しません。広告や、アクセスを分析するサービスは使いません。
        </p>
      </section>

      <section className={styles.section}>
        <h2>Cookie と、端末に残るもの</h2>
        <ul>
          <li>
            ログインを保つための Cookie を 1 つ使います。7 日間 Studia
            を開かないと、ログインし直しになります。
          </li>
          <li>
            ホーム画面に追加すると、画面を表示するためのファイルだけを端末に保存します。学習ページの中身や図は保存しません。
          </li>
        </ul>
      </section>

      <section className={styles.section}>
        <h2>情報を預けている先</h2>
        <p>Studia は次のサービスを使って動いていて、情報はこれらに保存・送信されます。</p>
        <ul>
          <li>Render（アプリのサーバー。シンガポール）</li>
          <li>Neon（データベース。シンガポール）</li>
          <li>Backblaze（図の画像。アメリカ）</li>
          <li>Google（Gmail。メールの送信）</li>
        </ul>
        <p>預かった情報を、これら以外に渡したり、売ったりすることはありません。</p>
      </section>

      <section className={styles.section}>
        <h2>アカウントの削除</h2>
        <p>
          設定の画面から、いつでも自分でアカウントを削除できます（パスワードを入れ直します）。管理者が削除するときも、同じように消えます。
        </p>
        <ul>
          <li>アカウント、スター、自分のコメントと返信が消えます</li>
          <li>
            ほかの人の返信が付いているコメントは、本文と名前を消して「削除されたコメント」とだけ残し、ほかの人の返信は残します
          </li>
        </ul>
      </section>

      <section className={styles.section}>
        <h2>この内容の変更</h2>
        <p>この内容を変えるときは、この画面を書き換え、適用する日を改めます。</p>
      </section>

      <section className={styles.section}>
        <h2>問い合わせ</h2>
        <p>
          管理者のメールアドレス: <ContactEmail />
        </p>
      </section>

      <Link
        to={session.status === 'authenticated' ? '/settings' : '/login'}
        className={styles.back}
      >
        {session.status === 'authenticated' ? '設定に戻る' : 'ログインに戻る'}
      </Link>
    </main>
  )
}
