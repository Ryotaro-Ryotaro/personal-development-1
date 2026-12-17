import type { RouteObject } from 'react-router'

import { RequireAnonymous, RequireAuth } from '../features/auth/components/SessionGate'
import { InvitePage } from '../features/auth/pages/InvitePage'
import { LoginPage } from '../features/auth/pages/LoginPage'
import { PasswordResetConfirmPage } from '../features/auth/pages/PasswordResetConfirmPage'
import { PasswordResetRequestPage } from '../features/auth/pages/PasswordResetRequestPage'
import { HomePage } from '../features/home/pages/HomePage'
import { SettingsPage } from '../features/settings/pages/SettingsPage'

/** URL と画面の対応表。テストでも同じ表を使う。 */
export const routes: RouteObject[] = [
  // メールのリンクから開く画面は、ログインの状態にかかわらず開ける
  { path: '/invite/:uid/:token', element: <InvitePage /> },
  { path: '/password-reset', element: <PasswordResetRequestPage /> },
  { path: '/password-reset/:uid/:token', element: <PasswordResetConfirmPage /> },
  {
    element: <RequireAnonymous />,
    children: [{ path: '/login', element: <LoginPage /> }],
  },
  {
    element: <RequireAuth />,
    children: [
      { path: '/', element: <HomePage /> },
      { path: '/settings', element: <SettingsPage /> },
    ],
  },
]
