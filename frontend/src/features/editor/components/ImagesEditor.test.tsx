import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'

import { renderApp } from '../../../test/render'
import { homeApi, loggedIn, mockApi, testEditorTopic, testStaff } from '../../../test/server'

const staffApi = { ...loggedIn(testStaff), ...homeApi }

beforeEach(() => {
  vi.stubGlobal('URL', { ...URL, createObjectURL: () => 'blob:zu', revokeObjectURL: vi.fn() })
})

test('新しいテーマでは、先に保存するよう案内する', async () => {
  mockApi(staffApi)
  renderApp('/editor/topics/new')

  await userEvent.click(await screen.findByRole('tab', { name: '図（0）' }))

  expect(screen.getByText(/一度「下書き」で保存してから/)).toBeInTheDocument()
})

test('画像をアップロードすると一覧に足され、貼る文字列が出る', async () => {
  const { calls } = mockApi({
    ...staffApi,
    'GET /editor/topics/1000/': () => ({ body: testEditorTopic }),
    'POST /editor/topics/1000/images/': () => ({
      status: 201,
      body: { id: 55, alt: 'グラフ', markdown: '![グラフ](image:55)' },
    }),
    'GET /topic-images/55/': () => ({ body: {} }),
  })
  renderApp('/editor/topics/1000')

  await userEvent.click(await screen.findByRole('tab', { name: '図（0）' }))
  const file = new File(['png'], 'zu.png', { type: 'image/png' })
  await userEvent.upload(screen.getByLabelText(/画像（PNG/), file)
  await userEvent.type(screen.getByLabelText('図の説明'), 'グラフ')
  await userEvent.click(screen.getByRole('button', { name: 'アップロード' }))

  expect(await screen.findByText('![グラフ](image:55)', { selector: 'code' })).toBeInTheDocument()
  const upload = calls.find((c) => c.path === '/editor/topics/1000/images/')
  expect(upload?.body).toBeInstanceOf(FormData)
  expect((upload?.body as FormData).get('alt')).toBe('グラフ')
})

test('説明がないとアップロードしない', async () => {
  const { calls } = mockApi({
    ...staffApi,
    'GET /editor/topics/1000/': () => ({ body: testEditorTopic }),
  })
  renderApp('/editor/topics/1000')

  await userEvent.click(await screen.findByRole('tab', { name: '図（0）' }))
  await userEvent.upload(
    screen.getByLabelText(/画像（PNG/),
    new File(['x'], 'zu.png', { type: 'image/png' }),
  )
  await userEvent.click(screen.getByRole('button', { name: 'アップロード' }))

  expect(await screen.findByText('図の説明を入力してください。')).toBeInTheDocument()
  expect(calls.some((c) => c.path.endsWith('/images/'))).toBe(false)
})

test('貼る文字列をコピーし、図を削除できる', async () => {
  const writeText = vi.fn(async () => {})
  Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true })
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  const { calls } = mockApi({
    ...staffApi,
    'GET /editor/topics/1000/': () => ({
      body: { ...testEditorTopic, images: [{ id: 7, alt: '回路図' }] },
    }),
    'GET /topic-images/7/': () => ({ body: {} }),
    'DELETE /editor/images/7/': () => ({ status: 204 }),
  })
  renderApp('/editor/topics/1000')

  await userEvent.click(await screen.findByRole('tab', { name: '図（1）' }))
  const item = screen.getByText('![回路図](image:7)').closest('li')!
  await userEvent.click(within(item).getByRole('button', { name: 'コピー' }))
  expect(writeText).toHaveBeenCalledWith('![回路図](image:7)')

  await userEvent.click(within(item).getByRole('button', { name: '削除' }))
  await waitFor(() => expect(screen.queryByText('![回路図](image:7)')).not.toBeInTheDocument())
  expect(calls.some((c) => c.method === 'DELETE' && c.path === '/editor/images/7/')).toBe(true)
})
