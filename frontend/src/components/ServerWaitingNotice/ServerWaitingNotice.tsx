import { useEffect, useState, useSyncExternalStore } from 'react'

import { getWaitingSince, subscribeWaiting } from '../../api/waking'
import styles from './ServerWaitingNotice.module.css'

/** 経過した秒数（1 秒ごとに数え直す）。 */
function useSecondsSince(since: number | null) {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    if (since === null) return
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [since])
  return since === null ? 0 : Math.max(0, Math.round((now - since) / 1000))
}

/**
 * 通信に時間がかかっているあいだ、画面の上に出す案内。
 * 本番のサーバーは、しばらく使われないと止まり、起き直すのに 1 分ほどかかる（docs/decisions/0012）。
 */
export function ServerWaitingNotice() {
  const since = useSyncExternalStore(subscribeWaiting, getWaitingSince)
  const seconds = useSecondsSince(since)
  if (since === null) return null
  return (
    <div className={styles.notice} role="status" aria-live="polite">
      <p className={styles.inner}>
        サーバーを起動しています。しばらく使われていなかったため、1 分ほどかかることがあります
        <span className={styles.seconds}>（{seconds} 秒）</span>
      </p>
    </div>
  )
}
