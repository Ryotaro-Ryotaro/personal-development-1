import { render } from '@testing-library/react'
import { createMemoryRouter, RouterProvider } from 'react-router'

import { Providers } from '../app/providers'
import { ServerWaitingNotice } from '../components/ServerWaitingNotice/ServerWaitingNotice'
import { createQueryClient } from '../app/queryClient'
import { routes } from '../app/routes'
import { SessionBootstrap } from '../features/auth/components/SessionGate'

/** アプリ全体を、指定した URL から描く。 */
export function renderApp(url = '/') {
  const router = createMemoryRouter(routes, { initialEntries: [url] })
  const client = createQueryClient()
  client.setDefaultOptions({ queries: { ...client.getDefaultOptions().queries, retry: false } })
  const result = render(
    <Providers client={client}>
      <ServerWaitingNotice />
      <SessionBootstrap>
        <RouterProvider router={router} />
      </SessionBootstrap>
    </Providers>,
  )
  return { ...result, router, client }
}
