import { zodResolver } from '@hookform/resolvers/zod'
import { useState, type ReactNode } from 'react'
import { useForm } from 'react-hook-form'
import { useNavigate } from 'react-router'
import { z } from 'zod'

import { ApiError } from '../../../api/client'
import { Button } from '../../../components/Button/Button'
import { FormMessage } from '../../../components/FormMessage/FormMessage'
import { TextField } from '../../../components/TextField/TextField'
import styles from '../pages/AuthForm.module.css'

const schema = z
  .object({
    password: z.string().min(8, 'パスワードは 8 文字以上にしてください'),
    confirm: z.string().min(1, 'もう一度入力してください'),
  })
  .refine((values) => values.password === values.confirm, {
    path: ['confirm'],
    message: '1 回目と同じパスワードを入力してください',
  })

type Values = z.infer<typeof schema>

type Props = {
  /** 新しいパスワードを送る。uid と token は呼び出し側が持つ。 */
  submit: (password: string) => Promise<void>
  /** リンクが無効だったときに出す文。 */
  invalidLinkMessage: ReactNode
  submitLabel: string
}

/** 招待と再設定のリンクから、新しいパスワードを 2 回入力して設定するフォーム。 */
export function SetPasswordForm({ submit, invalidLinkMessage, submitLabel }: Props) {
  const navigate = useNavigate()
  const [error, setError] = useState<ReactNode>(null)
  const {
    register,
    handleSubmit,
    setError: setFieldError,
    formState: { errors, isSubmitting },
  } = useForm<Values>({ resolver: zodResolver(schema) })

  const onSubmit = handleSubmit(async ({ password }) => {
    setError(null)
    try {
      await submit(password)
      navigate('/login', {
        replace: true,
        state: {
          notice:
            'パスワードを設定しました。メールアドレスと新しいパスワードでログインしてください。',
        },
      })
    } catch (e) {
      if (!(e instanceof ApiError)) {
        setError('通信に失敗しました。接続を確かめてもう一度試してください。')
      } else if (e.status === 429) {
        setError('試行が多すぎます。少し待ってからもう一度試してください。')
      } else if (e.fieldErrors().new_password) {
        setFieldError('password', { message: e.fieldErrors().new_password })
      } else {
        setError(invalidLinkMessage)
      }
    }
  })

  return (
    <form className={styles.form} onSubmit={onSubmit} noValidate>
      {error && <FormMessage>{error}</FormMessage>}
      <TextField
        label="新しいパスワード"
        type="password"
        autoComplete="new-password"
        hint="8 文字以上。名前やメールアドレスに似たもの、よく使われるものは使えません"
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
      <Button type="submit" fullWidth disabled={isSubmitting}>
        {submitLabel}
      </Button>
    </form>
  )
}
