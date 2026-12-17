import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'

import { renderApp } from '../../../test/render'
import { browseApi, loggedIn, mockApi, testComment, testStaff } from '../../../test/server'

function section() {
  return within(screen.getByRole('region', { name: /コメント/ }))
}

test('コメントと返信を並べ、件数を出す', async () => {
  mockApi({
    ...loggedIn(),
    ...browseApi,
    'GET /topics/1000/comments/': () => ({
      body: [
        testComment({
          replies: [{ ...testComment({ id: 2, author_name: 'たろう', body: '私もそう思う' }) }],
        }),
        testComment({ id: 3, is_deleted: true, author_name: null, body: '' }),
      ],
    }),
  })
  renderApp('/topics/1000')

  expect(await screen.findByText('ここ誤植では？')).toBeInTheDocument()
  expect(screen.getByText('私もそう思う')).toBeInTheDocument()
  expect(screen.getByText('削除されたコメント')).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: 'コメント 2' })).toBeInTheDocument()
})

test('他人のコメントには編集と削除がなく、HTML は文字のまま出す', async () => {
  mockApi({
    ...loggedIn(),
    ...browseApi,
    'GET /topics/1000/comments/': () => ({
      body: [testComment({ body: '<b>太字</b>\n2 行目' })],
    }),
  })
  renderApp('/topics/1000')

  const body = await screen.findByText(/<b>太字<\/b>/)
  expect(body.querySelector('b')).toBeNull()
  expect(body.textContent).toContain('\n2 行目')
  expect(section().queryByRole('button', { name: '編集' })).not.toBeInTheDocument()
  expect(section().queryByRole('button', { name: '削除' })).not.toBeInTheDocument()
})

test('コメントを書くと送り、一覧を取り直す', async () => {
  let comments: unknown[] = []
  const { calls } = mockApi({
    ...loggedIn(),
    ...browseApi,
    'GET /topics/1000/comments/': () => ({ body: comments }),
    'POST /topics/1000/comments/': ({ body }) => {
      comments = [testComment({ body: (body as { body: string }).body, is_mine: true })]
      return { status: 201, body: comments[0] }
    },
  })
  renderApp('/topics/1000')

  await userEvent.type(await screen.findByLabelText('コメントを書く'), '式の符号が逆です')
  await userEvent.click(screen.getByRole('button', { name: '送信' }))

  expect(await screen.findByText('式の符号が逆です', { selector: 'p' })).toBeInTheDocument()
  expect(calls.find((c) => c.method === 'POST' && c.path.endsWith('/comments/'))?.body).toEqual({
    body: '式の符号が逆です',
  })
})

test('返信は、そのコメントを親にして送る', async () => {
  const { calls } = mockApi({
    ...loggedIn(),
    ...browseApi,
    'GET /topics/1000/comments/': () => ({ body: [testComment({ id: 9 })] }),
    'POST /topics/1000/comments/': () => ({ status: 201, body: testComment({ id: 10 }) }),
  })
  renderApp('/topics/1000')

  await userEvent.click(await screen.findByRole('button', { name: '返信' }))
  await userEvent.type(screen.getByLabelText('返信'), 'ありがとう')
  await userEvent.click(screen.getByRole('button', { name: '返信する' }))

  await waitFor(() =>
    expect(calls.find((c) => c.method === 'POST' && c.path.endsWith('/comments/'))?.body).toEqual({
      body: 'ありがとう',
      parent: 9,
    }),
  )
})

test('自分のコメントは編集と削除ができる', async () => {
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  const { calls } = mockApi({
    ...loggedIn(),
    ...browseApi,
    'GET /topics/1000/comments/': () => ({
      body: [testComment({ id: 5, is_mine: true, can_delete: true })],
    }),
    'PATCH /comments/5/': () => ({ body: testComment({ id: 5 }) }),
    'DELETE /comments/5/': () => ({ status: 204 }),
  })
  renderApp('/topics/1000')

  await userEvent.click(await screen.findByRole('button', { name: '編集' }))
  const field = screen.getByLabelText('コメントを編集')
  await userEvent.clear(field)
  await userEvent.type(field, '直しました')
  await userEvent.click(screen.getByRole('button', { name: '保存' }))
  await waitFor(() =>
    expect(calls.find((c) => c.method === 'PATCH')?.body).toEqual({ body: '直しました' }),
  )

  await userEvent.click(await screen.findByRole('button', { name: '削除' }))
  await waitFor(() => expect(calls.some((c) => c.method === 'DELETE')).toBe(true))
})

test('管理者には他人のコメントの削除が出る', async () => {
  mockApi({
    ...loggedIn(testStaff),
    ...browseApi,
    'GET /topics/1000/comments/': () => ({ body: [testComment({ can_delete: true })] }),
  })
  renderApp('/topics/1000')

  expect(await screen.findByRole('button', { name: '削除' })).toBeInTheDocument()
  expect(section().queryByRole('button', { name: '編集' })).not.toBeInTheDocument()
})

test('書きすぎ（429）のときは、待つよう案内する', async () => {
  mockApi({
    ...loggedIn(),
    ...browseApi,
    'POST /topics/1000/comments/': () => ({ status: 429, body: { detail: 'x' } }),
  })
  renderApp('/topics/1000')

  await userEvent.type(await screen.findByLabelText('コメントを書く'), 'a')
  await userEvent.click(screen.getByRole('button', { name: '送信' }))

  expect(await screen.findByText(/短い時間に書き込みすぎです/)).toBeInTheDocument()
})
