import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { renderApp } from '../../../test/render'
import { homeApi, loggedIn, mockApi, testEditorTopic, testStaff } from '../../../test/server'

const staffApi = { ...loggedIn(testStaff), ...homeApi }

test('管理者でなければ編集画面に入れず、ホームへ送られる', async () => {
  mockApi({ ...loggedIn(), ...homeApi })
  const { router } = renderApp('/editor/topics/new')

  await screen.findByRole('search')
  expect(router.state.location.pathname).toBe('/')
})

test('下書きの一覧から編集へ進める', async () => {
  mockApi({
    ...staffApi,
    'GET /editor/topics/': () => ({
      body: { count: 1, next: null, previous: null, results: [testEditorTopic] },
    }),
  })
  renderApp('/editor')

  const link = await screen.findByRole('link', { name: /一次方程式の解き方/ })
  expect(link).toHaveAttribute('href', '/editor/topics/1000')
  expect(screen.getByRole('link', { name: '新しいテーマ' })).toHaveAttribute(
    'href',
    '/editor/topics/new',
  )
})

test('新しいテーマを書くとプレビューに出て、保存すると編集の URL に移る', async () => {
  const { calls } = mockApi({
    ...staffApi,
    'POST /editor/topics/': ({ body }) => ({
      status: 201,
      body: { ...testEditorTopic, ...(body as object), id: 2000, unit: testEditorTopic.unit },
    }),
    'GET /editor/topics/2000/': () => ({ body: { ...testEditorTopic, id: 2000 } }),
  })
  const { router } = renderApp('/editor/topics/new')

  await userEvent.selectOptions(
    await screen.findByLabelText('単元'),
    await screen.findByRole('option', { name: '線形代数学 › 方程式の基本' }),
  )
  await userEvent.type(screen.getByLabelText('タイトル'), '二次方程式')
  await userEvent.type(screen.getByLabelText('本文（Markdown と数式）'), '解は $x = 1$')

  const preview = screen.getByRole('region', { name: 'プレビュー' })
  await waitFor(() => expect(preview).toHaveTextContent('二次方程式'))
  await waitFor(() => expect(preview.querySelector('.katex')).not.toBeNull())

  await userEvent.click(screen.getByRole('button', { name: '保存' }))

  await waitFor(() => expect(router.state.location.pathname).toBe('/editor/topics/2000'))
  expect(calls.find((c) => c.method === 'POST' && c.path === '/editor/topics/')?.body).toEqual({
    unit: 101,
    title: '二次方程式',
    order: 1,
    body: '解は $x = 1$',
    status: 'draft',
    questions: [],
  })
  expect(await screen.findByText('下書きを保存しました。')).toBeInTheDocument()
})

test('数式のエラーがあると、場所と式を出して保存させない', async () => {
  const { calls } = mockApi({
    ...staffApi,
    'GET /editor/topics/1000/': () => ({ body: testEditorTopic }),
  })
  renderApp('/editor/topics/1000')

  const body = await screen.findByLabelText('本文（Markdown と数式）')
  await userEvent.clear(body)
  await userEvent.type(body, '一行目{Enter}{Enter}壊れた $\\fracc{{1}{{2}$')

  const alert = await screen.findByRole('alert')
  expect(alert).toHaveTextContent('数式のエラーが 1 件')
  expect(alert).toHaveTextContent('本文 の 3 行目')
  expect(alert).toHaveTextContent('\\fracc{1}{2}')
  expect(screen.getByRole('button', { name: '保存' })).toBeDisabled()
  expect(calls.some((c) => c.method === 'PUT')).toBe(false)
})

test('確認問題の数式のエラーも見つける', async () => {
  mockApi({ ...staffApi, 'GET /editor/topics/1000/': () => ({ body: testEditorTopic }) })
  renderApp('/editor/topics/1000')

  await userEvent.click(await screen.findByRole('tab', { name: '確認問題（1）' }))
  const answer = screen.getByLabelText('解答と解説')
  await userEvent.clear(answer)
  await userEvent.type(answer, '$x ＝ 2$')

  expect(await screen.findByRole('alert')).toHaveTextContent('問 1 の解答と解説')
  expect(screen.getByRole('button', { name: '保存' })).toBeDisabled()
})

test('【要確認】が残っていると公開では保存できない', async () => {
  mockApi({
    ...staffApi,
    'GET /editor/topics/1000/': () => ({
      body: { ...testEditorTopic, body: '本文【要確認: 式】' },
    }),
  })
  renderApp('/editor/topics/1000')

  await userEvent.click(await screen.findByLabelText('公開'))

  expect(screen.getByText('【要確認】が残っているので公開できません')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: '保存' })).toBeDisabled()
})

test('図の名前が残っていると公開では保存できない', async () => {
  mockApi({
    ...staffApi,
    'GET /editor/topics/1000/': () => ({
      body: { ...testEditorTopic, body: '![グラフ](image:u1t1-fig1)' },
    }),
  })
  renderApp('/editor/topics/1000')

  await userEvent.click(await screen.findByLabelText('公開'))

  expect(
    screen.getByText('図の名前（image:名前）が残っているので公開できません'),
  ).toBeInTheDocument()
  expect(screen.getByRole('button', { name: '保存' })).toBeDisabled()
})

test('既存のテーマを読み込み、確認問題を足して並べ替え、保存する', async () => {
  const { calls } = mockApi({
    ...staffApi,
    'GET /editor/topics/1000/': () => ({ body: testEditorTopic }),
    'PUT /editor/topics/1000/': ({ body }) => ({
      body: { ...testEditorTopic, ...(body as object), unit: testEditorTopic.unit },
    }),
  })
  renderApp('/editor/topics/1000')

  expect(await screen.findByLabelText('タイトル')).toHaveValue('一次方程式の解き方')
  await userEvent.click(screen.getByRole('tab', { name: '確認問題（1）' }))
  await userEvent.click(screen.getByRole('button', { name: '確認問題を足す' }))
  const second = screen.getByRole('group', { name: '問 2' })
  await userEvent.type(within(second).getByLabelText('問題'), '新しい問題')
  await userEvent.type(within(second).getByLabelText('解答と解説'), '新しい答え')
  await userEvent.click(within(second).getByRole('button', { name: '上へ' }))
  await userEvent.click(screen.getByLabelText('公開'))
  await userEvent.click(screen.getByRole('button', { name: '保存' }))

  expect(await screen.findByText('公開しました。')).toBeInTheDocument()
  expect(calls.find((c) => c.method === 'PUT')?.body).toMatchObject({
    status: 'published',
    questions: [
      { question: '新しい問題', answer: '新しい答え' },
      { question: '$3x = 6$ を解け。', answer: '$x = 2$' },
    ],
  })
})
