import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link } from 'react-router'
import { z } from 'zod'

import { ApiError } from '../../../api/client'
import { AuthLayout } from '../../../components/AuthLayout/AuthLayout'
import { Button } from '../../../components/Button/Button'
import { FormMessage } from '../../../components/FormMessage/FormMessage'
import { TextField } from '../../../components/TextField/TextField'
import { requestPasswordReset } from '../api'
import styles from './AuthForm.module.css'

const schema = z.object({
  email: z.email({
    error: (issue) =>
      issue.input === ''
        ? 'メールアドレスを入力してください'
        : 'メールアドレスの形が正しくありません',
  }),
})

type Values = z.infer<typeof schema>

export function PasswordResetRequestPage() {
  const [sent, setSent] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<Values>({ resolver: zodResolver(schema) })

  const onSubmit = handleSubmit(async ({ email }) => {
    setError(null)
    try {
      await requestPasswordReset(email)
      setSent(true)
    } catch (e) {
      setError(
        e instanceof ApiError && e.status === 429
          ? '試行が多すぎます。少し待ってからもう一度試してください。'
          : '通信に失敗しました。接続を確かめてもう一度試してください。',
      )
    }
  })

  return (
    <AuthLayout title="パスワードの再設定">
      {sent ? (
        <FormMessage kind="info">
          入力したメールアドレスのアカウントがあれば、再設定のメールを送りました。メールのリンクから新しいパスワードを設定してください。
        </FormMessage>
      ) : (
        <form className={styles.form} onSubmit={onSubmit} noValidate>
          <p>登録しているメールアドレスを入力してください。再設定のリンクを送ります。</p>
          {error && <FormMessage>{error}</FormMessage>}
          <TextField
            label="メールアドレス"
            type="email"
            autoComplete="email"
            error={errors.email?.message}
            {...register('email')}
          />
          <Button type="submit" fullWidth disabled={isSubmitting}>
            メールを送る
          </Button>
        </form>
      )}
      <Link className={styles.link} to="/login">
        ログインに戻る
      </Link>
    </AuthLayout>
  )
}
