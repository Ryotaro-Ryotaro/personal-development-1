import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useLocation } from 'react-router'
import { z } from 'zod'

import { ApiError } from '../../../api/client'
import { AuthLayout } from '../../../components/AuthLayout/AuthLayout'
import { Button } from '../../../components/Button/Button'
import { FormMessage } from '../../../components/FormMessage/FormMessage'
import { TextField } from '../../../components/TextField/TextField'
import { login } from '../api'
import styles from './AuthForm.module.css'

const schema = z.object({
  email: z.email({
    error: (issue) =>
      issue.input === ''
        ? 'メールアドレスを入力してください'
        : 'メールアドレスの形が正しくありません',
  }),
  password: z.string().min(1, 'パスワードを入力してください'),
})

type Values = z.infer<typeof schema>

export function LoginPage() {
  const location = useLocation()
  const notice = (location.state as { notice?: string } | null)?.notice
  const [error, setError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<Values>({ resolver: zodResolver(schema) })

  const onSubmit = handleSubmit(async ({ email, password }) => {
    setError(null)
    try {
      await login(email, password)
      // 画面の移動は RequireAnonymous が行う（元の画面か、なければホーム）
    } catch (e) {
      if (e instanceof ApiError && e.status === 429) {
        setError('ログインの試行が多すぎます。少し待ってからもう一度試してください。')
      } else if (e instanceof ApiError) {
        setError(e.message)
      } else {
        setError('通信に失敗しました。接続を確かめてもう一度試してください。')
      }
    }
  })

  return (
    <AuthLayout title="ログイン">
      {notice && <FormMessage kind="info">{notice}</FormMessage>}
      <form className={styles.form} onSubmit={onSubmit} noValidate>
        {error && <FormMessage>{error}</FormMessage>}
        <TextField
          label="メールアドレス"
          type="email"
          autoComplete="email"
          error={errors.email?.message}
          {...register('email')}
        />
        <TextField
          label="パスワード"
          type="password"
          autoComplete="current-password"
          error={errors.password?.message}
          {...register('password')}
        />
        <Button type="submit" fullWidth disabled={isSubmitting}>
          ログイン
        </Button>
      </form>
      <Link className={styles.link} to="/password-reset">
        パスワードを忘れた
      </Link>
      <Link className={styles.link} to="/terms">
        利用規約とプライバシーポリシー
      </Link>
    </AuthLayout>
  )
}
