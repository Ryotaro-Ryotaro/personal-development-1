import { Outlet } from 'react-router'

import { Header } from '../Header/Header'
import { PageLayout } from '../PageLayout/PageLayout'

/** ログイン後の画面の共通の枠（ヘッダーと本文）。 */
export function AppLayout() {
  return (
    <>
      <Header />
      <PageLayout>
        <Outlet />
      </PageLayout>
    </>
  )
}
