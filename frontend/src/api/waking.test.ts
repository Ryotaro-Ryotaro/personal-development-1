import { vi } from 'vitest'

import { api, ApiError } from './client'
import { fetchWaitingForServer, getWaitingSince, wakeConfig } from './waking'

function json(status: number, body: unknown = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

function html() {
  return new Response('<html>Service waking up</html>', {
    status: 200,
    headers: { 'Content-Type': 'text/html' },
  })
}

test('起動中の応答（503・502・HTML）なら、起きるまでやり直す', async () => {
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce(json(503))
    .mockResolvedValueOnce(json(502))
    .mockResolvedValueOnce(html())
    .mockResolvedValueOnce(json(200, { ok: true }))
  vi.stubGlobal('fetch', fetchMock)

  const data = await api('/fields/')

  expect(data).toEqual({ ok: true })
  expect(fetchMock).toHaveBeenCalledTimes(4)
})

test('HTML の 404 は起動中とみなさず、すぐエラーにする', async () => {
  const fetchMock = vi.fn(
    async () =>
      new Response('<html>Not Found</html>', {
        status: 404,
        headers: { 'Content-Type': 'text/html' },
      }),
  )
  vi.stubGlobal('fetch', fetchMock)

  await expect(api('/no-such-thing/')).rejects.toMatchObject({ status: 404 })
  expect(fetchMock).toHaveBeenCalledTimes(1)
})

test('待ちきれなければ、最後の応答をエラーにする', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => json(503)),
  )

  const error = await api('/fields/').catch((e: unknown) => e)

  expect(error).toBeInstanceOf(ApiError)
  expect((error as ApiError).status).toBe(503)
})

test('書き込みは、つながらなかったとき（例外）と 504 ではやり直さない（二重に送らない）', async () => {
  const thrown = vi.fn(async () => Promise.reject(new TypeError('Failed to fetch')))
  vi.stubGlobal('fetch', thrown)
  await expect(fetchWaitingForServer('/api/v1/x/', { method: 'POST' })).rejects.toThrow()
  expect(thrown).toHaveBeenCalledTimes(1)

  const timeout = vi.fn(async () => json(504))
  vi.stubGlobal('fetch', timeout)
  const response = await fetchWaitingForServer('/api/v1/x/', { method: 'POST' })
  expect(response.status).toBe(504)
  expect(timeout).toHaveBeenCalledTimes(1)
})

test('読むだけの通信は、つながらなかったときもやり直す', async () => {
  const fetchMock = vi
    .fn()
    .mockRejectedValueOnce(new TypeError('Failed to fetch'))
    .mockResolvedValueOnce(json(200, { ok: true }))
  vi.stubGlobal('fetch', fetchMock)

  const response = await fetchWaitingForServer('/api/v1/x/')

  expect(response.status).toBe(200)
  expect(fetchMock).toHaveBeenCalledTimes(2)
})

test('時間がかかっている間だけ「起動を待っている」になる', async () => {
  let finish: (response: Response) => void = () => {}
  vi.stubGlobal(
    'fetch',
    vi.fn(() => new Promise<Response>((resolve) => (finish = resolve))),
  )

  const pending = fetchWaitingForServer('/api/v1/x/')
  expect(getWaitingSince()).toBeNull()
  await new Promise((resolve) => setTimeout(resolve, wakeConfig.slowAfterMs + 20))
  expect(getWaitingSince()).not.toBeNull()

  finish(json(200))
  await pending
  expect(getWaitingSince()).toBeNull()
})
