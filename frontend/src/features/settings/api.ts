import { api, endSession, startSession, updateSessionUser } from '../../api/client'
import type { Me } from '../../api/types'

export async function updateDisplayName(displayName: string): Promise<Me> {
  const user = await api<Me>('/me/', { method: 'PATCH', body: { display_name: displayName } })
  updateSessionUser(user)
  return user
}

export async function changePassword(currentPassword: string, newPassword: string) {
  const data = await api<{ access: string; user: Me }>('/me/password/', {
    method: 'POST',
    body: { current_password: currentPassword, new_password: newPassword },
  })
  // ほかの端末のログインは切れ、この端末には新しいトークンが出る
  startSession(data.access, data.user)
}

export async function deleteAccount(password: string) {
  await api<void>('/me/delete/', { method: 'POST', body: { password } })
  endSession()
}
