import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { renderApp } from '../../../test/render'
import { loggedIn, loggedOut, mockApi } from '../../../test/server'

const site = { 'GET /site/': () => ({ body: { contact_email: 'admin@example.com' } }) }

test('ログインしていなくても開け、問い合わせ先はサーバーから受け取ったアドレスを出す', async () => {
  mockApi({ ...loggedOut, ...site })
  renderApp('/terms')

  expect(
    await screen.findByRole('heading', { name: '利用規約とプライバシーポリシー' }),
  ).toBeInTheDocument()
  expect(await screen.findByRole('link', { name: 'admin@example.com' })).toHaveAttribute(
    'href',
    'mailto:admin@example.com',
  )
  expect(screen.getByText(/から適用/)).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: '預かる情報' })).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: 'アカウントの削除' })).toBeInTheDocument()
  expect(screen.getByText(/削除されたコメント/)).toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'ログインに戻る' })).toHaveAttribute('href', '/login')
})

test('アドレスが設定されていなければ、招待メールの送り主と案内する', async () => {
  mockApi({ ...loggedOut, 'GET /site/': () => ({ body: { contact_email: '' } }) })
  renderApp('/terms')

  expect(await screen.findByText('招待メールの送り主と同じアドレス')).toBeInTheDocument()
})

test('ログイン画面と設定画面からたどれる', async () => {
  mockApi({ ...loggedOut, ...site })
  const { router, unmount } = renderApp('/login')

  await userEvent.click(await screen.findByRole('link', { name: '利用規約とプライバシーポリシー' }))
  expect(router.state.location.pathname).toBe('/terms')
  unmount()

  mockApi({ ...loggedIn(), ...site })
  renderApp('/settings')
  expect(
    await screen.findByRole('link', { name: '利用規約とプライバシーポリシー' }),
  ).toHaveAttribute('href', '/terms')
})
