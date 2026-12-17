import { useSearchParams } from 'react-router'

import { ToggleGroup } from '../ToggleGroup/ToggleGroup'
import { useOrdering, type Ordering } from './useOrdering'

const OPTIONS: { value: Ordering; label: string }[] = [
  { value: '', label: '標準の順' },
  { value: 'stars', label: 'スターが多い順' },
]

/** 「標準の順／スターが多い順」。選んだ順は URL に入れ、戻るボタンで元に戻るようにする。 */
export function SortToggle() {
  const [params, setParams] = useSearchParams()
  const value = useOrdering()
  return (
    <ToggleGroup
      label="並び順"
      options={OPTIONS}
      value={value}
      onChange={(ordering) => {
        const next = new URLSearchParams(params)
        if (ordering) next.set('ordering', ordering)
        else next.delete('ordering')
        next.delete('page')
        setParams(next)
      }}
    />
  )
}
