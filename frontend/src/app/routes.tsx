import type { RouteObject } from 'react-router'

import { HomePage } from '../features/home/pages/HomePage'

/** URL と画面の対応表。テストでも同じ表を使う。 */
export const routes: RouteObject[] = [{ path: '/', element: <HomePage /> }]
