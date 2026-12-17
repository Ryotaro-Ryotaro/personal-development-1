import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { renderApp } from '../../../test/render'
import { browseApi, homeApi, loggedIn, mockApi, testStaff, testUnit } from '../../../test/server'

function breadcrumbLinks() {
  return within(screen.getByRole('navigation', { name: 'パンくず' }))
    .getAllByRole('link')
    .map((a) => [a.textContent, a.getAttribute('href')])
}

test('教科のページに単元とテーマの数を出す', async () => {
  mockApi({ ...loggedIn(), ...browseApi })
  renderApp('/subjects/11')

  expect(await screen.findByRole('heading', { name: '線形代数学' })).toBeInTheDocument()
  expect(screen.getByText('1 回生・後期・数学')).toBeInTheDocument()
  expect(screen.getByRole('link', { name: /方程式の基本/ })).toHaveAttribute('href', '/units/101')
  expect(screen.getByText('テーマ 2 件')).toBeInTheDocument()
  expect(breadcrumbLinks()).toEqual([
    ['ホーム', '/'],
    ['線形代数学', '/subjects/11'],
  ])
})

test('単元のページにテーマの一覧と更新日（日本時間）を出す', async () => {
  mockApi({ ...loggedIn(), ...browseApi })
  renderApp('/units/101')

  expect(await screen.findByRole('heading', { name: '方程式の基本' })).toBeInTheDocument()
  const links = screen
    .getAllByRole('link', { name: /方程式/ })
    .filter((a) => a.closest('ul:not(ol)'))
  expect(links.map((a) => a.getAttribute('href'))).toContain('/topics/1000')
  expect(screen.getByText('2026/12/14 更新')).toBeInTheDocument()
  expect(breadcrumbLinks()).toEqual([
    ['ホーム', '/'],
    ['線形代数学', '/subjects/11'],
    ['方程式の基本', '/units/101'],
  ])
})

test('管理者には下書きの印が出る', async () => {
  mockApi({
    ...loggedIn(testStaff),
    'GET /units/101/': () => ({
      body: {
        ...testUnit,
        topics: [{ ...testUnit.topics[0], status: 'draft', content_updated_at: null }],
      },
    }),
  })
  renderApp('/units/101')

  expect(await screen.findByText('下書き')).toBeInTheDocument()
})

test('テーマのページにパンくず・最終更新日時・本文を出す', async () => {
  mockApi({ ...loggedIn(), ...browseApi })
  renderApp('/topics/1000')

  expect(await screen.findByRole('heading', { name: '一次方程式の解き方' })).toBeInTheDocument()
  // UTC の 15:30 は日本時間の翌日 0:30
  expect(screen.getByText('2026/12/17 00:30')).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: '考え方' })).toBeInTheDocument()
  expect(document.querySelector('.katex')).not.toBeNull()
  expect(breadcrumbLinks()).toEqual([
    ['ホーム', '/'],
    ['線形代数学', '/subjects/11'],
    ['方程式の基本', '/units/101'],
    ['一次方程式の解き方', '/topics/1000'],
  ])
})

test('パンくずから 1 クリックでホームに戻れる', async () => {
  mockApi({ ...loggedIn(), ...browseApi, ...homeApi })
  const { router } = renderApp('/topics/1000')

  await screen.findByRole('heading', { name: '一次方程式の解き方' })
  await userEvent.click(
    within(screen.getByRole('navigation', { name: 'パンくず' })).getByRole('link', {
      name: 'ホーム',
    }),
  )

  expect(router.state.location.pathname).toBe('/')
})

test('見られないテーマ（下書きなど）は、ページが見つからないと出す', async () => {
  mockApi({ ...loggedIn(), 'GET /topics/999/': () => ({ status: 404, body: { detail: 'x' } }) })
  renderApp('/topics/999')

  expect(await screen.findByRole('heading', { name: 'ページが見つかりません' })).toBeInTheDocument()
})
