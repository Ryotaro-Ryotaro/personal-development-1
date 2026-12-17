import { Outlet, useMatches } from 'react-router'

import { Header } from '../Header/Header'
import { PageLayout } from '../PageLayout/PageLayout'

/** ルートの handle に { wide: true } があれば、本文の枠を広くする（編集画面）。 */
function useWide() {
  return useMatches().some((match) => (match.handle as { wide?: boolean } | undefined)?.wide)
}

/** ログイン後の画面の共通の枠（ヘッダーと本文）。 */
export function AppLayout() {
  const wide = useWide()
  return (
    <>
      <Header wide={wide} />
      <PageLayout wide={wide}>
        <Outlet />
      </PageLayout>
    </>
  )
}
