import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { renderApp } from '../../../test/render'
import { loggedIn, mockApi, testUser } from '../../../test/server'

function section(name: string) {
  return within(screen.getByRole('region', { name }))
}

test('表示名を変更する', async () => {
  const { calls } = mockApi({
    ...loggedIn(),
    'PATCH /me/': ({ body }) => ({ body: { ...testUser, ...(body as object) } }),
  })
  renderApp('/settings')

  const field = await screen.findByLabelText('表示名')
  await userEvent.clear(field)
  await userEvent.type(field, 'はなこ')
  await userEvent.click(screen.getByRole('button', { name: '表示名を変更' }))

  expect(await screen.findByText('表示名を変更しました。')).toBeInTheDocument()
  expect(calls.find((c) => c.method === 'PATCH')?.body).toEqual({ display_name: 'はなこ' })
})

test('今のパスワードが違うと、その欄にエラーを出す', async () => {
  mockApi({
    ...loggedIn(),
    'POST /me/password/': () => ({
      status: 400,
      body: { current_password: ['今のパスワードが違います。'] },
    }),
  })
  renderApp('/settings')

  const form = await screen.findByRole('region', { name: 'パスワード' })
  await userEvent.type(within(form).getByLabelText('今のパスワード'), 'wrong')
  await userEvent.type(within(form).getByLabelText('新しいパスワード'), 'new-pass-456')
  await userEvent.type(within(form).getByLabelText('新しいパスワード（確認）'), 'new-pass-456')
  await userEvent.click(within(form).getByRole('button', { name: 'パスワードを変更' }))

  expect(await screen.findByText('今のパスワードが違います。')).toBeInTheDocument()
})

test('パスワードを変更する', async () => {
  mockApi({
    ...loggedIn(),
    'POST /me/password/': () => ({ body: { access: 'new', user: testUser } }),
  })
  renderApp('/settings')

  const form = await screen.findByRole('region', { name: 'パスワード' })
  await userEvent.type(within(form).getByLabelText('今のパスワード'), 'old-pass-123')
  await userEvent.type(within(form).getByLabelText('新しいパスワード'), 'new-pass-456')
  await userEvent.type(within(form).getByLabelText('新しいパスワード（確認）'), 'new-pass-456')
  await userEvent.click(within(form).getByRole('button', { name: 'パスワードを変更' }))

  expect(await screen.findByText(/パスワードを変更しました/)).toBeInTheDocument()
})

test('ログアウトするとログイン画面に戻る', async () => {
  mockApi({ ...loggedIn(), 'POST /auth/logout/': () => ({ status: 204 }) })
  const { router } = renderApp('/settings')

  await screen.findByRole('heading', { name: '設定' })
  await userEvent.click(section('ログアウト').getByRole('button', { name: 'ログアウト' }))

  expect(await screen.findByRole('heading', { name: 'ログイン' })).toBeInTheDocument()
  expect(router.state.location.pathname).toBe('/login')
})

test('アカウントの削除は、確認にチェックするまで押せず、削除するとログイン画面へ戻る', async () => {
  const { calls } = mockApi({ ...loggedIn(), 'POST /me/delete/': () => ({ status: 204 }) })
  const { router } = renderApp('/settings')

  await screen.findByRole('heading', { name: '設定' })
  const form = section('アカウントの削除')
  const button = form.getByRole('button', { name: 'アカウントを削除' })
  expect(button).toBeDisabled()

  await userEvent.type(form.getByLabelText('パスワード'), 'secret-pass')
  await userEvent.click(form.getByLabelText('元に戻せないことを理解しました'))
  await userEvent.click(button)

  expect(await screen.findByText('アカウントを削除しました。')).toBeInTheDocument()
  expect(router.state.location.pathname).toBe('/login')
  expect(calls.find((c) => c.path === '/me/delete/')?.body).toEqual({ password: 'secret-pass' })
})

test('削除のパスワードが違うとエラーを出し、削除しない', async () => {
  mockApi({
    ...loggedIn(),
    'POST /me/delete/': () => ({ status: 400, body: { password: ['パスワードが違います。'] } }),
  })
  const { router } = renderApp('/settings')

  await screen.findByRole('heading', { name: '設定' })
  const form = section('アカウントの削除')
  await userEvent.type(form.getByLabelText('パスワード'), 'wrong')
  await userEvent.click(form.getByLabelText('元に戻せないことを理解しました'))
  await userEvent.click(form.getByRole('button', { name: 'アカウントを削除' }))

  expect(await screen.findByText('パスワードが違います。')).toBeInTheDocument()
  expect(router.state.location.pathname).toBe('/settings')
})
