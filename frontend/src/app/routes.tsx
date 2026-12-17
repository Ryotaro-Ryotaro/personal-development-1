import type { RouteObject } from 'react-router'

import { AppLayout } from '../components/AppLayout/AppLayout'
import { NotFound } from '../components/NotFound/NotFound'
import { RequireAnonymous, RequireAuth } from '../features/auth/components/SessionGate'
import { InvitePage } from '../features/auth/pages/InvitePage'
import { LoginPage } from '../features/auth/pages/LoginPage'
import { PasswordResetConfirmPage } from '../features/auth/pages/PasswordResetConfirmPage'
import { PasswordResetRequestPage } from '../features/auth/pages/PasswordResetRequestPage'
import { SubjectPage } from '../features/catalog/pages/SubjectPage'
import { UnitPage } from '../features/catalog/pages/UnitPage'
import { HomePage } from '../features/home/pages/HomePage'
import { SettingsPage } from '../features/settings/pages/SettingsPage'
import { TopicPage } from '../features/topics/pages/TopicPage'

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
      {
        element: <AppLayout />,
        children: [
          { path: '/', element: <HomePage /> },
          { path: '/subjects/:id', element: <SubjectPage /> },
          { path: '/units/:id', element: <UnitPage /> },
          { path: '/topics/:id', element: <TopicPage /> },
          { path: '/settings', element: <SettingsPage /> },
          { path: '*', element: <NotFound /> },
        ],
      },
    ],
  },
]
