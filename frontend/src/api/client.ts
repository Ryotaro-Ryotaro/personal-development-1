/**
 * API との通信を 1 か所にまとめたもの。
 *
 * - アクセストークンはこのモジュールの変数（メモリ）にだけ持つ。localStorage には入れない
 * - リフレッシュトークンは httpOnly の Cookie にあり、JavaScript からは読めない
 * - 401 が返ったら 1 回だけリフレッシュして、同じリクエストをやり直す
 */
import type { Me } from './types'
import { fetchWaitingForServer } from './waking'

const BASE = '/api/v1'

export type Session =
  | { status: 'loading' }
  | { status: 'anonymous' }
  | { status: 'authenticated'; user: Me }
  // 起動時にサーバーへつながらなかった（オフライン、またはサーバーの障害）。ログインしているかどうか分からない
  | { status: 'offline' }

let accessToken: string | null = null
let session: Session = { status: 'loading' }
let refreshing: Promise<Me | null> | null = null
const listeners = new Set<() => void>()

function setSessionState(next: Session) {
  session = next
  listeners.forEach((listener) => listener())
}

export function getSession(): Session {
  return session
}

export function subscribeSession(listener: () => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function startSession(access: string, user: Me) {
  accessToken = access
  setSessionState({ status: 'authenticated', user })
}

export function endSession() {
  accessToken = null
  setSessionState({ status: 'anonymous' })
}

/** 自分の情報（表示名など）が変わったときに、ログインの状態にも反映する。 */
export function updateSessionUser(user: Me) {
  if (session.status === 'authenticated') setSessionState({ status: 'authenticated', user })
}

/** オフラインからの再接続を試す前に、起動時の状態に戻す。 */
export function retrySession() {
  if (session.status === 'offline') setSessionState({ status: 'loading' })
}

/** テストのために最初の状態に戻す。 */
export function resetSessionForTests() {
  accessToken = null
  refreshing = null
  session = { status: 'loading' }
  listeners.clear()
}

export class ApiError extends Error {
  readonly status: number
  readonly data: unknown

  constructor(status: number, data: unknown) {
    super(apiErrorMessage(data) ?? `API のエラー（${status}）`)
    this.status = status
    this.data = data
  }

  /** 入力欄ごとのエラー（DRF の {"field": ["..."]} の形）を取り出す。 */
  fieldErrors(): Record<string, string> {
    const result: Record<string, string> = {}
    if (this.data && typeof this.data === 'object') {
      for (const [key, value] of Object.entries(this.data)) {
        if (Array.isArray(value) && typeof value[0] === 'string') result[key] = value[0]
      }
    }
    return result
  }
}

function apiErrorMessage(data: unknown): string | null {
  if (data && typeof data === 'object' && 'detail' in data && typeof data.detail === 'string') {
    return data.detail
  }
  return null
}

/**
 * Cookie のリフレッシュトークンで、アクセストークンを取り直す。
 * 同時に何回呼ばれても通信は 1 回だけにする（リフレッシュトークンは 1 回使うと無効になるため）。
 */
export function refreshSession(): Promise<Me | null> {
  if (!refreshing) {
    refreshing = (async () => {
      try {
        const response = await fetchWaitingForServer(`${BASE}/auth/refresh/`, {
          method: 'POST',
          credentials: 'same-origin',
        })
        if (response.status === 400 || response.status === 401 || response.status === 403) {
          // ログインが切れている（Cookie がない、期限切れ、無効）
          endSession()
          return null
        }
        if (!response.ok) {
          // サーバーにつながらなかった（起動を待ちきれなかった、障害など）
          if (session.status === 'loading') setSessionState({ status: 'offline' })
          return null
        }
        const data = (await response.json()) as { access: string; user: Me }
        startSession(data.access, data.user)
        return data.user
      } catch {
        // 通信できなかった（オフライン、または応答が読めない）。起動時ならログインの状態が分からないので offline にする。
        // ログイン中に一時的に切れただけなら、ログインの状態はそのままにする
        if (session.status === 'loading') setSessionState({ status: 'offline' })
        return null
      } finally {
        refreshing = null
      }
    })()
  }
  return refreshing
}

type RequestOptions = {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  signal?: AbortSignal
}

async function send(path: string, { method = 'GET', body, signal }: RequestOptions) {
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`
  let payload: BodyInit | undefined
  if (body instanceof FormData) {
    payload = body
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }
  // サーバーが起動中なら、起きるまで待ってやり直す（api/waking.ts）
  return fetchWaitingForServer(`${BASE}${path}`, {
    method,
    headers,
    body: payload,
    signal,
    credentials: 'same-origin',
  })
}

async function parse(response: Response): Promise<unknown> {
  if (response.status === 204) return undefined
  const type = response.headers.get('Content-Type') ?? ''
  if (type.includes('application/json')) return response.json()
  return response.text()
}

/** API を呼ぶ。失敗したら ApiError を投げる。 */
export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  let response = await send(path, options)

  // ログインの API 自体の 401 はやり直さない
  if (response.status === 401 && !path.startsWith('/auth/')) {
    const user = await refreshSession()
    if (user) response = await send(path, options)
  }

  const data = await parse(response)
  if (!response.ok) throw new ApiError(response.status, data)
  return data as T
}

/** 認証付きで画像などのファイルを取る（<img src> ではトークンを送れないため）。 */
export async function apiBlob(path: string, signal?: AbortSignal): Promise<Blob> {
  let response = await send(path, { signal })
  if (response.status === 401) {
    const user = await refreshSession()
    if (user) response = await send(path, { signal })
  }
  if (!response.ok) throw new ApiError(response.status, null)
  return response.blob()
}
