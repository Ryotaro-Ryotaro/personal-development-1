import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { renderApp } from '../../../test/render'
import { browseApi, homeApi, loggedIn, mockApi } from '../../../test/server'

const news = [
  {
    kind: 'new',
    date: '2026-12-16T15:30:00Z',
    topic: {
      id: 1000,
      title: '一次方程式の解き方',
      unit: { id: 101, title: '方程式の基本' },
      subject: { id: 11, name: '線形代数学' },
    },
  },
  {
    kind: 'updated',
    date: '2026-12-15T00:00:00Z',
    topic: {
      id: 1001,
      title: '二次方程式と解の公式',
      unit: { id: 101, title: '方程式の基本' },
      subject: { id: 11, name: '線形代数学' },
    },
  },
]

test('新規と更新を、場所と日付つきで出す', async () => {
  mockApi({ ...loggedIn(), ...homeApi, 'GET /home/news/': () => ({ body: news }) })
  renderApp('/')

  const board = await screen.findByRole('region', { name: '新着' })
  const items = within(board).getAllByRole('listitem')
  expect(items[0]).toHaveTextContent('新規')
  expect(items[0]).toHaveTextContent('線形代数学 › 方程式の基本・2026/12/17')
  expect(within(items[0]).getByRole('link')).toHaveAttribute('href', '/topics/1000')
  expect(items[1]).toHaveTextContent('更新')
})

test('ほかのページに行って戻っても、新着は消えず、取り直さない', async () => {
  let calls = 0
  mockApi({
    ...loggedIn(),
    ...homeApi,
    ...browseApi,
    'GET /home/news/': () => {
      calls += 1
      return { body: calls === 1 ? news : [] }
    },
  })
  const { router } = renderApp('/')

  await screen.findByText('一次方程式の解き方')
  await userEvent.click(screen.getByRole('link', { name: /一次方程式の解き方/ }))
  await screen.findByRole('heading', { name: '一次方程式の解き方' })
  await router.navigate('/')

  expect(await screen.findByRole('region', { name: '新着' })).toHaveTextContent(
    '一次方程式の解き方',
  )
  expect(calls).toBe(1)
})

test('新着がなければ、そう出す', async () => {
  mockApi({ ...loggedIn(), ...homeApi })
  renderApp('/')

  expect(
    await screen.findByText('前回から新しく公開・更新されたページはありません。'),
  ).toBeInTheDocument()
})
