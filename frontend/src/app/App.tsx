import { RouterProvider } from 'react-router'

import { ServerWaitingNotice } from '../components/ServerWaitingNotice/ServerWaitingNotice'
import { SessionBootstrap } from '../features/auth/components/SessionGate'
import { Providers } from './providers'
import { router } from './router'

export function App() {
  return (
    <Providers>
      {/* ログインの確認中（画面がまだ出ない間）にも出すため、SessionBootstrap の外に置く */}
      <ServerWaitingNotice />
      <SessionBootstrap>
        <RouterProvider router={router} />
      </SessionBootstrap>
    </Providers>
  )
}
