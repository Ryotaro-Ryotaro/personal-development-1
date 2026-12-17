import { useQueryClient } from '@tanstack/react-query'
import { useRef, useState, type FormEvent } from 'react'

import { ApiError } from '../../../api/client'
import type { EditorTopic } from '../../../api/types'
import { AuthImage } from '../../../components/AuthImage/AuthImage'
import { Button } from '../../../components/Button/Button'
import { FormMessage } from '../../../components/FormMessage/FormMessage'
import { TextField } from '../../../components/TextField/TextField'
import { deleteImage, uploadImage } from '../api'
import styles from './ImagesEditor.module.css'

const MAX_SIZE = 5 * 1024 * 1024
const ACCEPT = 'image/png,image/jpeg,image/webp'

type Image = EditorTopic['images'][number]

function markdownOf(image: Image) {
  return `![${image.alt}](image:${image.id})`
}

/** 図のアップロードと一覧。本文に貼る文字列をコピーできる。 */
export function ImagesEditor({ topicId, initial }: { topicId?: number; initial: Image[] }) {
  const queryClient = useQueryClient()
  const [images, setImages] = useState<Image[]>(initial)
  const [alt, setAlt] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<{ kind: 'error' | 'info'; text: string } | null>(null)
  const fileInput = useRef<HTMLInputElement>(null)

  if (!topicId) {
    return (
      <p className={styles.note}>
        図は保存済みのテーマに付きます。一度「下書き」で保存してから、ここで図をアップロードしてください。
      </p>
    )
  }

  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ['editor-topic', String(topicId)] })
    void queryClient.invalidateQueries({ queryKey: ['topic', String(topicId)] })
  }

  const onUpload = async (event: FormEvent) => {
    event.preventDefault()
    setMessage(null)
    if (!file) return setMessage({ kind: 'error', text: '画像を選んでください。' })
    if (!alt.trim()) return setMessage({ kind: 'error', text: '図の説明を入力してください。' })
    if (file.size > MAX_SIZE)
      return setMessage({ kind: 'error', text: '画像は 1 枚 5MB までです。' })
    setBusy(true)
    try {
      const uploaded = await uploadImage(topicId, file, alt.trim())
      setImages((current) => [...current, { id: uploaded.id, alt: uploaded.alt }])
      setAlt('')
      setFile(null)
      if (fileInput.current) fileInput.current.value = ''
      setMessage({
        kind: 'info',
        text: `アップロードしました。本文に ${uploaded.markdown} を貼ってください。`,
      })
      refresh()
    } catch (e) {
      const text =
        e instanceof ApiError
          ? (Object.values(e.fieldErrors())[0] ?? e.message)
          : '通信に失敗しました。'
      setMessage({ kind: 'error', text })
    } finally {
      setBusy(false)
    }
  }

  const onCopy = async (image: Image) => {
    try {
      await navigator.clipboard.writeText(markdownOf(image))
      setMessage({ kind: 'info', text: `${markdownOf(image)} をコピーしました。` })
    } catch {
      setMessage({
        kind: 'error',
        text: 'コピーできませんでした。文字列を選んでコピーしてください。',
      })
    }
  }

  const onDelete = async (image: Image) => {
    if (
      !window.confirm(
        `図「${image.alt}」を削除します。本文の ${markdownOf(image)} も消してください。`,
      )
    )
      return
    await deleteImage(image.id)
    setImages((current) => current.filter((i) => i.id !== image.id))
    refresh()
  }

  return (
    <div className={styles.wrap}>
      <form className={styles.upload} onSubmit={onUpload}>
        <div className={styles.fileField}>
          <label htmlFor="image-file" className={styles.label}>
            画像（PNG・JPEG・WebP、5MB まで）
          </label>
          <input
            ref={fileInput}
            id="image-file"
            type="file"
            accept={ACCEPT}
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </div>
        <TextField
          label="図の説明"
          hint="何の図かを短く。画面が読めない人向けの代わりの文にもなります"
          maxLength={100}
          value={alt}
          onChange={(e) => setAlt(e.target.value)}
        />
        <div>
          <Button type="submit" variant="secondary" disabled={busy}>
            {busy ? 'アップロード中…' : 'アップロード'}
          </Button>
        </div>
      </form>
      {message && <FormMessage kind={message.kind}>{message.text}</FormMessage>}
      {images.length === 0 ? (
        <p className={styles.note}>図はまだありません</p>
      ) : (
        <ul className={styles.list}>
          {images.map((image) => (
            <li key={image.id} className={styles.item}>
              <div className={styles.thumb}>
                <AuthImage id={image.id} alt={image.alt} />
              </div>
              <div className={styles.info}>
                <code className={styles.code}>{markdownOf(image)}</code>
                <div className={styles.actions}>
                  <Button variant="text" onClick={() => void onCopy(image)}>
                    コピー
                  </Button>
                  <Button variant="text" onClick={() => void onDelete(image)}>
                    削除
                  </Button>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
