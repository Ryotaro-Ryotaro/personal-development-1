import { screen, waitFor } from '@testing-library/react'
import { vi } from 'vitest'

import { renderApp } from '../../test/render'
import { homeApi, testUser } from '../../test/server'

test('ログインの確認に時間がかかると、サーバーを起動している案内を出し、終われば消す', async () => {
  let finish: () => void = () => {}
  vi.stubGlobal(
    'fetch',
    vi.fn((input: RequestInfo | URL) => {
      const url = String(input)
      if (url.endsWith('/auth/refresh/')) {
        return new Promise<Response>((resolve) => {
          finish = () =>
            resolve(
              new Response(JSON.stringify({ access: 'a', user: testUser }), {
                status: 200,
                headers: { 'Content-Type': 'application/json' },
              }),
            )
        })
      }
      const handler =
        homeApi[`GET ${url.replace('/api/v1', '').split('?')[0]}` as keyof typeof homeApi]
      return Promise.resolve(
        new Response(JSON.stringify(handler ? handler().body : {}), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      )
    }),
  )
  renderApp('/')

  expect(await screen.findByRole('status')).toHaveTextContent('サーバーを起動しています')
  expect(screen.getByRole('status')).toHaveTextContent('1 分ほどかかることがあります')

  finish()
  expect(await screen.findByRole('search')).toBeInTheDocument()
  await waitFor(() =>
    expect(screen.queryByText(/サーバーを起動しています/)).not.toBeInTheDocument(),
  )
})
