import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { renderApp } from '../../../test/render'
import { loggedOut, mockApi } from '../../../test/server'

async function fillPasswords(first: string, second = first) {
  await userEvent.type(await screen.findByLabelText('新しいパスワード'), first)
  await userEvent.type(screen.getByLabelText('新しいパスワード（確認）'), second)
}

describe('招待', () => {
  test('パスワードを設定するとログイン画面へ進み、お知らせが出る', async () => {
    const { calls } = mockApi({
      ...loggedOut,
      'POST /auth/invitations/accept/': () => ({ status: 204 }),
    })
    const { router } = renderApp('/invite/MQ/abc-123')

    await fillPasswords('new-pass-456')
    await userEvent.click(screen.getByRole('button', { name: '設定する' }))

    expect(await screen.findByText(/パスワードを設定しました/)).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/login')
    expect(calls.find((c) => c.path === '/auth/invitations/accept/')?.body).toEqual({
      uid: 'MQ',
      token: 'abc-123',
      new_password: 'new-pass-456',
    })
  })

  test('2 回の入力が違うと送らない', async () => {
    const { calls } = mockApi(loggedOut)
    renderApp('/invite/MQ/abc-123')

    await fillPasswords('new-pass-456', 'new-pass-789')
    await userEvent.click(screen.getByRole('button', { name: '設定する' }))

    expect(await screen.findByText('1 回目と同じパスワードを入力してください')).toBeInTheDocument()
    expect(calls.some((c) => c.path === '/auth/invitations/accept/')).toBe(false)
  })

  test('リンクが無効なら、管理者に送り直してもらうよう案内する', async () => {
    mockApi({
      ...loggedOut,
      'POST /auth/invitations/accept/': () => ({
        status: 400,
        body: { detail: 'リンクが無効か、有効期限が切れています。', code: 'invalid_link' },
      }),
    })
    renderApp('/invite/MQ/old')

    await fillPasswords('new-pass-456')
    await userEvent.click(screen.getByRole('button', { name: '設定する' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('管理者に招待メールをもう一度')
  })

  test('サーバーがパスワードを弱いと判断したら、その欄にエラーを出す', async () => {
    mockApi({
      ...loggedOut,
      'POST /auth/invitations/accept/': () => ({
        status: 400,
        body: { new_password: ['このパスワードは一般的すぎます。'] },
      }),
    })
    renderApp('/invite/MQ/abc')

    await fillPasswords('password')
    await userEvent.click(screen.getByRole('button', { name: '設定する' }))

    expect(await screen.findByText('このパスワードは一般的すぎます。')).toBeInTheDocument()
  })
})

describe('パスワードの再設定', () => {
  test('メールアドレスを送ると、アカウントの有無が分からない文を出す', async () => {
    mockApi({ ...loggedOut, 'POST /auth/password-reset/': () => ({ status: 204 }) })
    renderApp('/password-reset')

    await userEvent.type(await screen.findByLabelText('メールアドレス'), 'taro@example.com')
    await userEvent.click(screen.getByRole('button', { name: 'メールを送る' }))

    expect(await screen.findByRole('status')).toHaveTextContent('アカウントがあれば')
  })

  test('ログイン画面からたどれる', async () => {
    mockApi(loggedOut)
    const { router } = renderApp('/login')

    await userEvent.click(await screen.findByRole('link', { name: 'パスワードを忘れた' }))

    expect(router.state.location.pathname).toBe('/password-reset')
  })

  test('リンクから新しいパスワードを設定する', async () => {
    mockApi({ ...loggedOut, 'POST /auth/password-reset/confirm/': () => ({ status: 204 }) })
    const { router } = renderApp('/password-reset/MQ/abc')

    await fillPasswords('new-pass-456')
    await userEvent.click(screen.getByRole('button', { name: '変更する' }))

    expect(await screen.findByText(/パスワードを設定しました/)).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/login')
  })

  test('無効なリンクなら、メールを送り直すリンクを出す', async () => {
    mockApi({
      ...loggedOut,
      'POST /auth/password-reset/confirm/': () => ({
        status: 400,
        body: { detail: 'x', code: 'invalid_link' },
      }),
    })
    renderApp('/password-reset/MQ/old')

    await fillPasswords('new-pass-456')
    await userEvent.click(screen.getByRole('button', { name: '変更する' }))

    expect(await screen.findByRole('link', { name: 'もう一度メールを送る' })).toBeInTheDocument()
  })
})
