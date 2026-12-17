import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { renderApp } from '../../../test/render'
import { browseApi, loggedIn, mockApi } from '../../../test/server'

test('スターを付けると数が増え、もう一度押すと外れる', async () => {
  const { calls } = mockApi({
    ...loggedIn(),
    ...browseApi,
    'PUT /topics/1000/star/': () => ({ body: { starred: true, star_count: 4 } }),
    'DELETE /topics/1000/star/': () => ({ body: { starred: false, star_count: 3 } }),
  })
  renderApp('/topics/1000')

  const button = await screen.findByRole('button', { name: 'スターを付ける' })
  expect(button).toHaveTextContent('3')
  expect(button).toHaveAttribute('aria-pressed', 'false')

  await userEvent.click(button)
  const pressed = await screen.findByRole('button', { name: 'スターを外す' })
  expect(pressed).toHaveTextContent('4')
  expect(pressed).toHaveAttribute('aria-pressed', 'true')

  await userEvent.click(pressed)
  await waitFor(() =>
    expect(screen.getByRole('button', { name: 'スターを付ける' })).toHaveTextContent('3'),
  )
  expect(calls.filter((c) => c.path === '/topics/1000/star/').map((c) => c.method)).toEqual([
    'PUT',
    'DELETE',
  ])
})

test('失敗したら元に戻す', async () => {
  mockApi({
    ...loggedIn(),
    ...browseApi,
    'PUT /topics/1000/star/': () => ({ status: 500, body: { detail: 'x' } }),
  })
  renderApp('/topics/1000')

  await userEvent.click(await screen.findByRole('button', { name: 'スターを付ける' }))

  await waitFor(() =>
    expect(screen.getByRole('button', { name: 'スターを付ける' })).toHaveTextContent('3'),
  )
})
