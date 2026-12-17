import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { renderApp } from '../../../test/render'
import { homeApi, loggedIn, mockApi } from '../../../test/server'

test('教科を回生ごとに並べる', async () => {
  mockApi({ ...loggedIn(), ...homeApi })
  renderApp('/')

  const year1 = await screen.findByRole('region', { name: '1 回生' })
  expect(
    within(year1)
      .getAllByRole('button')
      .map((b) => b.textContent),
  ).toEqual([expect.stringContaining('電気回路'), expect.stringContaining('線形代数学')])
  expect(screen.getByRole('region', { name: '2 回生' })).toHaveTextContent('電磁気学')
  expect(within(year1).getByText('後期・数学')).toBeInTheDocument()
})

test('教科をクリックすると単元の一覧が開き、もう一度で閉じる', async () => {
  mockApi({ ...loggedIn(), ...homeApi })
  renderApp('/')

  const subject = await screen.findByRole('button', { name: /線形代数学/ })
  expect(subject).toHaveAttribute('aria-expanded', 'false')
  expect(screen.queryByRole('link', { name: '行列' })).not.toBeInTheDocument()

  await userEvent.hover(subject)
  expect(subject).toHaveAttribute('aria-expanded', 'false')

  await userEvent.click(subject)
  expect(subject).toHaveAttribute('aria-expanded', 'true')
  expect(screen.getByRole('link', { name: '行列' })).toHaveAttribute('href', '/units/102')

  await userEvent.click(subject)
  expect(subject).toHaveAttribute('aria-expanded', 'false')
})

test('単元のない教科は、そう出す', async () => {
  mockApi({ ...loggedIn(), ...homeApi })
  renderApp('/')

  await userEvent.click(await screen.findByRole('button', { name: /電磁気学/ }))

  expect(screen.getByText('単元はまだありません')).toBeInTheDocument()
})

test('回生と分野で絞り込むと、API に条件を付けて URL にも入れる', async () => {
  const { calls } = mockApi({ ...loggedIn(), ...homeApi })
  const { router } = renderApp('/')

  const years = await screen.findByRole('group', { name: '回生' })
  await userEvent.click(within(years).getByRole('button', { name: '2' }))
  const fields = screen.getByRole('group', { name: '分野' })
  await userEvent.click(await within(fields).findByRole('button', { name: '数学' }))

  await waitFor(() =>
    expect(calls.filter((c) => c.path === '/subjects/').at(-1)?.url).toBe(
      '/api/v1/subjects/?year_level=2&field=1',
    ),
  )
  expect(router.state.location.search).toBe('?year=2&field=1')
  expect(within(years).getByRole('button', { name: '2' })).toHaveAttribute('aria-pressed', 'true')
})

test('検索欄から検索結果へ進む', async () => {
  mockApi({ ...loggedIn(), ...homeApi })
  const { router } = renderApp('/')

  await userEvent.type(await screen.findByRole('searchbox', { name: '検索' }), '行列{Enter}')

  expect(router.state.location.pathname).toBe('/search')
  expect(router.state.location.search).toBe('?q=%E8%A1%8C%E5%88%97')
})
