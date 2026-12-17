import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { renderApp } from '../../../test/render'
import { loggedIn, loggedOut, mockApi, testUser } from '../../../test/server'

test('ログインしていないとログイン画面へ送られる', async () => {
  mockApi(loggedOut)

  const { router } = renderApp('/')

  expect(await screen.findByRole('heading', { name: 'ログイン' })).toBeInTheDocument()
  expect(router.state.location.pathname).toBe('/login')
})

test('ログインしているとホームが出る（再読み込みしてもログインが保たれる）', async () => {
  mockApi(loggedIn())

  renderApp('/')

  expect(await screen.findByText('たろう さん')).toBeInTheDocument()
})

test('空のまま送ると入力欄ごとにエラーが出る', async () => {
  mockApi(loggedOut)
  renderApp('/login')

  await userEvent.click(await screen.findByRole('button', { name: 'ログイン' }))

  expect(await screen.findByText('メールアドレスを入力してください')).toBeInTheDocument()
  expect(screen.getByText('パスワードを入力してください')).toBeInTheDocument()
})

test('ログインに成功するとホームへ進む', async () => {
  const { calls } = mockApi({
    ...loggedOut,
    'POST /auth/login/': () => ({ body: { access: 'access', user: testUser } }),
  })
  const { router } = renderApp('/login')

  await userEvent.type(await screen.findByLabelText('メールアドレス'), 'taro@example.com')
  await userEvent.type(screen.getByLabelText('パスワード'), 'secret-pass')
  await userEvent.click(screen.getByRole('button', { name: 'ログイン' }))

  expect(await screen.findByText('たろう さん')).toBeInTheDocument()
  expect(router.state.location.pathname).toBe('/')
  expect(calls.find((c) => c.path === '/auth/login/')?.body).toEqual({
    email: 'taro@example.com',
    password: 'secret-pass',
  })
})

test('ログインに失敗するとサーバーのメッセージを出す', async () => {
  mockApi({
    ...loggedOut,
    'POST /auth/login/': () => ({
      status: 400,
      body: { detail: 'メールアドレスかパスワードが違います。' },
    }),
  })
  renderApp('/login')

  await userEvent.type(await screen.findByLabelText('メールアドレス'), 'taro@example.com')
  await userEvent.type(screen.getByLabelText('パスワード'), 'wrong')
  await userEvent.click(screen.getByRole('button', { name: 'ログイン' }))

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'メールアドレスかパスワードが違います。',
  )
})

test('ログアウトするとログイン画面に戻る', async () => {
  mockApi({ ...loggedIn(), 'POST /auth/logout/': () => ({ status: 204 }) })
  const { router } = renderApp('/')

  await userEvent.click(await screen.findByRole('button', { name: 'ログアウト' }))

  expect(await screen.findByRole('heading', { name: 'ログイン' })).toBeInTheDocument()
  expect(router.state.location.pathname).toBe('/login')
})
