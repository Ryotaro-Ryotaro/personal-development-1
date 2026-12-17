import { useSearchParams } from 'react-router'

import { Button } from '../Button/Button'
import styles from './Pager.module.css'
import { usePage } from './usePage'

/** 20 件ずつのページの「前へ／次へ」。ページは URL の ?page= に入れる。 */
export function Pager({ hasPrevious, hasNext }: { hasPrevious: boolean; hasNext: boolean }) {
  const [params, setParams] = useSearchParams()
  const page = usePage()
  if (!hasPrevious && !hasNext) return null
  const go = (next: number) => {
    const nextParams = new URLSearchParams(params)
    if (next > 1) nextParams.set('page', String(next))
    else nextParams.delete('page')
    setParams(nextParams)
    window.scrollTo?.(0, 0)
  }
  return (
    <nav className={styles.pager} aria-label="ページ">
      <Button variant="secondary" disabled={!hasPrevious} onClick={() => go(page - 1)}>
        前へ
      </Button>
      <span className={styles.page}>{page} ページ目</span>
      <Button variant="secondary" disabled={!hasNext} onClick={() => go(page + 1)}>
        次へ
      </Button>
    </nav>
  )
}
