import { useId, type Ref, type TextareaHTMLAttributes } from 'react'

import styles from './TextArea.module.css'

type Props = TextareaHTMLAttributes<HTMLTextAreaElement> & {
  label: string
  error?: string
  hint?: string
  /** Markdown や数式を書く欄は等幅の文字にする */
  code?: boolean
  ref?: Ref<HTMLTextAreaElement>
}

export function TextArea({ label, error, hint, code = false, id, ref, ...props }: Props) {
  const generatedId = useId()
  const inputId = id ?? generatedId
  const messageId = `${inputId}-message`
  const message = error ?? hint
  return (
    <div className={styles.field}>
      <label className={styles.label} htmlFor={inputId}>
        {label}
      </label>
      <textarea
        ref={ref}
        id={inputId}
        className={code ? `${styles.input} ${styles.code}` : styles.input}
        aria-invalid={error ? true : undefined}
        aria-describedby={message ? messageId : undefined}
        {...props}
      />
      {message && (
        <p id={messageId} className={error ? styles.error : styles.hint}>
          {message}
        </p>
      )}
    </div>
  )
}
