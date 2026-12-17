import { api, ApiError, getSession, refreshSession, startSession } from './client'
import { mockApi, testUser } from '../test/server'

test('401 のときはリフレッシュしてやり直す', async () => {
  let meCalls = 0
  const { calls } = mockApi({
    'GET /me/': () => (++meCalls === 1 ? { status: 401 } : { body: testUser }),
    'POST /auth/refresh/': () => ({ body: { access: 'new-access', user: testUser } }),
  })
  startSession('old-access', testUser)

  const me = await api('/me/')

  expect(me).toEqual(testUser)
  expect(calls.map((c) => `${c.method} ${c.path}`)).toEqual([
    'GET /me/',
    'POST /auth/refresh/',
    'GET /me/',
  ])
  expect(new Headers(calls[2].headers).get('Authorization')).toBe('Bearer new-access')
})

test('リフレッシュも失敗したらログアウトの状態になり、401 のエラーを投げる', async () => {
  mockApi({
    'GET /me/': () => ({ status: 401 }),
    'POST /auth/refresh/': () => ({ status: 401 }),
  })
  startSession('old-access', testUser)

  await expect(api('/me/')).rejects.toMatchObject({ status: 401 })
  expect(getSession()).toEqual({ status: 'anonymous' })
})

test('同時にリフレッシュしても通信は 1 回だけ', async () => {
  const { calls } = mockApi({
    'POST /auth/refresh/': () => ({ body: { access: 'a', user: testUser } }),
  })

  await Promise.all([refreshSession(), refreshSession(), refreshSession()])

  expect(calls.filter((c) => c.path === '/auth/refresh/')).toHaveLength(1)
})

test('エラーの detail がメッセージになる', async () => {
  mockApi({ 'GET /x/': () => ({ status: 400, body: { detail: 'だめです。' } }) })

  const error = await api('/x/').catch((e: unknown) => e)

  expect(error).toBeInstanceOf(ApiError)
  expect((error as ApiError).message).toBe('だめです。')
})
