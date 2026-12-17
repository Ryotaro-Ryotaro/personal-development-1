import { api, endSession, startSession } from '../../api/client'
import type { Me } from '../../api/types'

export async function login(email: string, password: string): Promise<Me> {
  const data = await api<{ access: string; user: Me }>('/auth/login/', {
    method: 'POST',
    body: { email, password },
  })
  startSession(data.access, data.user)
  return data.user
}

export async function logout(): Promise<void> {
  try {
    await api('/auth/logout/', { method: 'POST' })
  } finally {
    endSession()
  }
}

export function acceptInvitation(uid: string, token: string, newPassword: string) {
  return api<void>('/auth/invitations/accept/', {
    method: 'POST',
    body: { uid, token, new_password: newPassword },
  })
}

export function requestPasswordReset(email: string) {
  return api<void>('/auth/password-reset/', { method: 'POST', body: { email } })
}

export function confirmPasswordReset(uid: string, token: string, newPassword: string) {
  return api<void>('/auth/password-reset/confirm/', {
    method: 'POST',
    body: { uid, token, new_password: newPassword },
  })
}
