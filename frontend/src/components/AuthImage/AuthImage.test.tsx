import { render, screen, waitFor } from '@testing-library/react'
import { vi } from 'vitest'

import { Providers } from '../../app/providers'
import { startSession } from '../../api/client'
import { testUser } from '../../test/server'
import { AuthImage } from './AuthImage'

test('トークン付きで画像を取り、Blob の URL で表示する', async () => {
  const fetchMock = vi.fn(async () => new Response(new Blob(['png']), { status: 200 }))
  vi.stubGlobal('fetch', fetchMock)
  vi.stubGlobal('URL', { ...URL, createObjectURL: () => 'blob:zu', revokeObjectURL: vi.fn() })
  startSession('access-token', testUser)

  render(
    <Providers>
      <AuthImage id={12} alt="グラフ" />
    </Providers>,
  )

  // 読み込み中は枠（role="img"）を出し、取れたら <img> に変わる
  await waitFor(() => expect(screen.getByRole('img', { name: 'グラフ' }).tagName).toBe('IMG'))
  expect(screen.getByRole('img', { name: 'グラフ' })).toHaveAttribute('src', 'blob:zu')
  const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit]
  expect(url).toBe('/api/v1/topic-images/12/')
  expect(new Headers(init.headers).get('Authorization')).toBe('Bearer access-token')
})

test('取れなかったら、そう出す', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(null, { status: 404 })),
  )

  render(
    <Providers>
      <AuthImage id={99} alt="グラフ" />
    </Providers>,
  )

  expect(await screen.findByText(/図を読み込めませんでした/)).toBeInTheDocument()
})
