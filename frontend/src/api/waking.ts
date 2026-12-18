/**
 * サーバーの起動を待つための仕組み。
 *
 * 本番の Render の無料のサービスは、15 分アクセスがないと止まり、起き直すのに約 1 分かかる
 * （docs/decisions/0012）。その間の通信は、時間がかかったり、起動中の応答（502・503 や
 * Render の待機画面の HTML）が返ったりする。
 *
 * - 起動中の応答が返ったら、少し待ってやり直す（最大 giveUpAfterMs まで）
 * - 時間がかかっている通信があるあいだ、画面に案内を出せるよう「起動を待っている」状態を知らせる
 */

/** 待ち時間の設定（テストでは短くする）。 */
export const wakeConfig = {
  /** これより長くかかったら「サーバーを起動しています」と出す */
  slowAfterMs: 3000,
  /** 起動中の応答が返ったら、これだけ待ってやり直す */
  retryEveryMs: 3000,
  /** これを過ぎたら、やり直しをやめる */
  giveUpAfterMs: 90_000,
}

// ---- 「起動を待っている」状態 ----

let slowCount = 0
let waitingSince: number | null = null
const listeners = new Set<() => void>()

function notify() {
  listeners.forEach((listener) => listener())
}

/** 時間がかかっている通信があれば、その最初の時刻。なければ null。 */
export function getWaitingSince(): number | null {
  return waitingSince
}

export function subscribeWaiting(listener: () => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

/** テストのために最初の状態に戻す。 */
export function resetWakingForTests() {
  slowCount = 0
  waitingSince = null
  listeners.clear()
}

/** 通信を見張り、slowAfterMs を過ぎても終わらなければ「起動を待っている」にする。 */
async function watch<T>(work: Promise<T>): Promise<T> {
  let slow = false
  const timer = setTimeout(() => {
    slow = true
    slowCount += 1
    if (slowCount === 1) {
      waitingSince = Date.now() - wakeConfig.slowAfterMs
      notify()
    }
  }, wakeConfig.slowAfterMs)
  try {
    return await work
  } finally {
    clearTimeout(timer)
    if (slow) {
      slowCount -= 1
      if (slowCount === 0) {
        waitingSince = null
        notify()
      }
    }
  }
}

// ---- やり直し ----

function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

function isOffline() {
  return typeof navigator !== 'undefined' && navigator.onLine === false
}

/**
 * 起動中の応答か。502・503 は、Render のサーバーにまだ届いていない（アプリが動いていない）印。
 * API なのに HTML が返ったら、Render の待機画面とみなす。
 */
function isWakingResponse(response: Response, idempotent: boolean): boolean {
  if (response.status === 502 || response.status === 503) return true
  // 504 は、サーバーが受け取って処理したあとの時間切れかもしれない。二重に書き込まないよう、読むだけの通信でだけやり直す
  if (response.status === 504) return idempotent
  // API なのに HTML が返ったら、Render の待機画面とみなす（404 などのふつうのエラーは除く）
  const type = response.headers.get('Content-Type') ?? ''
  return type.includes('text/html') && (response.status < 400 || response.status >= 500)
}

/**
 * fetch と同じ使い方で、起動中の応答ならやり直す。
 * 書き込み（GET 以外）は、つながらなかったとき（例外）にはやり直さない（届いていたら二重になるため）。
 */
export function fetchWaitingForServer(url: string, init: RequestInit = {}): Promise<Response> {
  const idempotent = (init.method ?? 'GET').toUpperCase() === 'GET'
  const started = Date.now()
  const canRetry = () => !isOffline() && Date.now() - started < wakeConfig.giveUpAfterMs

  const attempt = async (): Promise<Response> => {
    for (;;) {
      let response: Response
      try {
        response = await fetch(url, init)
      } catch (error) {
        if (!idempotent || !canRetry() || init.signal?.aborted) throw error
        await sleep(wakeConfig.retryEveryMs)
        continue
      }
      if (isWakingResponse(response, idempotent) && canRetry() && !init.signal?.aborted) {
        await sleep(wakeConfig.retryEveryMs)
        continue
      }
      return response
    }
  }
  return watch(attempt())
}
