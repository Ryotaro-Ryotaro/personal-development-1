import '@testing-library/jest-dom/vitest'
import { cleanup, configure } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

import { resetSessionForTests } from '../api/client'

// テストを並べて動かすと、数式（KaTeX）を含むページの表示が 1 秒を超えることがあるので、待つ時間を延ばす
configure({ asyncUtilTimeout: 3000 })

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  resetSessionForTests()
})
