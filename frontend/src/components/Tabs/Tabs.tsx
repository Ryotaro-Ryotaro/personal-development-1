import { useId, type ReactNode } from 'react'

import styles from './Tabs.module.css'

type Tab<T> = { value: T; label: ReactNode }

type Props<T> = {
  label: string
  tabs: Tab<T>[]
  value: T
  onChange: (value: T) => void
  className?: string
}

/** タブの見出しの並び。中身は呼び出し側が value を見て出し分ける。 */
export function Tabs<T extends string>({ label, tabs, value, onChange, className }: Props<T>) {
  const id = useId()
  return (
    <div
      role="tablist"
      aria-label={label}
      className={[styles.tabs, className].filter(Boolean).join(' ')}
    >
      {tabs.map((tab) => (
        <button
          key={tab.value}
          id={`${id}-${tab.value}`}
          type="button"
          role="tab"
          aria-selected={tab.value === value}
          className={styles.tab}
          onClick={() => onChange(tab.value)}
        >
          {tab.label}
        </button>
      ))}
    </div>
  )
}
