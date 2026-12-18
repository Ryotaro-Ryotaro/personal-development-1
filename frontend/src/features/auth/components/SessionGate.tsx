import { useEffect } from 'react'
import { Navigate, Outlet, useLocation, type Location } from 'react-router'

import { refreshSession, retrySession } from '../../../api/client'
import { OfflineNotice } from './OfflineNotice'
import { useSession } from '../hooks'

/** 起動したときに 1 回、Cookie のリフレッシュトークンでログインの状態を取り戻す。 */
export function SessionBootstrap({ children }: { children: React.ReactNode }) {
  const session = useSession()
  useEffect(() => {
    if (session.status === 'loading') void refreshSession()
  }, [session.status])
  // つながったら自動でやり直す
  useEffect(() => {
    if (session.status !== 'offline') return
    window.addEventListener('online', retrySession)
    return () => window.removeEventListener('online', retrySession)
  }, [session.status])
  if (session.status === 'loading') return null
  if (session.status === 'offline') return <OfflineNotice onRetry={retrySession} />
  return children
}

/** ログインしていなければログイン画面へ送る。 */
export function RequireAuth() {
  const session = useSession()
  const location = useLocation()
  if (session.status !== 'authenticated') {
    return <Navigate to="/login" replace state={{ from: location }} />
  }
  return <Outlet />
}

/** ログイン済みなら、元の画面（なければホーム）へ送る（ログイン画面など）。 */
export function RequireAnonymous() {
  const session = useSession()
  const location = useLocation()
  if (session.status === 'authenticated') {
    const from = (location.state as { from?: Location } | null)?.from
    return <Navigate to={from ? `${from.pathname}${from.search}` : '/'} replace />
  }
  return <Outlet />
}

/** 管理者でなければホームへ送る。 */
export function RequireStaff() {
  const session = useSession()
  if (session.status !== 'authenticated' || !session.user.is_staff) {
    return <Navigate to="/" replace />
  }
  return <Outlet />
}
