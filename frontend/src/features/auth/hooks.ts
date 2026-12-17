import { useQueryClient } from '@tanstack/react-query'
import { useCallback, useSyncExternalStore } from 'react'

import { getSession, subscribeSession } from '../../api/client'
import { logout } from './api'

/** いまのログインの状態。 */
export function useSession() {
  return useSyncExternalStore(subscribeSession, getSession)
}

/** ログインしている人。ログインが必要な画面の中でだけ使う。 */
export function useCurrentUser() {
  const session = useSession()
  if (session.status !== 'authenticated') throw new Error('ログインしていません')
  return session.user
}

export function useLogout() {
  const queryClient = useQueryClient()
  return useCallback(async () => {
    await logout()
    // 前の人のデータを画面に残さない
    queryClient.clear()
  }, [queryClient])
}
