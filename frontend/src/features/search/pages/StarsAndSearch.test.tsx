import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { renderApp } from '../../../test/render'
import { browseApi, loggedIn, mockApi, topicListPage } from '../../../test/server'

test('単元のページの並び替えは URL に入り、API に条件を付ける', async () => {
  const { calls } = mockApi({ ...loggedIn(), ...browseApi })
  const { router } = renderApp('/units/101')

  expect(await screen.findByLabelText('スター 5')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'スターが多い順' }))

  expect(router.state.location.search).toBe('?ordering=stars')
  await waitFor(() =>
    expect(calls.some((c) => c.url === '/api/v1/units/101/?ordering=stars')).toBe(true),
  )
})

test('スターの一覧に、どこのテーマかとスターの数を出す', async () => {
  mockApi({
    ...loggedIn(),
    'GET /stars/': () => ({ body: topicListPage(['一次方程式', '行列の積']) }),
  })
  renderApp('/stars')

  const link = await screen.findByRole('link', { name: /一次方程式/ })
  expect(link).toHaveAttribute('href', '/topics/3000')
  expect(within(link).getByText('線形代数学 › 方程式の基本')).toBeInTheDocument()
  expect(screen.getByLabelText('スター 1')).toBeInTheDocument()
})

test('スターがなければ、そう出す', async () => {
  mockApi({ ...loggedIn(), 'GET /stars/': () => ({ body: topicListPage([]) }) })
  renderApp('/stars')

  expect(await screen.findByText(/スターを付けたテーマはまだありません/)).toBeInTheDocument()
})

test('次のページへ進むと URL と API に page が付く', async () => {
  const { calls } = mockApi({
    ...loggedIn(),
    'GET /stars/': () => ({ body: topicListPage(['A'], { next: '/api/v1/stars/?page=2' }) }),
  })
  const { router } = renderApp('/stars')

  await userEvent.click(await screen.findByRole('button', { name: '次へ' }))

  expect(router.state.location.search).toBe('?page=2')
  await waitFor(() => expect(calls.some((c) => c.url === '/api/v1/stars/?page=2')).toBe(true))
})

test('検索結果を件数と一緒に出し、並び替えられる', async () => {
  const { calls } = mockApi({
    ...loggedIn(),
    'GET /search/': () => ({ body: topicListPage(['行列の積', '逆行列']) }),
  })
  const { router } = renderApp('/search?q=%E8%A1%8C%E5%88%97')

  expect(await screen.findByText('「行列」の検索結果 2 件')).toBeInTheDocument()
  expect(screen.getByRole('searchbox', { name: '検索' })).toHaveValue('行列')
  await userEvent.click(screen.getByRole('button', { name: 'スターが多い順' }))

  expect(router.state.location.search).toContain('ordering=stars')
  await waitFor(() =>
    expect(calls.some((c) => c.url === '/api/v1/search/?q=%E8%A1%8C%E5%88%97&ordering=stars')).toBe(
      true,
    ),
  )
})

test('見つからなければ、そう出す', async () => {
  mockApi({ ...loggedIn(), 'GET /search/': () => ({ body: topicListPage([]) }) })
  renderApp('/search?q=zzz')

  expect(await screen.findByText('「zzz」に合うテーマは見つかりませんでした。')).toBeInTheDocument()
})
