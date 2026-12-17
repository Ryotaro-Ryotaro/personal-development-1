import { useSearchParams } from 'react-router'

/** URL の ?page= を読む。 */
export function usePage(): number {
  const [params] = useSearchParams()
  return Math.max(1, Number(params.get('page') ?? '1') || 1)
}
