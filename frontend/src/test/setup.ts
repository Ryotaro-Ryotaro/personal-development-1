import '@testing-library/jest-dom/vitest'
import { cleanup, configure } from '@testing-library/react'
import { afterEach, beforeEach, vi } from 'vitest'

import { resetSessionForTests } from '../api/client'
import { resetWakingForTests, wakeConfig } from '../api/waking'

// テストを並べて動かすと、数式（KaTeX）を含むページの表示が 1 秒を超えることがあるので、待つ時間を延ばす
configure({ asyncUtilTimeout: 3000 })

// サーバーの起動を待つ時間は、テストでは短くする（本番は 3 秒・3 秒・90 秒）
const realWakeConfig = { ...wakeConfig }
beforeEach(() => {
  Object.assign(wakeConfig, { slowAfterMs: 50, retryEveryMs: 10, giveUpAfterMs: 300 })
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  resetSessionForTests()
  resetWakingForTests()
  Object.assign(wakeConfig, realWakeConfig)
})
