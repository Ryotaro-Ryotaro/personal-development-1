import { useSearchParams } from 'react-router'

export type Ordering = '' | 'stars'

/** URL の ?ordering= を読む（stars ならスターが多い順）。 */
export function useOrdering(): Ordering {
  const [params] = useSearchParams()
  return params.get('ordering') === 'stars' ? 'stars' : ''
}
