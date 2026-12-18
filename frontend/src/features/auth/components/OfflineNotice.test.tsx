import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'

import { renderApp } from '../../../test/render'
import { homeApi, loggedIn, mockApi } from '../../../test/server'

test('起動時にサーバーへつながらなければ、ログイン画面ではなくオフラインの案内を出す', async () => {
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

test('「もう一度試す」でつながれば、そのまま開く', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => Promise.reject(new TypeError('Failed to fetch'))),
  )
  renderApp('/')
  const retry = await screen.findByRole('button', { name: 'もう一度試す' })

  mockApi({ ...loggedIn(), ...homeApi })
  await userEvent.click(retry)

  expect(await screen.findByRole('search')).toBeInTheDocument()
})
