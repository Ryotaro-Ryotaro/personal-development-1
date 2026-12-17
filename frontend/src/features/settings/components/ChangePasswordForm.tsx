import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'

import { ApiError } from '../../../api/client'
import { Button } from '../../../components/Button/Button'
import { FormMessage } from '../../../components/FormMessage/FormMessage'
import { TextField } from '../../../components/TextField/TextField'
import { changePassword } from '../api'
import styles from '../pages/SettingsPage.module.css'

const schema = z
  .object({
    current: z.string().min(1, '今のパスワードを入力してください'),
    password: z.string().min(8, 'パスワードは 8 文字以上にしてください'),
    confirm: z.string().min(1, 'もう一度入力してください'),
  })
  .refine((values) => values.password === values.confirm, {
    path: ['confirm'],
    message: '1 回目と同じパスワードを入力してください',
  })

type Values = z.infer<typeof schema>

export function ChangePasswordForm() {
  const [message, setMessage] = useState<{ kind: 'error' | 'info'; text: string } | null>(null)
  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<Values>({ resolver: zodResolver(schema) })

  const onSubmit = handleSubmit(async ({ current, password }) => {
    setMessage(null)
    try {
      await changePassword(current, password)
      reset()
      setMessage({
        kind: 'info',
        text: 'パスワードを変更しました。ほかの端末ではログインし直してください。',
      })
    } catch (e) {
      if (!(e instanceof ApiError)) {
        setMessage({ kind: 'error', text: '通信に失敗しました。' })
        return
      }
      const fields = e.fieldErrors()
      if (fields.current_password) setError('current', { message: fields.current_password })
      if (fields.new_password) setError('password', { message: fields.new_password })
      if (!fields.current_password && !fields.new_password) {
        setMessage({ kind: 'error', text: e.message })
      }
    }
  })

  return (
    <form className={styles.form} onSubmit={onSubmit} noValidate>
      <TextField
        label="今のパスワード"
        type="password"
        autoComplete="current-password"
        error={errors.current?.message}
        {...register('current')}
      />
      <TextField
        label="新しいパスワード"
        type="password"
        autoComplete="new-password"
        hint="8 文字以上"
        error={errors.password?.message}
        {...register('password')}
      />
      <TextField
        label="新しいパスワード（確認）"
        type="password"
        autoComplete="new-password"
        error={errors.confirm?.message}
        {...register('confirm')}
      />
      {message && <FormMessage kind={message.kind}>{message.text}</FormMessage>}
      <div>
        <Button type="submit" variant="secondary" disabled={isSubmitting}>
          パスワードを変更
        </Button>
      </div>
    </form>
  )
}
