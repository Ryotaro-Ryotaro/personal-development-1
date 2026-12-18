import { screen, within } from '@testing-library/react'

import { renderApp } from '../../test/render'
import { loggedIn, mockApi, testStaff } from '../../test/server'

test('ヘッダーにホーム・スター・設定へのリンクがある', async () => {
  mockApi(loggedIn())
  renderApp('/settings')

  const header = await screen.findByRole('banner')
  expect(within(header).getByRole('link', { name: 'Studia' })).toHaveAttribute('href', '/')
  expect(within(header).getByRole('link', { name: 'スター' })).toHaveAttribute('href', '/stars')
  expect(within(header).getByRole('link', { name: '設定' })).toHaveAttribute('href', '/settings')
  expect(within(header).queryByRole('link', { name: '編集' })).not.toBeInTheDocument()
})

test('管理者には編集へのリンクも出る', async () => {
  mockApi(loggedIn(testStaff))
  renderApp('/settings')

  const header = await screen.findByRole('banner')
  expect(within(header).getByRole('link', { name: '編集' })).toHaveAttribute('href', '/editor')
})

test('知らない URL ではページが見つからないと出す', async () => {
  mockApi(loggedIn())
  renderApp('/no-such-page')

  expect(await screen.findByRole('heading', { name: 'ページが見つかりません' })).toBeInTheDocument()
})
