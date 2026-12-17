import type { RouteObject } from 'react-router'

import { RequireAnonymous, RequireAuth } from '../features/auth/components/SessionGate'
import { LoginPage } from '../features/auth/pages/LoginPage'
import { HomePage } from '../features/home/pages/HomePage'

/** URL と画面の対応表。テストでも同じ表を使う。 */
export const routes: RouteObject[] = [
  {
    element: <RequireAnonymous />,
    children: [{ path: '/login', element: <LoginPage /> }],
  },
  {
    element: <RequireAuth />,
    children: [{ path: '/', element: <HomePage /> }],
  },
]
