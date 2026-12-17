import { useQuery } from '@tanstack/react-query'
import { useEffect, useState } from 'react'

import { apiBlob } from '../../api/client'
import styles from './AuthImage.module.css'

/**
 * ログインした人だけが見られる図。
 * <img src> ではアクセストークンを送れないので、fetch でトークン付きで取り、Blob の URL にして表示する。
 */
export function AuthImage({ id, alt }: { id: number; alt: string }) {
  const { data: blob, isError } = useQuery({
    queryKey: ['topic-image', id],
    queryFn: ({ signal }) => apiBlob(`/topic-images/${id}/`, signal),
    staleTime: Infinity,
  })
  const [url, setUrl] = useState<string | null>(null)

  useEffect(() => {
    if (!blob) return
    const objectUrl = URL.createObjectURL(blob)
    // Blob の URL はブラウザの外の資源なので、作ったら state に入れ、片付けで解放する。
    // useMemo で作ると、StrictMode の 2 回目の描画で解放済みの URL を使ってしまう
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setUrl(objectUrl)
    // 使い終わった URL は解放する（メモリを使い続けないように）
    return () => URL.revokeObjectURL(objectUrl)
  }, [blob])

  if (isError) {
    return (
      <span className={styles.placeholder} role="img" aria-label={alt}>
        図を読み込めませんでした（{alt}）
      </span>
    )
  }
  if (!url) {
    return (
      <span className={styles.placeholder} role="img" aria-label={alt} aria-busy="true">
        図を読み込み中…
      </span>
    )
  }
  return <img className={styles.image} src={url} alt={alt} />
}
