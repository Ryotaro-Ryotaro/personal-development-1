import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'

import { renderApp } from '../../../test/render'
import { homeApi, loggedIn, mockApi } from '../../../test/server'

function goOffline() {
  vi.spyOn(navigator, 'onLine', 'get').mockReturnValue(false)
}

afterEach(() => {
  vi.restoreAllMocks()
})

test('オフラインで起動したら、ログイン画面ではなくオフラインの案内を出す', async () => {
  goOffline()
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => Promise.reject(new TypeError('Failed to fetch'))),
  )
  const { router } = renderApp('/')

  expect(
    await screen.findByRole('heading', { name: 'インターネットにつながっていません' }),
  ).toBeInTheDocument()
  expect(router.state.location.pathname).toBe('/')
})

test('サーバーが起動中のまま待ちきれなかったら「サーバーにつながりませんでした」と出す', async () => {
  mockApi({ 'POST /auth/refresh/': () => ({ status: 503, body: {} }) })
  renderApp('/')

  expect(
    await screen.findByRole('heading', { name: 'サーバーにつながりませんでした' }),
  ).toBeInTheDocument()
})

test('「もう一度試す」でつながれば、そのまま開く', async () => {
  goOffline()
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => Promise.reject(new TypeError('Failed to fetch'))),
  )
  renderApp('/')
  const retry = await screen.findByRole('button', { name: 'もう一度試す' })

  vi.restoreAllMocks()
  mockApi({ ...loggedIn(), ...homeApi })
  await userEvent.click(retry)

  expect(await screen.findByRole('search')).toBeInTheDocument()
})
