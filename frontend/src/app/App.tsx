import { RouterProvider } from 'react-router'

import { SessionBootstrap } from '../features/auth/components/SessionGate'
import { Providers } from './providers'
import { router } from './router'

export function App() {
  return (
    <Providers>
      <SessionBootstrap>
        <RouterProvider router={router} />
      </SessionBootstrap>
    </Providers>
  )
}
