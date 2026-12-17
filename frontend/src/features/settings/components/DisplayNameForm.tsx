import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'

import { ApiError } from '../../../api/client'
import { Button } from '../../../components/Button/Button'
import { FormMessage } from '../../../components/FormMessage/FormMessage'
import { TextField } from '../../../components/TextField/TextField'
import { useCurrentUser } from '../../auth/hooks'
import { updateDisplayName } from '../api'
import styles from '../pages/SettingsPage.module.css'

const schema = z.object({
  displayName: z
    .string()
    .trim()
    .min(1, '表示名を入力してください')
    .max(30, '表示名は 30 文字までです'),
})

type Values = z.infer<typeof schema>

export function DisplayNameForm() {
  const user = useCurrentUser()
  const [message, setMessage] = useState<{ kind: 'error' | 'info'; text: string } | null>(null)
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { displayName: user.display_name },
  })

  const onSubmit = handleSubmit(async ({ displayName }) => {
    setMessage(null)
    try {
      await updateDisplayName(displayName)
      setMessage({ kind: 'info', text: '表示名を変更しました。' })
    } catch (e) {
      const text =
        e instanceof ApiError ? (e.fieldErrors().display_name ?? e.message) : '通信に失敗しました。'
      setMessage({ kind: 'error', text })
    }
  })

  return (
    <form className={styles.form} onSubmit={onSubmit} noValidate>
      <TextField
        label="表示名"
        hint="コメントに出る名前です"
        error={errors.displayName?.message}
        {...register('displayName')}
      />
      {message && <FormMessage kind={message.kind}>{message.text}</FormMessage>}
      <div>
        <Button type="submit" variant="secondary" disabled={isSubmitting}>
          表示名を変更
        </Button>
      </div>
    </form>
  )
}
