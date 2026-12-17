import type { ReactNode } from 'react'

/** アプリ全体で使う設定（TanStack Query などは #14 で足す）。 */
export function Providers({ children }: { children: ReactNode }) {
  return children
}
