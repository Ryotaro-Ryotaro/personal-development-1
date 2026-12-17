import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router'

import { Icon } from '../../../components/Icon/Icon'
import styles from './SearchBox.module.css'

export function SearchBox({ initial = '' }: { initial?: string }) {
  const navigate = useNavigate()
  const [q, setQ] = useState(initial)

  const onSubmit = (event: FormEvent) => {
    event.preventDefault()
    const query = q.trim()
    if (query) navigate(`/search?q=${encodeURIComponent(query)}`)
  }

  return (
    <form role="search" className={styles.form} onSubmit={onSubmit}>
      <input
        type="search"
        className={styles.input}
        aria-label="検索"
        placeholder="教科・単元・テーマ・本文を検索"
        maxLength={100}
        value={q}
        onChange={(e) => setQ(e.target.value)}
      />
      <button type="submit" className={styles.button} aria-label="検索する">
        <Icon name="search" />
      </button>
    </form>
  )
}
