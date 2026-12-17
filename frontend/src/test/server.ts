import { vi } from 'vitest'

type Handler = (request: { body: unknown; init: RequestInit }) => {
  status?: number
  body?: unknown
}

/**
 * fetch を差し替えて、API の応答を決める。キーは "POST /auth/login/" の形。
 * 登録していない API は 404 を返す。呼ばれた記録は calls で見る。
 */
export function mockApi(handlers: Record<string, Handler>) {
  const calls: {
    method: string
    path: string
    url: string
    body: unknown
    headers: HeadersInit | undefined
  }[] = []
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init: RequestInit = {}) => {
    const url = typeof input === 'string' ? input : input.toString()
    const path = url.replace(/^\/api\/v1/, '').split('?')[0]
    const method = init.method ?? 'GET'
    const body =
      typeof init.body === 'string' ? JSON.parse(init.body) : ((init.body as unknown) ?? undefined)
    calls.push({ method, path, url, body, headers: init.headers })
    const handler =
      handlers[`${method} ${path}`] ?? handlers[`${method} ${url.replace(/^\/api\/v1/, '')}`]
    const result = handler
      ? handler({ body, init })
      : { status: 404, body: { detail: '見つかりません。' } }
    const status = result.status ?? 200
    return new Response(status === 204 ? null : JSON.stringify(result.body ?? {}), {
      status,
      headers: { 'Content-Type': 'application/json' },
    })
  })
  vi.stubGlobal('fetch', fetchMock)
  return { calls, fetchMock }
}

export const testUser = {
  id: 1,
  email: 'taro@example.com',
  display_name: 'たろう',
  is_staff: false,
}
export const testStaff = {
  id: 2,
  email: 'admin@example.com',
  display_name: '管理者',
  is_staff: true,
}

/** ログインしている状態（リフレッシュが成功する）の API。 */
export function loggedIn(user: typeof testUser = testUser) {
  return {
    'POST /auth/refresh/': () => ({ body: { access: 'access-token', user } }),
  }
}

/** ログインしていない状態の API。 */
export const loggedOut = {
  'POST /auth/refresh/': () => ({
    status: 401,
    body: { detail: 'ログインの有効期限が切れました。' },
  }),
}

export const testFields = [
  { id: 3, name: '専門' },
  { id: 1, name: '数学' },
]

export const testSubjects = [
  {
    id: 10,
    name: '電気回路',
    year_level: 1,
    term: 'second',
    term_label: '後期',
    field: testFields[0],
    units: [{ id: 100, title: '直流回路', order: 1 }],
  },
  {
    id: 11,
    name: '線形代数学',
    year_level: 1,
    term: 'second',
    term_label: '後期',
    field: testFields[1],
    units: [
      { id: 101, title: '方程式の基本', order: 1 },
      { id: 102, title: '行列', order: 2 },
    ],
  },
  {
    id: 12,
    name: '電磁気学',
    year_level: 2,
    term: 'first',
    term_label: '前期',
    field: testFields[1],
    units: [],
  },
]

/** ホームを開くのに要る API。 */
export const homeApi = {
  'GET /fields/': () => ({ body: testFields }),
  'GET /subjects/': () => ({ body: testSubjects }),
}
