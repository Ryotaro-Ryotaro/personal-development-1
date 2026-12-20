import type { RouteObject } from 'react-router'

import { AppLayout } from '../components/AppLayout/AppLayout'
import { NotFound } from '../components/NotFound/NotFound'
import {
  RequireAnonymous,
  RequireAuth,
  RequireStaff,
} from '../features/auth/components/SessionGate'
import { InvitePage } from '../features/auth/pages/InvitePage'
import { LoginPage } from '../features/auth/pages/LoginPage'
import { PasswordResetConfirmPage } from '../features/auth/pages/PasswordResetConfirmPage'
import { PasswordResetRequestPage } from '../features/auth/pages/PasswordResetRequestPage'
import { SubjectPage } from '../features/catalog/pages/SubjectPage'
import { UnitPage } from '../features/catalog/pages/UnitPage'
import { EditorListPage } from '../features/editor/pages/EditorListPage'
import { EditorPage } from '../features/editor/pages/EditorPage'
import { HomePage } from '../features/home/pages/HomePage'
import { TermsPage } from '../features/legal/pages/TermsPage'
import { SearchPage } from '../features/search/pages/SearchPage'
import { SettingsPage } from '../features/settings/pages/SettingsPage'
import { StarsPage } from '../features/stars/pages/StarsPage'
import { TopicPage } from '../features/topics/pages/TopicPage'

/** URL と画面の対応表。テストでも同じ表を使う。 */
export const routes: RouteObject[] = [
  // メールのリンクから開く画面は、ログインの状態にかかわらず開ける
  { path: '/invite/:uid/:token', element: <InvitePage /> },
  { path: '/password-reset', element: <PasswordResetRequestPage /> },
  { path: '/password-reset/:uid/:token', element: <PasswordResetConfirmPage /> },
  // 利用規約は、招待されたばかりの人も読めるよう、ログインしなくても開ける
  { path: '/terms', element: <TermsPage /> },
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
          { path: '/search', element: <SearchPage /> },
          { path: '/stars', element: <StarsPage /> },
          { path: '/settings', element: <SettingsPage /> },
          {
            element: <RequireStaff />,
            children: [
              { path: '/editor', element: <EditorListPage /> },
              { path: '/editor/topics/new', element: <EditorPage />, handle: { wide: true } },
              { path: '/editor/topics/:id', element: <EditorPage />, handle: { wide: true } },
            ],
          },
          { path: '*', element: <NotFound /> },
        ],
      },
    ],
  },
]
